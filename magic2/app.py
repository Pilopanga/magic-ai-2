"""Loopback web application. No legacy engine writes or remote AI calls."""
import hashlib,json,os,secrets,subprocess,sys,threading
from pathlib import Path
from typing import Literal
from fastapi import FastAPI,Request,HTTPException,UploadFile,File,Form
from fastapi.responses import FileResponse,JSONResponse,Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel,Field,ConfigDict
from .store import Store,ROOT,DECK,Lesson,seed
from . import media,llm
TOKEN=secrets.token_urlsafe(32)
store=Store();seed(store)
app=FastAPI(title="Magic AI 2.0")
job_lock=threading.Lock()
for job in store.all("job"):
 if job["status"] in ("running","paused","cancel_requested","committing"):
  job["status"]="interrupted";store.put("job",job,job["id"])
@app.middleware("http")
async def local_only(request:Request,call_next):
 host=request.headers.get("host","")
 if host not in ("127.0.0.1:8770","localhost:8770","testserver"):return JSONResponse({"detail":"Host no permitido"},403)
 if request.method not in ("GET","HEAD","OPTIONS"):
  if request.headers.get("x-token")!=TOKEN:return JSONResponse({"detail":"Recargá la aplicación"},403)
  if request.headers.get("origin") not in (None,"http://127.0.0.1:8770","http://localhost:8770"):return JSONResponse({"detail":"Origen no permitido"},403)
 return await call_next(request)
@app.exception_handler(ValueError)
async def invalid(request,exc):return JSONResponse({"detail":str(exc)},400)
@app.get("/")
def index():return FileResponse(ROOT/"static/index.html")
app.mount("/static",StaticFiles(directory=ROOT/"static"),name="static")
@app.get("/api/state")
def state():
 return {"token":TOKEN,"deck":DECK,"sources":store.all("source"),"lessons":store.all("lesson"),"jobs":store.all("job"),"decisions":[{k:v for k,v in x.items() if k!="prompt"} for x in store.all("decision")[:20]],"parameter_updates":0}
class Source(BaseModel):
 title:str=Field(min_length=1,max_length=200)
 url:str=Field(default="",max_length=2000)
 split:Literal["train","validation","test"]="train"
 reference_id:str|None=None
@app.post("/api/sources")
def source(s:Source):
 if s.reference_id and store.get("source",s.reference_id)["split"]!=s.split:raise ValueError("Conservar la partición de la fuente original")
 if s.url and not s.url.startswith(("https://","http://")):raise ValueError("Usar un enlace HTTP")
 return store.put("source",{**s.model_dump(),"kind":"reference","status":"requires_authorized_file_or_transcript","deck_version":DECK["version"]})
@app.post("/api/upload")
async def upload(file:UploadFile=File(...),authorized:bool=Form(...),title:str=Form(...),split:str=Form("train"),reference_id:str=Form("")):
 if not authorized:raise ValueError("Confirmar permiso para procesar el archivo")
 if split not in ("train","validation","test"):raise ValueError("Partición inválida")
 if reference_id:
  ref=store.get("source",reference_id)
  if ref["split"]!=split:raise ValueError("Usar la misma partición que la referencia")
 suffix=Path(file.filename or "").suffix.lower()
 if suffix not in (".mp4",".mkv",".mov",".webm",".wav",".mp3",".m4a"):raise ValueError("Formato no admitido")
 name=secrets.token_hex(16)+suffix;path=ROOT/"uploads"/name
 size=0;digest=hashlib.sha256()
 try:
  with path.open("wb") as f:
   while chunk:=await file.read(1024*1024):
    size+=len(chunk)
    if size>4*1024**3:raise ValueError("Límite de archivo: 4 GB")
    f.write(chunk);digest.update(chunk)
  try: facts=media.probe(path)
  except media.av.error.FFmpegError as exc: raise ValueError("No se pudo leer el archivo multimedia; comprobar formato y contenido") from exc
  for s in store.all("source"):
   if s.get("sha256")==digest.hexdigest():raise ValueError("Material duplicado: usar su fuente original, sin dividirlo entre conjuntos")
  return store.put("source",{"title":title[:200],"kind":"local_media","status":"ready","split":split,"deck_version":DECK["version"],"file":name,"sha256":digest.hexdigest(),"bytes":size,"authorized_by_user":True,"reference_id":reference_id or None,**facts})
 except Exception as exc:
  path.unlink(missing_ok=True)
  if isinstance(exc,ValueError):raise
  raise ValueError("No se pudo leer el archivo multimedia; comprobar formato y contenido") from exc
@app.get("/api/source/{id}/media")
def video(id):
 s=store.get("source",id)
 if not s.get("file"):raise ValueError("La fuente no tiene archivo local")
 return FileResponse(ROOT/"uploads"/s["file"])
