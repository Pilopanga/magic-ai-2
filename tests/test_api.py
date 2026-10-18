import pytest
from fastapi.testclient import TestClient
from magic2 import app as mod
from magic2.store import Store
@pytest.fixture
def client(tmp_path,monkeypatch):
 monkeypatch.setattr(mod,"store",Store(tmp_path/"web.sqlite"))
 with TestClient(mod.app) as c:
  c.headers["x-token"]=mod.TOKEN
  yield c
def test_csrf_host(client):
 assert client.post("/api/sources",json={"title":"x"},headers={"x-token":"wrong"}).status_code==403
 assert client.get("/api/state",headers={"host":"evil.test"}).status_code==403
 assert client.post("/api/sources",json={"title":"x"},headers={"origin":"https://evil.test"}).status_code==403
def test_correction_roundtrip(client):
 s=client.post("/api/sources",json={"title":"Reviewed demo"}).json()
 lesson={"source_id":s["id"],"title":"Burn","topic":"burn","interpretation":"Conservar según posición","status":"approved","reviewer":"QA"}
 r=client.post("/api/lessons",json=lesson);assert r.status_code==200
 id=r.json()["id"];lesson["correction"]="Ajustada";lesson["status"]="withdrawn"
 assert client.put("/api/lessons/"+id,json=lesson).status_code==200
 assert client.get("/api/state").json()["lessons"][0]["correction"]=="Ajustada"
def test_invalid_transcript(client):
 s=client.post("/api/sources",json={"title":"Video"}).json()
 assert client.post("/api/source/"+s["id"]+"/transcript",json=[{"start":4,"end":2,"text":"x"}]).status_code==400
 assert client.post("/api/source/"+s["id"]+"/transcribe",json={}).status_code==400
def test_model_failure(client,monkeypatch):
 def fail(*a,**k):raise ValueError("offline")
 monkeypatch.setattr(mod.llm,"ask",fail)
 r=client.post("/api/ask",json={"question":"Burn"});assert r.status_code==503
 assert len(mod.store.all("inference_error"))==1
def test_actions_validation(client):
 assert client.post("/api/ask",json={"question":"x","actions":[{"id":"1"}]}).status_code==400
 assert client.post("/api/ask",json={"question":"x","actions":[{"id":"1","label":"a"},{"id":"1","label":"b"}]}).status_code==400
def test_job_terminal_cannot_be_overwritten(client):
 j=mod.store.put("job",{"status":"completed"})
 assert client.post("/api/job/"+j["id"]+"/cancel",json={}).status_code==400
def test_job_progress_preserves_pause(client):
 j=mod.store.put("job",{"status":"running","progress_seconds":0})
 assert client.post("/api/job/"+j["id"]+"/pause",json={}).status_code==200
 mod.store.patch("job",j["id"],{"progress_seconds":2})
 assert mod.store.get("job",j["id"])["status"]=="paused"
 assert client.post("/api/job/"+j["id"]+"/resume",json={}).json()["status"]=="running"
 assert client.post("/api/job/"+j["id"]+"/cancel",json={}).json()["status"]=="cancel_requested"
def test_bad_media_and_missing_fields(client):
 r=client.post("/api/upload",data={"authorized":"true","title":"bad"},files={"file":("bad.mp4",b"not a video","video/mp4")})
 assert r.status_code==400
 src=client.post("/api/sources",json={"title":"No file"}).json()
 assert client.get("/api/source/"+src["id"]+"/media").status_code==400
 assert client.post("/api/source/"+src["id"]+"/transcript",json=[{"text":"missing timestamps"}]).status_code==400
def test_verified_score_and_future_rejected_http(client):
 src=client.post("/api/sources",json={"title":"Source"}).json()
 base={"source_id":src["id"],"title":"x","topic":"x"}
 assert client.post("/api/lessons",json={**base,"score":3}).status_code==422
 assert client.post("/api/lessons",json={**base,"decision_time":2,"evidence":[{"text":"future","known_at":3}]}).status_code==422
def test_consult_excludes_future_and_family(client,monkeypatch):
 src=client.post("/api/sources",json={"title":"Video"}).json()
 base={"source_id":src["id"],"title":"SECRET_TITLE","topic":"burn","before":"Lightning Bolt en mano propia; mesa desconocida","unknown":"Mano rival desconocida","status":"approved","reviewer":"QA","interpretation":"SECRET_TEACHING","action":"SECRET_ACTION","original_explanation":"SECRET_COMMENT","after":"SECRET_AFTER","outcome":"SECRET_RESULT","correction":"SECRET_CORRECTION"}
 lesson=client.post("/api/lessons",json=base).json()
 alias=client.post("/api/sources",json={"title":"Corrección vinculada","reference_id":src["id"]}).json()
 client.post("/api/lessons",json={**base,"source_id":alias["id"],"title":"Lightning Bolt","interpretation":"SECRET_ALIAS"})
 seen={}
 def fake(question,actions,lessons,model):
  seen.update(question=question,actions=actions,lessons=lessons)
  return {"answer":"Datos insuficientes","action_id":None,"uncertainty":["mesa"],"lesson_ids":[],"seconds":0,"model":model}
 monkeypatch.setattr(mod.llm,"ask",fake)
 r=client.post("/api/lessons/"+lesson["id"]+"/consult",json={})
 assert r.status_code==200
 assert "SECRET_" not in str(seen)
 assert seen["actions"]==[] and seen["lessons"]==[]
 assert r.json()["origin_lesson_id"]==lesson["id"]
 assert r.json()["source_id"]==src["id"]
def test_consult_needs_review(client):
 src=client.post("/api/sources",json={"title":"x"}).json()
 lesson=client.post("/api/lessons",json={"source_id":src["id"],"title":"x","topic":"x"}).json()
 assert client.post("/api/lessons/"+lesson["id"]+"/consult",json={}).status_code==400
def test_correction_cannot_escape_reserved_source(client):
 src=client.post("/api/sources",json={"title":"Reserved","split":"test"}).json()
 assert client.post("/api/sources",json={"title":"Leak","reference_id":src["id"],"split":"train"}).status_code==400
 decision=mod.store.put("decision",{"source_id":src["id"],"split":"test"})
 unrelated=client.post("/api/sources",json={"title":"Unrelated"}).json()
 base={"source_id":unrelated["id"],"title":"Correction","topic":"burn","decision_id":decision["id"]}
 assert client.post("/api/lessons",json=base).status_code==400
 linked=client.post("/api/sources",json={"title":"Correct","reference_id":src["id"],"split":"test"}).json()
 assert client.post("/api/lessons",json={**base,"source_id":linked["id"],"split":"test"}).status_code==200
 assert not mod.store.retrieve("burn")
