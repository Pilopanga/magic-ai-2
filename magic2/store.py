"""Versioned local knowledge. No training or historical imports."""
import os, json, sqlite3, uuid, time, re, unicodedata
from pathlib import Path
from typing import Literal
from pydantic import BaseModel, Field, model_validator, ConfigDict
ROOT=Path(__file__).resolve().parents[1]
DECK=json.loads((ROOT/"data/deck.json").read_text())
class Lesson(BaseModel):
 model_config=ConfigDict(extra="forbid")
 source_id:str
 deck_version:str="rally-axe-v1"
 topic:str=Field(min_length=1,max_length=80)
 title:str=Field(min_length=1,max_length=200)
 before:str=Field(default="Desconocido",max_length=12000)
 unknown:str=Field(default="Acciones legales y cartas ocultas no verificadas",max_length=6000)
 decision_time:float|None=Field(default=None,ge=0,allow_inf_nan=False)
 evidence:list[dict]=Field(default_factory=list,max_length=100)
 action:str=Field(default="",max_length=4000)
 alternatives:str=Field(default="",max_length=4000)
 original_explanation:str=Field(default="",max_length=6000)
 interpretation:str=Field(default="",max_length=6000)
 after:str=Field(default="",max_length=6000)
 outcome:str=Field(default="",max_length=2000)
 correction:str=Field(default="",max_length=6000)
 confidence:Literal["unknown","low","medium","high"]="unknown"
 applicability:Literal["general","guide_only","adaptation","doubtful"]="adaptation"
 status:Literal["pending","approved","rejected","withdrawn"]="pending"
 verification:str="unverified"
 reviewer:str=Field(default="",max_length=100)
 score:Literal[-3,-1,0,1,3]|None=None
 evaluator_evidence:str=Field(default="",max_length=6000)
 split:Literal["train","validation","test"]="train"
 model:str|None=None
 decision_id:str|None=None
 @model_validator(mode="after")
 def temporal(self):
  if self.deck_version!=DECK["version"]:raise ValueError("Versión de mazo no registrada")
  if self.status=="approved" and (not self.reviewer.strip() or not self.interpretation.strip()):raise ValueError("Aprobar requiere revisor y enseñanza")
  for e in self.evidence:
   if set(e)!={"text","known_at"} or not isinstance(e["text"],str):raise ValueError("Evidencia inválida")
   t=e["known_at"]
   if self.decision_time is None or not isinstance(t,(int,float)) or not 0<=t<=self.decision_time:raise ValueError("Información futura o tiempo desconocido")
  if self.score==3 and (self.verification=="unverified" or not self.evaluator_evidence.strip()):raise ValueError("+3 requiere evidencia de verificación")
  return self
STOPWORDS=set("que qué cuál cuales cómo como cuándo cuando para por con una uno unos unas los las del las este esta estos estas ese esa sobre tenemos tengo puede puedo sólo solo según luego antes después sin sea ser son hay debe dónde donde porque porque de la el y o en un su sus lo al se es no si sí the and a an or is are to of in it do with this that from".split())
def keywords(text):
 text="".join(c for c in unicodedata.normalize("NFD",text.lower()) if unicodedata.category(c)!="Mn")
 return {t for t in re.findall(r"\w+",text) if len(t)>=3 and t not in STOPWORDS}
