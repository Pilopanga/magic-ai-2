"""Real Chromium DOM + FastAPI/SQLite; deterministic inference/worker doubles.
No user database, downloaded video, or live provider is used by this suite.
"""
import json,subprocess,os
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from magic2 import app as mod, media
from magic2.store import Store,ROOT
REAL_ASK=mod.llm.ask

@pytest.fixture
def browser_app(tmp_path,monkeypatch):
 from playwright.sync_api import sync_playwright
 import imageio_ffmpeg
 uploads=tmp_path/"uploads";uploads.mkdir()
 (tmp_path/"models/whisper-base").mkdir(parents=True)
 (tmp_path/"models/whisper-base/model.bin").touch()
 clip=tmp_path/"technical.mp4"
 subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),"-v","error","-f","lavfi","-i","color=c=green:s=320x180:d=2","-f","lavfi","-i","sine=frequency=440:duration=2","-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac","-shortest",str(clip)],check=True)
 monkeypatch.setattr(mod,"store",Store(tmp_path/"browser.sqlite"))
 monkeypatch.setattr(mod,"ROOT",tmp_path);monkeypatch.setattr(media,"ROOT",tmp_path)
 # No Whisper worker starts. Job control still uses the real persistence API.
 monkeypatch.setattr(mod,"start_transcription",lambda *a,**k:None)
 monkeypatch.setattr(mod.temporal,"launch",lambda *a,**k:{"id":"test-visual","status":"error","error":"Proveedor visual de prueba no configurado"})
 def fake(question,actions,lessons,model):
  if question=="FAIL":raise ValueError("Proveedor de prueba no disponible")
  return {"answer":"Respuesta de prueba; no es una evaluación de Qwen.","action_id":actions[0]["id"] if actions else None,"uncertainty":["Estado no verificado"],"lesson_ids":[x["id"] for x in lessons],"seconds":.1,"tokens_per_second":10,"model":model}
 monkeypatch.setattr(mod.llm,"ask",fake)
 monkeypatch.setattr(mod.llm,"inspect_frame",lambda b:{"visible_cards":[],"visible_state":"Fotograma técnico sin partida","unknown":["Estado desconocido"],"seconds":.1,"model":"test-vision"})
 # Real loopback HTTP transport, including browser multipart file bytes.
 import socket,threading,time,uvicorn,shutil
 shutil.copytree(ROOT/"static",tmp_path/"static")
 sock=socket.socket();sock.bind(("127.0.0.1",0));port=sock.getsockname()[1]
 async def test_host(scope,receive,send):
  if scope["type"]=="http":
   scope=dict(scope);scope["headers"]=[(k,v) for k,v in scope["headers"] if k not in (b"host",b"origin")]+[(b"host",b"127.0.0.1:8770")]
  await mod.app(scope,receive,send)
 server=uvicorn.Server(uvicorn.Config(test_host,log_level="error"))
 thread=threading.Thread(target=lambda:server.run(sockets=[sock]),daemon=True);thread.start()
 for _ in range(100):
  if server.started:break
  time.sleep(.05)
 assert server.started
 try:
  with sync_playwright() as pw:
   browser=pw.chromium.launch()
   page=browser.new_page(viewport={"width":1280,"height":900})
   errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
   page.route("**/api/models",lambda r:r.fulfill(json={"models":[{"name":"qwen3:8b","size":5000000000}],"loaded":[]}))
   page.goto(f"http://127.0.0.1:{port}/")
   yield page,mod.store,clip,None,errors
   browser.close()
 finally:
  server.should_exit=True;thread.join(timeout=10);sock.close()

