"""Local production browser measurements; no external inference, no text exports."""
import json, os, socket, subprocess, sys, tempfile, time
from pathlib import Path
from urllib.request import urlopen
from playwright.sync_api import sync_playwright


def run():
    with tempfile.TemporaryDirectory() as tmp, socket.socket() as sock:
        sock.bind(('127.0.0.1',0)); port=sock.getsockname()[1]; sock.close()
        url=f'http://127.0.0.1:{port}'
        env={**os.environ,'TMPDIR':tmp,'ALLOW_EXTERNAL_INFERENCE':'false','RAG_LOCAL_SPEECH':'false'}
        with open(Path(tmp)/'server.log','w') as log:
            proc=subprocess.Popen([sys.executable,'run.py','all','--port',str(port)],env=env,stdout=log,stderr=log)
            try:
                for _ in range(300):
                    try:
                        urlopen(url+'/api/health',timeout=1).close(); break
                    except OSError: time.sleep(.1)
                with sync_playwright() as pw:
                    browser=pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
                    page=browser.new_page(viewport={'width':1440,'height':1000})
                    page.add_init_script('''window.samples={frames:0,long:[],start:0};new PerformanceObserver(l=>l.getEntries().forEach(e=>samples.long.push(e.duration))).observe({type:'longtask',buffered:true});function frame(t){if(!samples.start)samples.start=t;samples.frames++;requestAnimationFrame(frame)}requestAnimationFrame(frame)''')
                    page.goto(url); page.wait_for_timeout(3000)
                    result=page.evaluate('''({fps:samples.frames/((performance.now()-samples.start)/1000),longTasks:samples.long.length,maxLongMs:Math.max(0,...samples.long),dom:document.querySelectorAll('*').length,fcpMs:performance.getEntriesByName('first-contentful-paint')[0]?.startTime,heapBytes:performance.memory?.usedJSHeapSize})''')
                    Path('docs/screenshots/v8').mkdir(parents=True,exist_ok=True)
                    page.screenshot(path='docs/screenshots/v8/01-stage-idle.png')
                    print(json.dumps(result,indent=2))
                    browser.close()
            finally:
                proc.terminate(); proc.wait(timeout=20)
if __name__=='__main__': run()
