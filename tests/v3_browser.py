"""Capture the real React UI with local Whisper and a file-backed Chrome microphone."""
import os
import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import urlopen
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'screenshots'/'v3'


def main():
    with socket.socket() as s:
        s.bind(('127.0.0.1',0))
        port=s.getsockname()[1]
    url=f'http://127.0.0.1:{port}'
    env={**os.environ,'ALLOW_EXTERNAL_INFERENCE':'false','RAG_LOCAL_SPEECH':'true'}
    process=subprocess.Popen([sys.executable,'run.py','all','--port',str(port)],env=env)
    try:
        for _ in range(100):
            try:
                urlopen(url+'/api/health',timeout=1).close()
                break
            except OSError:time.sleep(.1)
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=os.getenv('CHROME_BIN','/opt/google/chrome/chrome'),args=[
                '--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream',
                '--use-file-for-fake-audio-capture='+str(ROOT/'tests/fixtures/calibration.wav')])
            page=browser.new_page(viewport={'width':1280,'height':800})
            page.goto(url)
            page.locator('input[type=file]').first.set_input_files({'name':'Maintenance.txt','mimeType':'text/plain',
                'buffer':b'Calibration requires a quartz oscillator. Inspection requires a signed log.'})
            page.get_by_role('status').filter(has_text='Maintenance.txt ready').wait_for(timeout=60000)
            page.get_by_label('Question',exact=True).fill('What does calibration require?')
            page.get_by_label('Send',exact=True).click()
            page.locator('.assistant').filter(has_text='quartz oscillator').wait_for()
            page.screenshot(path=OUT/'workspace.png')
            page.get_by_label('Source S1').first.click()
            page.screenshot(path=OUT/'citation.png')
            page.get_by_label('Close panel').click()
            page.get_by_text('Diagnose',exact=True).click()
            page.screenshot(path=OUT/'failure.png')
            page.get_by_label('Close panel').click()
            page.get_by_text('Evaluation Lab',exact=True).click()
            page.get_by_text('Hybrid',exact=True).wait_for()
            page.screenshot(path=OUT/'evaluation.png')
            page.get_by_label('Close panel').click()
            page.reload()
            page.locator('.assistant').wait_for()
            page.get_by_label('Voice conversation').click()
            page.once('dialog',lambda dialog:dialog.accept())
            page.get_by_text('Start voice conversation').click()
            page.wait_for_function("document.querySelector('textarea').value.toLowerCase().includes('calibration')",timeout=60000)
            print("File-backed microphone interim:",page.locator('textarea').input_value(),flush=True)
            page.screenshot(path=OUT/'voice.png')
            page.wait_for_function("document.querySelectorAll('.assistant').length===2")
            print('Voice turn:',page.locator('.assistant').last.inner_text()[:120],flush=True)
            print("Final transcript:",page.locator(".user").last.inner_text(),flush=True)
            print('Diagnostics:',page.evaluate("fetch('/api/diagnostics').then(r=>r.json())"))
            browser.close()
    finally:
        process.terminate()
        process.wait(timeout=20)


if __name__=='__main__':main()