@app.get("/api/source/{id}/frame")
def frame(id,t:float):return Response(media.frame(store.get("source",id),t),media_type="image/jpeg")
@app.post("/api/source/{id}/transcript")
def transcript(id,segments:list[dict]):
 r=media.import_segments(store,id,segments);media.candidates(store,id);return r
@app.get("/api/source/{id}/transcript")
def read_transcript(id):
 s=store.get("source",id);return store.get("transcript",s["transcript_id"]) if s.get("transcript_id") else {"segments":[]}
def start_transcription(job_id):
 return subprocess.Popen([sys.executable,"-m","magic2.media",job_id],cwd=ROOT,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))

@app.post("/api/source/{id}/transcribe")
def transcribe(id):
 source=store.get("source",id)
 if not source.get("file"):raise ValueError("Importar primero un archivo autorizado")
 if source.get("transcript_id"):raise ValueError("La fuente ya tiene transcripción")
 if not (ROOT/"models/whisper-base/model.bin").exists():raise ValueError("Modelo Whisper local pendiente de instalación")
 with job_lock:
  if any(j["status"] in ("running","paused","cancel_requested","committing") for j in store.all("job")):raise ValueError("Ya hay una transcripción activa")
  job=store.put("job",{"source_id":id,"status":"running","progress_seconds":0})
  start_transcription(job["id"])
 return job
@app.post("/api/job/{id}/{action}")
def job_control(id,action:str):
 if action not in ("pause","resume","cancel"):raise ValueError("Control inválido")
 j=store.get("job",id)
 if j["status"] not in ("running","paused"):raise ValueError("La tarea ya terminó")
 return store.patch("job",id,{"status":{"pause":"paused","resume":"running","cancel":"cancel_requested"}[action]},allowed=("running","paused"))
@app.post("/api/lessons")
def create(l:Lesson):return store.save_lesson(l.model_dump())
@app.put("/api/lessons/{id}")
def edit(id,l:Lesson):
 old=store.get("lesson",id)
 if old["source_id"]!=l.source_id:raise ValueError("La fuente de una lección es inmutable")
 return store.save_lesson(l.model_dump(),id)
class Query(BaseModel):
 question:str=Field(min_length=1,max_length=10000)
 model:Literal["qwen3.5:4b","qwen3:8b","qwen3.5:9b"]="qwen3:8b"
 actions:list[dict]=Field(default_factory=list,max_length=100)
 source_id:str|None=None
@app.post("/api/ask")
def ask(q:Query):
 ids=[]
 for a in q.actions:
  if set(a)!={"id","label"} or not isinstance(a["id"],str) or not isinstance(a["label"],str):raise ValueError("Cada acción necesita id y label")
  ids.append(a["id"])
 if len(set(ids))!=len(ids):raise ValueError("IDs de acciones duplicados")
 if q.source_id:store.get("source",q.source_id)
 lessons=store.retrieve(q.question,exclude_source=q.source_id)
 try:r=llm.ask(q.question,q.actions,lessons,q.model)
 except Exception as e:
  store.put("inference_error",{"model":q.model,"error":str(e)[:1000]})
  raise HTTPException(503,"Inferencia local fallida: "+str(e)[:400])
 return store.put("decision",{**r,"question":q.question,"actions":q.actions,"retrieved":lessons,"source_id":q.source_id,"split":store.get("source",q.source_id)["split"] if q.source_id else "train","input_authority":"human_supplied_not_engine_verified"})
@app.get("/api/models")
def models():
 import httpx
 try:
  with httpx.Client(trust_env=False,timeout=3) as c:
   return {"models":c.get(llm.URL+"/api/tags").json().get("models",[]),"loaded":c.get(llm.URL+"/api/ps").json().get("models",[])}
 except Exception:return {"models":[],"loaded":[],"error":"Servidor local no disponible"}
@app.post("/api/source/{id}/inspect")
def inspect(id,t:float):
 source=store.get("source",id)
 try:
  result=llm.inspect_frame(media.frame(source,t))
 except ValueError:raise
 except Exception as e:raise HTTPException(503,"Análisis visual local fallido: "+str(e)[:300])
 record=store.put("visual_review",{"source_id":id,"timestamp":t,**result})
 lesson=store.save_lesson(Lesson(source_id=id,topic="observación",title=f"Revisión visual en {t:.1f}s",before="Candidatos sin verificar: "+result["visible_state"],unknown="; ".join(result["unknown"])+"; acciones legales no verificadas",decision_time=t,evidence=[{"known_at":t,"text":"Fotograma local seleccionado; interpretación visual incierta"}],interpretation="Revisar cartas candidatas: "+", ".join(result["visible_cards"]),model=result["model"],split=source["split"]).model_dump())
 return {"review":record,"lesson":lesson}

