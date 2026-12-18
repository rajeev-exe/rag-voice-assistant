from playwright.sync_api import sync_playwright
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/opt/google/chrome/chrome',headless=True,args=['--no-sandbox','--use-fake-ui-for-media-stream','--use-fake-device-for-media-stream'])
 c=b.new_context(permissions=['microphone']);page=c.new_page()
 page.add_init_script("window.SpeechRecognition=class{start(){setTimeout(()=>this.onerror?.({error:'network'}),50)}stop(){}};")
 page.route('**/api/voice/recording',lambda r:r.fulfill(status=200,content_type='application/json',body='{"text":"Mock recorded transcript for review."}'))
 page.goto('http://localhost:8501');page.get_by_role('button',name='Microphone',exact=True).click()
 record=page.locator('#record');record.wait_for(state='visible');record.click();page.get_by_role('button',name='Stop recording',exact=True).wait_for();page.wait_for_timeout(400);record.click()
 page.wait_for_function("document.querySelector('#kb').value==='Mock recorded transcript for review.'")
 assert page.locator('#voice-hint').inner_text()=='Recorded transcript · review and press Send (not live)'
 assert page.locator('#ans').inner_text()==''
 print('Mocked batch transcription transport: failure -> recording -> review, no automatic answer request passed')
 c.close();b.close()