def test_correction_browser_roundtrip(browser_app):
 from playwright.sync_api import expect
 p,s,clip,c,errors=browser_app
 p.locator('[data-page="teach"]').click()
 for question in ("Primer caso de burn","Segundo caso de combate"):
  p.locator('#ask [name=question]').fill(question)
  p.locator('#ask button').click()
  expect(p.locator('#notice')).to_contain_text("Respuesta guardada")
 decisions=s.all("decision");first=next(d for d in decisions if d["question"]=="Primer caso de burn")
 p.reload();p.locator('[data-page="teach"]').click()
 buttons=p.locator('[data-correct]')
 assert set(buttons.evaluate_all("els=>els.map(e=>e.dataset.correct)"))=={d["id"] for d in decisions}
 p.locator('#human [name=interpretation]').fill("STALE")
 p.locator('[data-correct="'+first['id']+'"]').click()
 expect(p.locator('#human [name=before]')).to_have_value(first["question"])
 expect(p.locator('#human [name=interpretation]')).to_have_value("")
 for field,value in {"title":"Burn revisado QA","interpretation":"Conservar burn si faltan datos; no es regla absoluta.","reviewer":"QA"}.items():p.locator('#human [name='+field+']').fill(value)
 p.locator('#human button').click()
 expect(p.locator('#notice')).to_contain_text("Enseñanza guardada")
 lesson=s.all("lesson")[0];assert lesson["decision_id"]==first["id"]
 p.locator('#ask [name=question]').fill("¿Cuándo conservar burn?");p.locator('#ask button').click()
 expect(p.locator('#notice')).to_contain_text("Respuesta guardada")
 assert s.all("decision")[0]["lesson_ids"]==[lesson["id"]]
 p.locator('#independent').click();expect(p.locator('#correctioncontext')).to_have_text("Enseñanza independiente")
 p.locator('#ask [name=question]').fill("FAIL");p.locator('#ask button').click()
 expect(p.locator('#notice')).to_contain_text("Inferencia local fallida")
 p.locator('#ask details summary').click();p.locator('#ask [name=actions]').fill("invalid")
 p.locator('#ask button').click();expect(p.locator('#notice')).to_contain_text("Usar id")
 assert not errors