class Consult(BaseModel):
 model:Literal["qwen3.5:4b","qwen3:8b"]="qwen3:8b"
@app.post("/api/lessons/{id}/consult")
def consult(id,options:Consult):
 lesson=store.get("lesson",id)
 if lesson["status"]!="approved" or lesson["before"].strip().lower() in ("","desconocido"):
  raise ValueError("Guardar y aprobar primero una descripción revisada del estado previo")
 # Explicit allowlist: no chosen action, title, teaching, correction, commentary or outcome.
 before={k:lesson[k] for k in ("deck_version","before","unknown","decision_time","evidence")}
 question="Analizá este estado previo revisado. Señalá alternativas y datos faltantes sin inventar un menú legal.\n"+json.dumps(before,ensure_ascii=False)
 result=ask(Query(question=question,source_id=lesson["source_id"],model=options.model))
 return store.patch("decision",result["id"],{"origin_lesson_id":id,"origin_lesson_updated":lesson["updated"],"consultation":"pre_decision_only"})


from . import reconstruction
@app.post("/api/source/{id}/reconstructions")
def save_reconstruction(id,value:reconstruction.Reconstruction):
 return reconstruction.save(store,id,value)

@app.get("/api/source/{id}/reconstructions")
def reconstructions(id):
 store.get("source",id)
 return [r for r in store.all("reconstruction") if r["source_id"]==id]


from . import study
@app.post("/api/source/{id}/study-session")
def prepare_study(id,options:study.Prepare):return study.prepare(store,id,options)
@app.get("/api/source/{id}/study-session")
def read_study(id):
 store.get("source",id)
 session=next((x for x in store.all("study_session") if x["source_id"]==id),None)
 return {"session":session,"cases":[study.public_case(store.get("study_case",cid)) for cid in session["case_ids"]] if session else []}
@app.get("/api/source/{id}/transcript-audit")
def audit_transcript(id):return study.transcript_audit(store,id)
@app.get("/api/study/{id}")
def read_case(id):
 case=study.public_case(store.get("study_case",id))
 if case.get("analysis_id"):
  decision=store.get("decision",case["analysis_id"])
  case["analysis"]={k:decision.get(k) for k in ("answer","uncertainty","model","seconds","human_exposed_to_future")}
 return case
@app.put("/api/study/{id}/prior")
def edit_prior(id,prior:study.Prior):return study.public_case(study.save_prior(store,id,prior))
@app.post("/api/study/{id}/analyze")
def analyze_case(id):
 try:return study.analyze(store,id,llm.ask)
 except ValueError:raise
 except Exception as exc:raise HTTPException(503,"Análisis local no disponible: "+str(exc)[:300])
@app.post("/api/study/{id}/reveal")
def reveal_case(id):return study.public_case(study.reveal(store,id))
@app.post("/api/study/{id}/review")
def review_case(id,value:study.Review):return study.public_case(study.review(store,id,value))


from . import temporal
# A restart cannot resume an in-process inference; preserve its record as interrupted.
for visual_job in store.all("temporal_job"):
 if visual_job["status"]=="running":store.patch("temporal_job",visual_job["id"],{"status":"interrupted","error":"Servidor reiniciado; volver a analizar sin borrar resultados previos"})
@app.post("/api/study/{id}/visual")
def start_visual(id,options:temporal.Options):return temporal.launch(store,id,options)
@app.get("/api/visual-job/{id}")
def visual_job_status(id):return store.get("temporal_job",id)
def allowed_visual(id):
 result=store.get("temporal_analysis",id);case=store.get("study_case",result["case_id"])
 if result["side"]=="post" and not case["revealed"]:raise ValueError("Revelar la jugada antes de leer su análisis posterior")
 return result
@app.get("/api/visual/{id}")
def visual_result(id):return allowed_visual(id)
@app.get("/api/study/{id}/visual")
def visual_history(id):
 case=store.get("study_case",id)
 return [{"id":r["id"],"side":r["side"],"seconds":r["seconds"],"cutoff":r["cutoff"],"prior_revision":r["prior_revision"]} for r in store.all("temporal_analysis") if r["case_id"]==id and (r["side"]=="prior" or case["revealed"])]
@app.get("/api/visual/{id}/frame/{index}")
def visual_frame(id,index:int,region:str="full_native"):
 result=allowed_visual(id)
 if not 0<=index<len(result["frames"]):raise ValueError("Fotograma inexistente")
 source=store.get("source",result["source_id"]);f=result["frames"][index]
 actual,img=temporal.preceding_frame(ROOT/"uploads"/source["file"],f["timestamp"])
 views=temporal.images_for([{"frame_id":index,"timestamp":actual,"image":img}])
 view=next((x for x in views if x["region"]==region),None)
 if not view:raise ValueError("Región inválida")
 return Response(view["bytes"],media_type="image/jpeg")
