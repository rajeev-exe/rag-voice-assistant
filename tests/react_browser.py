"""Exercise React with an isolated knowledge index and physical Chrome binary."""
import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.request import urlopen

from playwright.sync_api import sync_playwright


def exercise(page, url):
    folder = Path("screenshots/react")
    folder.mkdir(parents=True, exist_ok=True)
    def shot(name):
        page.screenshot(path=str(folder / (name + ".png")))
    page.goto(url)
    page.get_by_role("heading", name="Ask your knowledge base").wait_for()
    shot("01_home")
    page.get_by_role("button", name="Knowledge Studio").click()
    shot("02_knowledge_studio")
    for profile in ("Low", "Medium", "High", "High Precision"):
        page.get_by_role("button", name=profile, exact=True).click()
        page.get_by_label("Upload document").set_input_files({
            "name":profile+".txt", "mimeType":"text/plain",
            "buffer":f"The {profile} procedure requires verification by inspection.".encode()})
        page.get_by_role("status").filter(has_text=profile+".txt ready").wait_for()
        if profile=="Low":
            shot("03_document_upload")
    shot("05_knowledge_pulse")
    page.get_by_role("button",name="Conversation",exact=True).click()
    q = "What does the Medium procedure require?"
    page.get_by_label("Question",exact=True).fill(q)
    page.get_by_role("button",name="Send").click()
    page.locator(".assistant").wait_for()
    assert "verification by inspection" in page.locator(".assistant p").first.inner_text()
    shot("06_chat_interface")
    page.locator("summary").first.click()
    shot("09_evidence_lens")
    page.reload()
    page.get_by_role("button",name=q,exact=True).click()
    page.locator(".assistant").wait_for()
    shot("07_conversation_history")
    page.set_viewport_size({"width":390,"height":844})
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    shot("18_mobile_layout")
    page.get_by_role("button",name="Knowledge Studio").click()
    page.once("dialog",lambda dialog:dialog.accept())
    page.get_by_role("button",name="Remove Medium.txt").click()
    page.get_by_role("button",name="Remove Medium.txt").wait_for(state="detached")
    page.get_by_role("button",name=q,exact=True).click()
    page.get_by_text("Source removed",exact=False).wait_for()
    page.once("dialog",lambda dialog:dialog.accept())
    page.get_by_role("button",name="Delete conversation").click()
    page.get_by_role("heading",name="Ask your knowledge base").wait_for()
    assert not page.get_by_role("button", name=q,exact=True).count()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory, socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        port=sock.getsockname()[1]
        sock.close()
        url=f"http://127.0.0.1:{port}"
        env={**os.environ,"RAG_LIBRARY":directory+"/knowledge","ALLOW_EXTERNAL_INFERENCE":"false"}
        process=subprocess.Popen([sys.executable,"-m","uvicorn","axiom.platform_api:app","--port",str(port)],env=env)
        try:
            for _ in range(80):
                try:
                    urlopen(url+"/api/health",timeout=1).close()
                    break
                except OSError:
                    time.sleep(.1)
            with sync_playwright() as pw:
                browser=pw.chromium.launch(executable_path=os.getenv("CHROME_BIN","/opt/google/chrome/chrome"))
                exercise(browser.new_page(),url)
                browser.close()
        finally:
            process.terminate()
            process.wait()