def test_controls_and_screenshots(browser_app,monkeypatch):
 from playwright.sync_api import expect
 p,s,clip,c,errors=browser_app
 shots=Path(os.environ.get("MAGIC2_SCREENSHOTS",str(s.path.parent/"screenshots")));shots.mkdir(exist_ok=True,parents=True)
 p.locator('#study details summary').first.click()
 p.locator('#link [name=title]').fill("Referencia técnica QA")
 p.locator('#link [name=url]').fill("https://example.org/authorized")
 p.locator('#link button').click();expect(p.locator('#notice')).to_contain_text("Referencia guardada")
 assert p.locator('.source a').get_attribute('href')=='https://example.org/authorized'
 p.locator('[data-source]').first.click();expect(p.locator('#transcribe')).to_be_hidden()
 p.locator('#material details summary').last.click()
 p.locator('#transcript').fill('bad json');p.locator('#savetranscript').click();expect(p.locator('#notice')).to_contain_text('JSON inválido')
 p.locator('#transcript').fill('[{"start":0,"end":1,"text":"Conservar burn porque falta información"}]')
 p.locator('#savetranscript').click();expect(p.locator('#notice')).to_contain_text("Transcripción guardada")
 p.locator('#closematerial').click()
 p.locator('#upload [name=title]').fill("Clip técnico QA — NO es Magic")
 p.locator('#upload [name=file]').set_input_files(str(clip))
 p.locator('#upload [name=authorized]').check();p.locator('#upload button').click()
 expect(p.locator('#notice')).to_contain_text("Archivo importado")
 src=next(x for x in s.all('source') if x.get('file'))
 p.locator('[data-source="'+src['id']+'"]').click()
 p.locator('#transcribe').click();expect(p.locator('#jobs')).to_contain_text("En curso")
 p.locator('[data-action=pause]').click();expect(p.locator('#jobs')).to_contain_text("Pausada")
 p.locator('[data-action=resume]').click();expect(p.locator('#jobs')).to_contain_text("En curso")
 p.locator('[data-action=cancel]').click();expect(p.locator('#jobs')).to_contain_text("Cancelación solicitada")
 # Real frame decoding, while no worker or real inference starts.
 p.locator('#showframe').click();expect(p.locator('#frame')).to_be_visible()
 p.wait_for_function("document.querySelector('#frame').naturalWidth>0")
 p.locator('#inspectframe').click();expect(p.locator('#editor')).to_be_visible()
 p.locator('#consultbefore').click();expect(p.locator('#editerror')).to_contain_text("Guardar y aprobar")
 p.locator('#closedialog').click()
 p.locator('#reconstructionpanel summary').click();p.locator('#newreconstruction').click()
 p.locator('#savereconstruction').click();expect(p.locator('#notice')).to_contain_text("Asociación guardada")
 assert len(s.all('reconstruction'))==1
 p.locator('#reconstruction').fill('{"timestamp":1,"prior_frame_time":2}');p.locator('#savereconstruction').click();expect(p.locator('#notice')).to_contain_text('fotograma previo')
 p.locator('#newreconstruction').click()
 p.locator('#material').screenshot(path=str(shots/'material-desktop.png'))
 if not p.locator('#transcript').is_visible():p.locator('#material details summary').last.click()
 p.locator('#transcript').fill('[{"start":0.5,"end":1,"text":"Comentario técnico"}]');p.locator('#savetranscript').click()
 expect(p.locator('#notice')).to_contain_text('Transcripción guardada')
 p.locator('[data-time]').click();assert p.locator('#player').evaluate('e=>e.currentTime')>=.5
 p.locator('#player').evaluate('e=>e.play()');p.locator('#player').evaluate('e=>e.pause()')
 p.locator('#closematerial').click()
 p.locator('#search').fill('Revisión visual');expect(p.locator('[data-edit]')).to_have_count(1)
 p.locator('[data-edit]').click()
 p.locator('#edit [name=before]').fill('Mesa desconocida; clip técnico, no partida')
 p.locator('#edit [name=interpretation]').fill('No inferir cartas del clip técnico')
 p.locator('#edit [name=reviewer]').fill('QA');p.locator('#edit [name=status]').select_option('approved')
 p.locator('#editor').screenshot(path=str(shots/'editor-desktop.png'))
 p.locator('#edit button.primary').click();expect(p.locator('#editor')).not_to_be_visible()
 p.locator('[data-edit]').click();p.locator('#consultbefore').click()
 expect(p.locator('#notice')).to_contain_text('Consulta guardada')
 assert s.all('decision')[0]['consultation']=='pre_decision_only'
 p.locator('[data-page=study]').click();p.locator('#search').fill('');p.locator('#filter').select_option('approved')
 expect(p.locator('[data-edit]')).to_have_count(1)
 p.locator('#filter').select_option('')
 for width,label in ((1280,'desktop'),(390,'mobile')):
  p.set_viewport_size({'width':width,'height':900 if width==1280 else 844})
  for name in ('study','teach','play','progress'):
   p.locator('[data-page='+name+']').click()
   if name=='progress':expect(p.locator('#modelinfo')).to_contain_text('qwen3:8b')
   if name=='play':expect(p.locator('#play')).to_contain_text('PENDIENTE DE INTEGRACIÓN')
   p.evaluate('window.scrollTo(0,0)');p.wait_for_timeout(100)
   p.screenshot(path=str(shots/(name+'-'+label+'.png')),full_page=True)
   assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'),name
  p.locator('[data-page=study]').click();p.locator('[data-edit]').first.click()
  p.locator('#editor').screenshot(path=str(shots/('editor-'+label+'.png')))
  p.locator('#closedialog').click()
  p.locator('[data-source="'+src['id']+'"]').click()
  p.locator('#material').screenshot(path=str(shots/('material-'+label+'.png')))
  p.locator('#closematerial').click()
 assert not errors


