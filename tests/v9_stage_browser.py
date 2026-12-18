import io,json
from pathlib import Path
from pypdf import PdfReader,PdfWriter
from playwright.sync_api import sync_playwright
root=Path.cwd();r=PdfReader('data/nasa_systems_engineering_handbook.pdf');w=PdfWriter()
for i in [38,40]:w.add_page(r.pages[i-1])
pdf=io.BytesIO();w.write(pdf)
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/opt/google/chrome/chrome',headless=True,args=['--no-sandbox','--use-fake-ui-for-media-stream','--use-fake-device-for-media-stream'])
 c=b.new_context(permissions=['microphone']);page=c.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.add_init_script("window.speechSynthesis.speak=u=>{window.lastSpoken=u.text;u.onend?.()};")
 page.goto('http://localhost:8501');page.get_by_role('button',name='Text mode',exact=True).click();assert page.get_by_label('Type your question').evaluate('e=>document.activeElement===e')
 page.get_by_label('Type your question').fill('First line');page.get_by_label('Type your question').press('Shift+Enter');page.keyboard.type('Second line');assert '\n' in page.get_by_label('Type your question').input_value()
 with page.expect_response('**/api/documents/stream') as rr:page.locator('#fi').set_input_files({'name':'NASA_public_phase_excerpt.pdf','mimeType':'application/pdf','buffer':pdf.getvalue()})
 rr.value.finished();assert 'ingest_ready' in rr.value.text()
 page.get_by_label('Type your question').fill('Compare Phase C and Phase D.')
 with page.expect_response('**/api/chat/stream') as rr:page.get_by_label('Type your question').press('Enter')
 rr.value.finished();page.wait_for_timeout(400)
 assert page.locator('#ans .chip').count()>0
 dims=page.locator('#answer-panel').evaluate('(e)=>({scroll:e.scrollHeight,client:e.clientHeight,bottom:e.getBoundingClientRect().bottom})')
 composer_top=page.locator('#composer').evaluate('e=>e.getBoundingClientRect().top')
 assert dims['client']>=170,dims;assert dims['bottom']<=composer_top,(dims,composer_top)
 page.locator('#answer-panel').evaluate('e=>e.scrollTop=0');page.wait_for_timeout(200);assert page.locator('#answer-panel').evaluate('e=>e.scrollTop')<3
 assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
 page.screenshot(path=str(root/'screenshots/v9/nasa-answer.png'))
 page.locator('#ans .chip').first.click();assert page.locator('.passage').inner_text().strip();page.get_by_role('button',name='Observatory',exact=True).click();assert 'normalized' in page.locator('.overlay-body pre').inner_text();page.screenshot(path=str(root/'screenshots/v9/observatory.png'));page.get_by_role('button',name='Close tools').click()
 page.set_viewport_size({'width':390,'height':844});page.wait_for_timeout(200);assert page.evaluate('document.documentElement.scrollWidth<=innerWidth');page.screenshot(path=str(root/'screenshots/v9/mobile.png'))
 assert not errors,errors;print('Current build: text focus, multiline, Enter, source, Observatory, desktop/mobile bounds passed',dims,flush=True)
 c.close()
 # Mock only the browser speech service; the resulting request/response is the real backend.
 c=b.new_context(permissions=['microphone']);page=c.new_page()
 page.add_init_script('''window.speechSynthesis.speak=u=>{window.lastSpoken=u.text;u.onend?.()};window.SpeechRecognition=class {start(){window.recLang=this.lang;setTimeout(()=>{const r=[{transcript:'Who are you?'}];r.isFinal=true;this.onresult?.({results:[r]});setTimeout(()=>this.onend?.(),100);},100)}stop(){}};''')
 page.goto('http://localhost:8501')
 with page.expect_response('**/api/chat/stream',timeout=30000) as rr:page.get_by_role('button',name='Microphone',exact=True).click()
 rr.value.finished();page.wait_for_timeout(300);assert page.evaluate('window.recLang')=='en-IN';assert page.evaluate('!!window.lastSpoken')
 page.get_by_role('button',name='Stop playback and generation').click();assert not page.locator('#mic').evaluate("e=>e.classList.contains('on')")
 print('Mocked English speech callback -> one real API turn -> speech output callback passed',flush=True)
 c.close();b.close()
