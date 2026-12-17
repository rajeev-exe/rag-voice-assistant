"""Real browser audio, local WebSocket provider double. No provider inference."""
import asyncio
import json
import math
import struct
import wave
import os
import socket
import tempfile
import threading
from pathlib import Path
from unittest.mock import patch

import uvicorn
from playwright.sync_api import sync_playwright


class Provider:
    def __init__(self):
        self.frames = 0
        self.events = asyncio.Queue()
    async def __aenter__(self):
        return self
    async def __aexit__(self, *args):
        pass
    async def recv(self):
        return '{"setupComplete":{}}'
    def __aiter__(self):
        return self
    async def __anext__(self):
        return await self.events.get()
    async def send(self, raw):
        payload = json.loads(raw).get("realtimeInput", {})
        if "audio" in payload:
            import base64
            size = len(base64.b64decode(payload["audio"]["data"]))
            assert 0 < size <= 3200 and size % 2 == 0
            self.frames += 1
            if self.frames in (1, 5):
                text = "Explain" if self.frames == 1 else "Explain verification"
                await self.events.put(json.dumps({"serverContent":{"interimInputTranscription":{"text":text}}}))
        if "audioStreamEnd" in payload:
            await self.events.put(json.dumps({"serverContent":{"inputTranscription":{"text":"Explain verification."}}}))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        fixture=Path(temp)/"tone.wav"
        with wave.open(str(fixture),"wb") as wav:
            wav.setparams((1,2,16000,0,"NONE",""))
            wav.writeframes(b"".join(struct.pack("<h",int(12000*math.sin(i*2*math.pi*330/16000))
                                     if i<24000 else 0) for i in range(144000)))
        os.environ.update(RAG_LIBRARY=temp+"/knowledge", ALLOW_EXTERNAL_INFERENCE="false")
        from axiom import platform_api
        provider=Provider()
        with socket.socket() as sock, patch.object(platform_api,"live_ready",return_value=True), patch.object(
                platform_api.websockets,"connect",return_value=provider), patch.dict(os.environ,GEMINI_API_KEY="fixture"):
            sock.bind(("127.0.0.1",0))
            server=uvicorn.Server(uvicorn.Config(platform_api.app,log_level="error"))
            thread=threading.Thread(target=server.run,kwargs={"sockets":[sock]})
            thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch(executable_path="/opt/google/chrome/chrome",args=[
                        f"--use-file-for-fake-audio-capture={fixture}","--use-fake-ui-for-media-stream","--use-fake-device-for-media-stream"])
                    page=browser.new_page()
                    page.goto(f"http://127.0.0.1:{sock.getsockname()[1]}")
                    page.get_by_label("Question",exact=True).wait_for()
                    page.locator("input[type=file]").first.set_input_files({"name":"handbook.txt","mimeType":"text/plain",
                        "buffer":b"Verification checks whether a result meets its specified requirements."})
                    page.get_by_role("status").filter(has_text="handbook.txt ready").wait_for(timeout=60000)
                    page.once("dialog",lambda dialog:dialog.accept())
                    page.get_by_role("button",name="Dictate").click()
                    page.wait_for_function("document.querySelector('textarea').value==='Explain verification'")
                    page.get_by_role("button",name="Finish utterance").click()
                    page.wait_for_function("document.querySelector('textarea').value==='Explain verification.'")
                    page.get_by_role("button",name="Send").click()
                    page.locator(".assistant").wait_for()
                    assert provider.frames>=5
                    print(f"{provider.frames} PCM frames received, revised and final transcript verified")
                    # Use a synthetic SpeechSynthesis sink to inspect playback and cancellation.
                    page.evaluate("""window.__spoken = []; window.__cancelled = 0;
                        Object.defineProperty(window,'speechSynthesis',{value:{
                            speak(u){window.__spoken.push(u.text);window.__utterance=u}, cancel(){window.__cancelled++}
                        }})""")
                    page.get_by_role("button",name="Voice conversation",exact=True).click()
                    provider.frames = 0
                    page.once("dialog",lambda dialog:dialog.accept())
                    page.get_by_role("button",name="Start voice conversation").click()
                    page.wait_for_function("document.querySelector('textarea').value==='Explain verification'")
                    page.screenshot(path=os.getenv("RAG_VOICE_SHOT","screenshots/react/session_voice_fixture.png"))
                    page.wait_for_function("window.__spoken.length===1")
                    assert page.locator(".assistant").count()==2
                    spoken = page.evaluate("window.__spoken[0]")
                    assert "specified requirements" in spoken and "[S" not in spoken
                    provider.frames = 0
                    page.evaluate("window.__utterance.onend()")
                    page.wait_for_function("document.querySelector('textarea').value==='Explain verification'")
                    assert provider.frames >= 5
                    before = page.evaluate("window.__cancelled")
                    page.get_by_role("button",name="Interrupt").click()
                    assert page.evaluate("window.__cancelled")>before
                    print("Committed voice turn used shared chat, issued playback, and cancelled on interruption")
                    import subprocess
                    records = [list(map(int,line.split())) for line in subprocess.check_output(
                        ["ps","-e","-o","pid=,ppid=,rss="],text=True).splitlines()]
                    tree = {os.getpid()}
                    while True:
                        children = {pid for pid,parent,_ in records if parent in tree}
                        if children <= tree:
                            break
                        tree.update(children)
                    rss = sum(size for pid,_,size in records if pid in tree)
                    print(f"Fixture process-tree RSS snapshot: {rss/1024:.1f} MiB across {len(tree)} processes")
                    browser.close()
            finally:
                server.should_exit=True
                thread.join(10)
