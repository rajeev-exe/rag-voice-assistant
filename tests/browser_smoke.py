"""Exercise the three workspaces in an isolated, local evidence-only session."""
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen

from playwright.sync_api import sync_playwright


def exercise(browser, url):
    page = browser.new_page()
    page.set_default_timeout(60_000)
    page.goto(url)
    for profile in ["Low", "Medium", "High", "High Precision"]:
        radio = page.get_by_role("radio", name=profile, exact=True)
        page.get_by_text(profile, exact=True).click()
        page.wait_for_timeout(300)
        assert radio.is_checked()
    page.get_by_text("Medium", exact=True).click()
    uploads = [{"name": name, "mimeType": "text/plain", "buffer": text}
               for name, text in [("early.txt", b"Breakfast starts at 7 AM."),
                                  ("late.txt", b"Breakfast starts at 9 AM.")]]
    page.locator('input[type=file]').set_input_files(uploads)
    page.get_by_role("button", name="Prepare knowledge").click()
    page.get_by_text("Your knowledge is ready.", exact=False).wait_for()
    assert page.get_by_text("early.txt", exact=False).count()
    assert page.get_by_text("late.txt", exact=False).count()
    print("Isolated index ready.",flush=True)
    page.get_by_role("button", name="Ask your documents").click()
    question = page.get_by_placeholder("Ask anything about your knowledge base...")
    question.fill("When does breakfast start?")
    question.press("Enter")
    page.get_by_text("Sources give different numbers", exact=True).wait_for()
    assert page.get_by_text("Show full chunk", exact=True).count() == 2
    print("Conflicting values displayed.",flush=True)
    with page.expect_download() as exported:
        page.get_by_text("Download answer and sources", exact=True).click()
    assert "late.txt" in exported.value.path().read_text()
    print("Cited answer exported.",flush=True)
    page.goto(url + "/?workspace=Voice%20Intelligence")
    page.get_by_label("Transcript · editable", exact=True).fill("When does breakfast start?")
    page.get_by_role("button", name="Ask your knowledge").click()
    page.get_by_text("Sources give different numbers", exact=True).wait_for()
    print("Reviewed voice-workspace query displayed.",flush=True)
    page.goto(url + "/?workspace=Developer%20Observatory&reading=01_PROJECT_OVERVIEW.md")
    page.get_by_role("heading", name="Project overview", exact=True).wait_for()
    page.get_by_role("button", name="Previous", exact=True).click()
    page.get_by_role("heading", name="Start here", exact=True).wait_for()
    page.get_by_role("button", name="Next", exact=True).click()
    page.get_by_role("heading", name="Project overview", exact=True).wait_for()


def main():
    root = Path(__file__).resolve().parents[1]
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    with tempfile.TemporaryDirectory() as directory:
        for name in ["app.py", "axiom", "reader", ".streamlit"]:
            (Path(directory) / name).symlink_to(root / name)
        env = {**os.environ, "ALLOW_EXTERNAL_INFERENCE": "false", "ALLOW_GROQ_AUDIO": "false",
               "RAG_BRIDGE_READ_ONLY": "0", "RAG_BRIDGE_MODE": "all"}
        server = subprocess.Popen([sys.executable, "-m", "streamlit", "run", "app.py",
                                   "--server.address", "127.0.0.1", "--server.port", str(port),
                                   "--server.headless", "true"], cwd=directory, env=env)
        try:
            deadline = time.monotonic() + 20
            while time.monotonic() < deadline and server.poll() is None:
                try:
                    with urlopen(url + "/_stcore/health", timeout=1) as response:
                        if response.status == 200:
                            break
                except OSError:
                    time.sleep(.15)
            else:
                raise RuntimeError("Isolated Streamlit server failed to start")
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch()
                exercise(browser, url)
                browser.close()
            print("Browser checks passed for ingestion, query, export, voice submission and Reader navigation.")
        finally:
            server.terminate()
            server.wait()


if __name__ == "__main__":
    main()