def now():return time.time()
class Store:
 def __init__(self,path=None):
  path=path or os.environ.get("MAGIC2_DATABASE") or ROOT/"data/library.sqlite"
  self.path=Path(path); self.path.parent.mkdir(parents=True,exist_ok=True)
  with self.db() as c:
   c.executescript("PRAGMA journal_mode=WAL; CREATE TABLE IF NOT EXISTS records(kind TEXT,id TEXT,body TEXT,PRIMARY KEY(kind,id)); CREATE TABLE IF NOT EXISTS revisions(id INTEGER PRIMARY KEY,kind TEXT,record_id TEXT,body TEXT,created REAL);")
 def db(self):return sqlite3.connect(self.path,timeout=30)
 def put(self,kind,body,id=None):
  id=id or uuid.uuid4().hex; body={**body,"id":id,"updated":now()}
  with self.db() as c:
   old=c.execute("SELECT body FROM records WHERE kind=? AND id=?",(kind,id)).fetchone()
   if old:c.execute("INSERT INTO revisions(kind,record_id,body,created) VALUES(?,?,?,?)",(kind,id,old[0],now()))
   c.execute("INSERT OR REPLACE INTO records VALUES(?,?,?)",(kind,id,json.dumps(body,ensure_ascii=False)))
  return body
 def patch(self,kind,id,changes,allowed=None):
  with self.db() as c:
   c.execute("BEGIN IMMEDIATE")
   row=c.execute("SELECT body FROM records WHERE kind=? AND id=?",(kind,id)).fetchone()
   if not row:raise ValueError("Registro no encontrado")
   body=json.loads(row[0])
   if allowed and body.get("status") not in allowed:raise ValueError("La tarea cambió de estado")
   body.update(changes);body["updated"]=now()
   c.execute("INSERT INTO revisions(kind,record_id,body,created) VALUES(?,?,?,?)",(kind,id,row[0],now()))
   c.execute("UPDATE records SET body=? WHERE kind=? AND id=?",(json.dumps(body,ensure_ascii=False),kind,id))
  return body
 def get(self,kind,id):
  with self.db() as c:r=c.execute("SELECT body FROM records WHERE kind=? AND id=?",(kind,id)).fetchone()
  if not r:raise ValueError("Registro no encontrado")
  return json.loads(r[0])
 def all(self,kind):
  with self.db() as c:r=c.execute("SELECT body FROM records WHERE kind=? ORDER BY rowid DESC",(kind,)).fetchall()
  return [json.loads(x[0]) for x in r]
 def save_lesson(self,item,id=None):
  lesson=Lesson.model_validate(item); source=self.get("source",lesson.source_id)
  if lesson.decision_id:
   decision=self.get("decision",lesson.decision_id)
   origin=decision.get("source_id")
   if origin and self.family(source["id"])!=self.family(origin):raise ValueError("La corrección debe conservar la familia de su material original")
  if lesson.split!=source["split"]:raise ValueError("La partición pertenece a la fuente completa")
  if lesson.decision_time is not None and source.get("duration") is not None and lesson.decision_time>source["duration"]:raise ValueError("Timestamp fuera del video")
  return self.put("lesson",lesson.model_dump(),id)
 def family(self,source_id):
  seen=set()
  while source_id:
   if source_id in seen:raise ValueError("Referencia de fuente circular")
   seen.add(source_id)
   source=self.get("source",source_id)
   parent=source.get("reference_id")
   if not parent:return source_id
   source_id=parent
 def retrieve(self,query,deck_version=DECK["version"],exclude_source=None):
  tokens=keywords(query)
  candidates=[]
  for x in self.all("lesson"):
   if x["status"]!="approved" or x["split"]!="train" or x["deck_version"]!=deck_version or (exclude_source and self.family(x["source_id"])==self.family(exclude_source)) or x["applicability"] not in ("general","adaptation"):continue
   # Only reviewed teaching is retrieved; no after/outcome or raw future transcript.
   text=x["title"]+" "+x["topic"]+" "+x["interpretation"]
   score=len(tokens & keywords(text))
   if score and (tokens & keywords(x["topic"]+" "+x["title"]) or score>=2):candidates.append((score,{"id":x["id"],"source_id":x["source_id"],"title":x["title"],"teaching":x["interpretation"],"verification":x["verification"],"reviewer":x["reviewer"]}))
  return [v for _,v in sorted(candidates,key=lambda z:-z[0])[:6]]
def seed(s):
 if s.all("source"):return
 guide=s.put("source",{"title":"Deck Guides · Mono Red Rally","kind":"guide","url":"https://deckguides.com/guides/pauper/mono-red-rally","status":"public_excerpt_review_pending","split":"train","deck_version":DECK["version"],"accessed":"2026-10-17","notes":"Primer público revisado. Variante sin Axe: +3 Synthesizer, +2 End the Festivities, -1 Reckless Impulse; sideboard diferente. No se extrajeron secciones restringidas."})
 s.put("source",{"title":"Video de referencia · AFvI8i8nZm0","kind":"video_link","url":"https://www.youtube.com/watch?v=AFvI8i8nZm0","status":"requires_authorized_file_or_transcript","split":"train","deck_version":DECK["version"],"notes":"Título, autor y transcripción no obtenidos. No se descargó el video."})
 # Concise paraphrases, total well under source word limit. All require human review.
 for title,topic,text,app in [
 ("Desarrollo temprano","desarrollo","La guía prioriza criaturas tempranas para obtener daño recurrente. Evaluar excepciones según mesa y recursos.","general"),
 ("Burn y bloqueadores","burn","Comparar daño directo con el combate habilitado al remover un bloqueador; incluir amenazas y respuestas desconocidas.","general"),
 ("Rally y Bushwhacker","secuenciación","Examinar el orden Emissary, Rally y Bushwhacker con kicker; verificar maná y criaturas beneficiadas.","general"),
 ("Artefactos y Blood","metalcraft","Antes de sacrificar un artefacto, revisar efectos sobre Tomb Raider y Galvanic Blast.","general"),
 ("Synthesizer no pertenece a nuestra lista","exilio","Las recomendaciones específicas de Experimental Synthesizer corresponden a otra variante.","guide_only"),
 ("Consejos absolutos requieren revisión","recursos","Revisar consejos de gastar todo el maná o atacar libremente: no garantizan la mejor decisión en cada posición.","doubtful")]:
  s.save_lesson(Lesson(source_id=guide["id"],title=title,topic=topic,interpretation=text,applicability=app,confidence="low").model_dump())

 user_source=s.put("source",{"title":"Orientaciones del usuario · consigna Magic AI 2.0","kind":"user_instruction","status":"reviewed_user_instruction","split":"train","deck_version":DECK["version"],"notes":"Consigna del usuario, sección 4. Hipótesis, no optimalidad verificada."})
 s.save_lesson(Lesson(source_id=user_source["id"],title="Burn: estudiar su valor según la posición",topic="burn",interpretation="Investigar cuándo conservar burn por su valor futuro, usarlo como removal para habilitar mejores ataques o como finisher. Son orientaciones del usuario, no reglas absolutas ni decisiones óptimas demostradas.",status="approved",reviewer="Usuario · orientación explícita en la consigna",applicability="general",confidence="medium",verification="user_stated_orientation").model_dump())
