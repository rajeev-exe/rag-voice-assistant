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
    folder = Path(os.getenv("RAG_SHOTS","screenshots/react"))
    folder.mkdir(parents=True, exist_ok=True)
    def shot(name):
        page.screenshot(path=str(folder / (name + ".png")))
    page.goto(url)
    page.get_by_role("heading",name="What would you like to understand?").wait_for()
    assert page.get_by_text("RAG Bridge",exact=True).is_visible()
    assert page.get_by_role("radio").count()==0
    for level in ["Low","Medium","High","High Precision","Medium"]:
        page.get_by_role("button",name=level,exact=True).click()
        assert page.get_by_role("slider").get_attribute("aria-valuetext")==level
    with page.expect_file_chooser() as selected:
        page.get_by_role("button",name="Attach document").click()
    selected.value.set_files({"name":"Inspection handbook.txt","mimeType":"text/plain",
        "buffer":b"Verification checks whether a result meets its specified requirements."})
    page.get_by_role("status").filter(has_text="handbook.txt ready").wait_for(timeout=90000)
    def ask(q):
        page.get_by_label("Question",exact=True).fill(q)
        page.get_by_role("button",name="Send",exact=True).click()
    ask("Explain verification.")
    page.locator(".assistant p").filter(has_text="specified requirements").wait_for()
    shot("session_chat")
    page.get_by_label("Source S1",exact=True).hover()
    assert page.get_by_role("tooltip").is_visible()
    page.get_by_label("Source S1",exact=True).click()
    page.get_by_role("dialog").get_by_text("Physical page 1").wait_for()
    shot("session_citation")
    page.get_by_label("Close panel").click()
    page.reload()
    page.locator(".assistant").wait_for()
    page.get_by_role("button",name="New Chat").click()
    assert page.locator(".assistant").count()==0
    ask("What are the lunch prices?")
    page.locator(".assistant p").filter(has_text="upload a document").wait_for()
    assert page.locator(".chip").count()==0
    page.get_by_role("button",name="Explain verification.",exact=True).click()
    page.get_by_label("Source S1",exact=True).wait_for()
    page.get_by_role("button",name="Reader",exact=True).click()
    page.get_by_role("dialog").get_by_role("heading",name="Start here",exact=True).wait_for()
    print("Unified workspace, upload, grounding, refusal, citations, refresh, new chat and reader passed")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory, socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        port=sock.getsockname()[1]
        sock.close()
        url=f"http://127.0.0.1:{port}"
        env={**os.environ,"TMPDIR":directory,"FASTEMBED_CACHE_PATH":os.environ.get("FASTEMBED_CACHE_PATH","/tmp/fastembed_cache"),"ALLOW_EXTERNAL_INFERENCE":"false"}
        process=subprocess.Popen([sys.executable,"run.py","all","--port",str(port)],env=env)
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
            import json
            state=json.load(urlopen(url+"/api/health"))
            subprocess.run([sys.executable,"run.py","all","--port",str(port)],env=env,check=True)
            assert state==json.load(urlopen(url+"/api/health"))
            runtime=Path(directory)/f"rag-bridge-{os.getuid()}"/state["runtime"]
            assert list(runtime.glob("*/history.sqlite"))
            process.kill()
            process.wait()
            process=subprocess.Popen([sys.executable,"run.py","all","--port",str(port)],env=env)
            for _ in range(100):
                try:
                    if json.load(urlopen(url+"/api/health"))["runtime"]!=state["runtime"]:break
                except OSError:time.sleep(.1)
            assert not runtime.exists()
            from urllib.request import build_opener, HTTPCookieProcessor
            from http.cookiejar import CookieJar
            client=build_opener(HTTPCookieProcessor(CookieJar()))
            client.open(url+"/api/health").close()
            assert json.load(client.open(url+"/api/documents"))==json.load(client.open(url+"/api/conversations"))==[]
            second_runtime=runtime.parent/json.load(urlopen(url+"/api/health"))["runtime"]
            process.terminate()
            process.wait()
            assert not second_runtime.exists()
            print("Clean shutdown also removed its runtime")
            print("Launcher reuse and crash restart with empty runtime passed")
        finally:
            process.terminate()
            process.wait()