@pytest.mark.skipif(not os.environ.get("MAGIC2_REAL_LLM"),reason="Opt-in local Ollama integration")
def test_real_qwen_browser_correction(browser_app,monkeypatch):
 from playwright.sync_api import expect
 p,s,clip,c,errors=browser_app
 monkeypatch.setattr(mod.llm,"ask",REAL_ASK)
 p.locator('[data-page=teach]').click()
 p.locator('#ask [name=question]').fill('Diagnóstico de interfaz, no partida: faltan mesa y maná. ¿Puedo decidir un uso de burn?')
 p.locator('#ask button').click();expect(p.locator('#notice')).to_contain_text('Respuesta guardada',timeout=160000)
 decision=s.all('decision')[0]
 assert decision['digest'] and decision['parameter_updates']==0
 p.reload();p.locator('[data-page=teach]').click();p.locator('[data-correct="'+decision['id']+'"]').click()
 for field,value in {'title':'Burn QA temporal','interpretation':'No decidir burn sin información de la posición. Preferencia de prueba, no regla óptima.','reviewer':'QA','before':'Mesa y maná desconocidos'}.items():p.locator('#human [name='+field+']').fill(value)
 p.locator('#human button').click();expect(p.locator('#notice')).to_contain_text('Enseñanza guardada')
 lesson=s.all('lesson')[0];assert lesson['decision_id']==decision['id']
 p.locator('#ask [name=question]').fill('¿Qué información falta antes de decidir burn?');p.locator('#ask button').click()
 expect(p.locator('#notice')).to_contain_text('Respuesta guardada',timeout=160000)
 assert lesson['id'] in [l['id'] for l in s.all('decision')[0]['retrieved']]
 assert not errors


@pytest.mark.parametrize("live",[False,pytest.param(True,marks=pytest.mark.skipif(not os.environ.get("MAGIC2_REAL_LLM"),reason="Opt-in real Qwen guided flow"))])
def test_guided_video_review(browser_app,monkeypatch,live):
 from playwright.sync_api import expect
 from magic2 import study
 p,s,clip,c,errors=browser_app
 if live:monkeypatch.setattr(mod.llm,'ask',REAL_ASK)
 import shutil
 target=s.path.parent/'uploads'/'qa.mp4';shutil.copyfile(clip,target)
 src=s.put('source',{'title':'Sesión QA, no partida','file':'qa.mp4','width':320,'duration':2,'sha256':'qa','split':'train','deck_version':'rally-axe-v1','status':'ready'})
 t=s.put('transcript',{'segments':[{'start':.7,'end':1.5,'text':'I think we should attack SECRET_FUTURE'}]})
 s.patch('source',src['id'],{'transcript_id':t['id']})
 session=study.prepare(s,src['id'],study.Prepare(windows=[study.Window(start=.7,end=1.5)]))
 p.goto(p.url+'?study='+src['id'])
 expect(p.locator('#studyeditor')).to_be_visible()
 p.locator('[data-case]').click();expect(p.locator('#originalcomment')).not_to_be_visible()
 expect(p.locator('#revealcase')).to_be_disabled()
 f=p.locator('#priorform')
 f.locator('[name=frame_time]').fill('0.3')
 f.locator('[name=before]').fill('Fotograma técnico, sin mesa de Magic')
 f.locator('[name=unknown]').fill('Todo estado de juego')
 f.locator('[name=reviewer]').fill('QA')
 f.locator('[name=frame_confirmed]').check()
 f.locator('button.primary').click();expect(p.locator('#studyerror')).to_contain_text('Análisis guardado',timeout=160000)
 decision=s.all('decision')[0];assert 'SECRET_FUTURE' not in decision['question']
 p.locator('#revealcase').click();expect(p.locator('#originalcomment')).to_contain_text('SECRET_FUTURE')
 r=p.locator('#reviewform');r.locator('[name=interpretation]').fill('No inventar estado')
 r.locator('[name=status]').select_option('approved');r.locator('button.primary').click()
 expect(p.locator('#studyerror')).to_contain_text('Revisión guardada')
 assert s.all('lesson')[0]['applicability']=='guide_only'
 p.reload();p.locator('[data-case]').click();expect(r.locator('[name=status]')).to_have_value('approved')
 r.locator('[name=status]').select_option('rejected');r.locator('button.primary').click();expect(p.locator('#studyerror')).to_contain_text('Revisión guardada')
 assert len(s.all('lesson'))==1 and s.all('lesson')[0]['status']=='rejected'
 p.set_viewport_size({'width':390,'height':844})
 assert p.locator('#studyeditor').evaluate('e=>e.scrollWidth<=e.clientWidth')
 p.locator('#closestudy').click();expect(p.locator('#studyeditor')).not_to_be_visible()
 assert not errors


