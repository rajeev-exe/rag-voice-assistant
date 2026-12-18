import json,time
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path.cwd();rows=[]
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/opt/google/chrome/chrome',headless=True,args=['--no-sandbox','--use-fake-ui-for-media-stream','--use-fake-device-for-media-stream'])
 def prepare():
  context=b.new_context(permissions=['microphone']);page=context.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  page.add_init_script("window.speechSynthesis.speak=u=>{window.lastSpoken=u.text;u.onend?.()};")
  page.goto('http://localhost:8501');page.get_by_role('button',name='Text mode',exact=True).click();page.get_by_label('Type your question').wait_for(state='visible')
  return context,page,errors
 def ask(page,q,session):
  page.get_by_label('Type your question').fill(q)
  with page.expect_response('**/api/chat/stream',timeout=90000) as rr:page.get_by_role('button',name='Send question',exact=True).click()
  rr.value.finished();page.wait_for_timeout(150)
  events=[json.loads(s[6:]) for s in rr.value.text().splitlines() if s.startswith('data: ')]
  final=events[-1];a=final.get('answer',{});t=a.get('trace',{})
  rows.append({'session':session,'question':q,'status':t.get('status'),'intent':t.get('intent'),'answer_kind':t.get('answer_kind'),'provider':t.get('provider'),'latency_ms':t.get('timings',{}).get('request_ms'),'citations_valid':t.get('citations_valid'),'fallback_code':t.get('fallback_code')})
  assert final['type'] in {'gen_done','refusal','clarify'},final['type']
  print(session,q,t.get('status'),t.get('answer_kind'),flush=True)
  return a
 # Isolated browser workspace and actual resume, no screenshots of private data.
 context,page,errors=prepare()
 ask(page,'Who are you?','identity')
 with page.expect_response('**/api/documents/stream') as upload:page.locator('#fi').set_input_files('/home/rajeev/Documents/Resume_FEB.pdf')
 upload.value.finished();assert 'ingest_ready' in upload.value.text()
 for q in ['Who is Rajeev Gandhi?','What is his profession?','What projects has he built?','Explain his experience.','Where did you find that information?','Summarize everything we discussed.']:
  a=ask(page,q,'resume');assert a['trace']['status'] in {'answered','partial'},a['trace']['status']
 # Real citation expansion and actual server history.
 page.locator('#ans .chip').first.click();page.get_by_role('dialog',name='Engineering tools').wait_for();assert page.locator('.passage').inner_text().strip()
 page.get_by_role('button',name='History',exact=True).click();page.locator('.history-item').first.wait_for();page.locator('.history-item').first.click();page.locator('.overlay-body article').first.wait_for();page.get_by_role('button',name='Close tools').click()
 assert not errors,errors
 context.close()
 context,page,errors=prepare()
 # Actual NASA, full PDF: wait for actual completion, no simulated delays.
 with page.expect_response('**/api/documents/stream') as upload:page.locator('#fi').set_input_files(str(root/'data/nasa_systems_engineering_handbook.pdf'))
 upload.value.finished();events=[json.loads(s[6:]) for s in upload.value.text().splitlines() if s.startswith('data: ')]
 assert events[-1]['type']=='ingest_ready'
 print('NASA ready',events[-1],flush=True)
 rows.append({'session':'nasa-ingest','ready':events[-1],'extracted_pages':len([e for e in events if e['type']=='extract_page']),'chunks':len([e for e in events if e['type']=='chunk_created'])})
 for q in ['Compare Phase C and Phase D.','Explain logical decomposition.','Compare verification and validation.','Explain that in simple English.','Where exactly did you find that information?','Summarize everything we discussed.','What salary does NASA offer fresh software developers in Chennai?']:
  a=ask(page,q,'nasa')
  if 'salary' in q:assert a['trace']['status']=='refused'
  else:assert a['trace']['status'] in {'answered','partial'}
 ask(page,'Compare Phase C and Phase D.','nasa-display')
 assert page.locator('#ans p').count()>=2
 dims=page.locator('#answer-panel').evaluate('(e)=>({scroll:e.scrollHeight,client:e.clientHeight})');print('panel',dims,flush=True)
 if dims['scroll']>dims['client']:
  page.locator('#answer-panel').evaluate('e=>e.scrollTop=0');page.wait_for_timeout(300);assert page.locator('#answer-panel').evaluate('e=>e.scrollTop')<3
 assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
 page.screenshot(path=str(root/'screenshots/v9/nasa-answer.png'))
 page.get_by_role('button',name='Engineering tools',exact=True).click();page.get_by_role('button',name='Observatory',exact=True).click();page.locator('.overlay-body pre').wait_for();assert 'rewritten' in page.locator('.overlay-body pre').inner_text();page.screenshot(path=str(root/'screenshots/v9/observatory.png'));page.get_by_role('button',name='Close tools').click()
 page.set_viewport_size({'width':390,'height':844});page.wait_for_timeout(200);assert page.evaluate('document.documentElement.scrollWidth<=innerWidth');page.screenshot(path=str(root/'screenshots/v9/mobile.png'))
 assert not errors,errors
 context.close();b.close()
(root/'eval/v9_browser_release.json').write_text(json.dumps(rows,indent=2))