def test_visual_draft_browser_review(browser_app,monkeypatch):
 from playwright.sync_api import expect
 from magic2 import study,temporal
 import shutil
 p,s,clip,_,errors=browser_app
 shutil.copyfile(clip,s.path.parent/'uploads'/'visual.mp4')
 src=s.put('source',{'title':'Visual QA','file':'visual.mp4','width':320,'duration':2,'sha256':'qa','split':'train'})
 t=s.put('transcript',{'segments':[{'start':.7,'end':1.5,'text':'SECRET_FUTURE'}]})
 s.patch('source',src['id'],{'transcript_id':t['id']})
 session=study.prepare(s,src['id'],study.Prepare(windows=[study.Window(start=.7,end=1.5)]))
 cid=session['case_ids'][0]
 def fake_launch(store,id,options):
  snap=temporal.Snapshot(frame_id=0,own_life=20).model_dump()
  r=store.put('temporal_analysis',{'case_id':id,'source_id':src['id'],'side':'prior','cutoff':.7,'prior_revision':0,'seconds':.1,'method':'test','frames':[{'frame_id':0,'timestamp':.3}], 'reading':{'snapshots':[snap],'changes':[],'unknown':['Test, not recognition']},'draft':{'before':'Propuesta de prueba','unknown':'Mesa desconocida','frame_time':.3}})
  return {'id':'done','status':'completed','result_id':r['id']}
 monkeypatch.setattr(mod.temporal,'launch',fake_launch)
 p.goto(p.url+'?study='+src['id']);p.locator('[data-case]').click()
 p.locator('#autovideo').click()
 f=p.locator('#priorform')
 expect(f.locator('[name=before]')).to_have_value('Propuesta de prueba')
 expect(f.locator('[name=frame_confirmed]')).not_to_be_checked()
 expect(p.locator('#revealcase')).to_be_disabled()
 f.locator('[name=before]').fill('Corrección humana de prueba')
 f.locator('[name=reviewer]').fill('QA');f.locator('[name=frame_confirmed]').check()
 f.locator('button.primary').click()
 expect(p.locator('#studyerror')).to_contain_text('Análisis guardado')
 assert 'SECRET_FUTURE' not in s.all('decision')[0]['question']
 review=s.all('temporal_human_review')[0]
 assert review['confirmed'] and review['changed_text_fields']==['before']
 # Re-analysis must not overwrite a corrected observation.
 p.locator('#autovideo').click()
 expect(f.locator('[name=before]')).to_have_value('Corrección humana de prueba')
 for width in (1280,390):
  p.set_viewport_size({'width':width,'height':900})
  assert p.locator('#studyeditor').evaluate('e=>e.scrollWidth<=e.clientWidth')
  shots=ROOT/'reports'/'temporal-ui';shots.mkdir(parents=True,exist_ok=True)
  p.locator('#studyeditor').screenshot(path=str(shots/('visual-'+str(width)+'.png')))
 assert not errors
