"""Reviewed video decisions. Candidate text never becomes a prior observation."""
import hashlib,json,re
from typing import Literal
from pydantic import BaseModel,ConfigDict,Field,model_validator
from .store import Lesson

# Suggestions only: original ASR is never rewritten. No fuzzy auto-correction.
CARD_ALIASES={
 "burning triamissary":"Burning-Tree Emissary", "burning tramisery":"Burning-Tree Emissary",
 "burning tremacery":"Burning-Tree Emissary", "burning triamisary":"Burning-Tree Emissary",
 "burning triamiseric":"Burning-Tree Emissary", "valderna epicure":"Voldaren Epicure",
 "goblin 2-matered":"Goblin Tomb Raider", "goblin bushwacker":"Goblin Bushwhacker",
 "rens resolve":"Wrenn's Resolve", "bershler rangers":"Birchlore Rangers",
 "birch lore rangers":"Birchlore Rangers", "kest of the fire":"Cast into the Fire",
 "relic of pregnidus":"Relic of Progenitus", "four-valued r&p gear":"Voldaren Epicure",
}
def asr_flags(text):
 return [{"heard":k,"suggestion":v,"status":"unverified"} for k,v in CARD_ALIASES.items() if k in text.lower()]

def transcript_audit(store,source_id):
 source=store.get("source",source_id)
 transcript=store.get("transcript",source["transcript_id"])
 return {"segments":len(transcript["segments"]),"last_end":transcript["segments"][-1]["end"] if transcript["segments"] else 0,"card_name_flags":[{"start":x["start"],"end":x["end"],"suggestions":asr_flags(x["text"])} for x in transcript["segments"] if asr_flags(x["text"])],"automatic_replacements":0}

class Window(BaseModel):
 model_config=ConfigDict(extra="forbid")
 start:float=Field(ge=0,allow_inf_nan=False)
 end:float=Field(gt=0,allow_inf_nan=False)
 topic:str=Field(default="decisión",max_length=80)
 @model_validator(mode="after")
 def ordered(self):
  if self.end<=self.start or self.end-self.start>90:raise ValueError("Ventana inválida; máximo 90 segundos")
  return self
class Prepare(BaseModel):
 count:int=Field(default=18,ge=10,le=20)
 after_seconds:float=Field(default=0,ge=0,allow_inf_nan=False)
 windows:list[Window]=Field(default_factory=list,max_length=20)

def prepare(store,source_id,options):
 source=store.get("source",source_id)
 if not source.get("file") or not source.get("width") or not source.get("transcript_id"):raise ValueError("Se necesita video local con transcripción completa")
 previous=next((s for s in store.all("study_session") if s["source_id"]==source_id),None)
 if previous:return previous
 transcript=store.get("transcript",source["transcript_id"]);segments=transcript["segments"]
 windows=options.windows
 if not windows:
  windows=[];last=-100
  for i,x in enumerate(segments):
   text=x["text"].lower()
   if x["start"]<options.after_seconds or x["start"]-last<22:continue
   if not re.search(r"i (?:think|could|probably|can|don't|was going|guess)|we (?:want|could|should)|because|do i want",text):continue
   if not re.search(r"attack|kill|bolt|burn|mana|keep|rally|bush|artifact|synth|block|cast|play|pass", " ".join(y["text"].lower() for y in segments[i:i+3])):continue
   end=min(source["duration"],segments[min(i+2,len(segments)-1)]["end"])
   windows.append(Window(start=x["start"],end=end));last=x["start"]
   if len(windows)>=options.count:break
 ids=[]
 for w in windows:
  if w.end>source["duration"]:raise ValueError("Ventana fuera del video")
  excerpt=[x for x in segments if x["start"]<w.end and x["end"]>w.start]
  if not excerpt:raise ValueError("Ventana sin comentarios transcritos")
  key=hashlib.sha256((source_id+transcript["id"]+str(w.start)).encode()).hexdigest()[:32]
  store.put("study_case",{"source_id":source_id,"source_sha256":source["sha256"],"transcript_id":transcript["id"],"split":source["split"],"candidate_start":w.start,"candidate_end":w.end,"topic":w.topic,"commentary_segments":excerpt,"prior":{"timestamp":w.start,"frame_time":max(0,w.start-3),"before":"","unknown":"Mano rival, biblioteca y acciones legales no verificadas","reviewer":"","frame_confirmed":False},"prior_revision":0,"revealed":False,"status":"pending","source_deck_note":"Lista del video pendiente de verificar; no asumir equivalencia con Rally Axe"},key)
  ids.append(key)
 return store.put("study_session",{"source_id":source_id,"transcript_id":transcript["id"],"split":source["split"],"case_ids":ids,"selection":"commentary_candidates_not_optimal_labels","parameter_updates":0})

def public_case(case):
 out={k:v for k,v in case.items() if k not in ("commentary_segments",)}
 if case["revealed"]:
  out["commentary_segments"]=case["commentary_segments"]
  out["card_name_flags"]=asr_flags(" ".join(x["text"] for x in case["commentary_segments"]))
 return out

class Prior(BaseModel):
 model_config=ConfigDict(extra="forbid")
 timestamp:float=Field(ge=0,allow_inf_nan=False)
 frame_time:float=Field(ge=0,allow_inf_nan=False)
 before:str=Field(min_length=1,max_length=6000)
 unknown:str=Field(min_length=1,max_length=3000)
 reviewer:str=Field(min_length=1,max_length=100)
 visual_proposal_id:str|None=None
 frame_confirmed:bool=False
 @model_validator(mode="after")
 def valid(self):
  if self.frame_time>=self.timestamp:raise ValueError("El fotograma debe ser anterior al corte de decisión")
  if not self.before.strip() or not self.reviewer.strip():raise ValueError("Completar observación y revisor")
  return self

def save_prior(store,id,prior):
 case=store.get("study_case",id)
 if prior.timestamp>case["candidate_start"]:raise ValueError("El corte previo no puede avanzar dentro del comentario candidato")
 if prior.visual_proposal_id:
  visual=store.get("temporal_analysis",prior.visual_proposal_id)
  if visual["case_id"]!=id or visual["side"]!="prior" or visual["cutoff"]!=prior.timestamp:raise ValueError("La propuesta visual no corresponde a esta ventana previa")
  store.put("temporal_human_review",{"case_id":id,"visual_id":visual["id"],"reviewer":prior.reviewer,"confirmed":prior.frame_confirmed,"changed_text_fields":[k for k in ("before","unknown") if getattr(prior,k)!=visual["draft"][k]],"reviewed_before":prior.before,"reviewed_unknown":prior.unknown,"metric_scope":"text edits, not card accuracy"})
 return store.patch("study_case",id,{"prior":prior.model_dump(),"prior_revision":case["prior_revision"]+1,"analysis_id":None})

def analyze(store,id,ask):
 case=store.get("study_case",id);prior=Prior.model_validate(case["prior"])
 if not prior.frame_confirmed:raise ValueError("Confirmar que el fotograma y el texto describen sólo información previa")
 # Explicit allowlist. No source title, topic, commentary, actual action, review or later frame.
 question="Analizá sólo estas observaciones humanas previas. No están verificadas por un motor. La lista del video puede diferir del snapshot de referencia; no supongas su composición. Compará alternativas y señalá qué falta, sin inventar acciones legales.\n"+json.dumps({"before":prior.before,"unknown":prior.unknown,"decision_time":prior.timestamp,"evidence":[{"known_at":prior.frame_time,"text":prior.before}]},ensure_ascii=False)
 lessons=store.retrieve(question,exclude_source=case["source_id"])
 result=ask(question,[],lessons,"qwen3:8b")
 decision=store.put("decision",{**result,"question":question,"actions":[],"retrieved":lessons,"source_id":case["source_id"],"split":case["split"],"study_case_id":id,"prior_revision":case["prior_revision"],"consultation":"video_prior_allowlist","human_exposed_to_future":case["revealed"],"input_authority":"human_observation_not_engine_verified"})
 current=store.get("study_case",id)
 if current["prior_revision"]!=case["prior_revision"]:raise ValueError("La observación cambió durante el análisis; volver a consultar")
 store.patch("study_case",id,{"analysis_id":decision["id"]})
 return decision

def reveal(store,id):
 case=store.get("study_case",id)
 if not case.get("analysis_id"):raise ValueError("Analizar primero el estado previo guardado")
 return store.patch("study_case",id,{"revealed":True})

class Review(BaseModel):
 model_config=ConfigDict(extra="forbid")
 action:str=Field(default="",max_length=4000)
 corrected_commentary:str=Field(default="",max_length=6000)
 after:str=Field(default="",max_length=6000)
 after_time:float=Field(ge=0,allow_inf_nan=False)
 interpretation:str=Field(default="",max_length=6000)
 correction:str=Field(default="",max_length=6000)
 confidence:Literal["unknown","low","medium","high"]="unknown"
 status:Literal["pending","approved","rejected"]="pending"
 reviewer:str=Field(min_length=1,max_length=100)
 applicability:Literal["guide_only","adaptation","general","doubtful"]="guide_only"
 applicability_confirmed:bool=False
 source_deck_note:str=Field(min_length=1,max_length=2000)

def review(store,id,value):
 case=store.get("study_case",id);source=store.get("source",case["source_id"])
 if not case["revealed"] or not case.get("analysis_id"):raise ValueError("Consultar y revelar antes de revisar")
 if not case["prior"]["timestamp"]<=value.after_time<=source["duration"]:raise ValueError("Fotograma posterior fuera de intervalo")
 if value.status=="approved" and not value.interpretation.strip():raise ValueError("Aprobar requiere una enseñanza revisada")
 if value.applicability in ("general","adaptation") and not value.applicability_confirmed:raise ValueError("Confirmar explícitamente la aplicabilidad a Rally Axe")
 original=" ".join(x["text"] for x in case["commentary_segments"])
 lesson=Lesson(source_id=case["source_id"],title=f"Jugada revisada en {case['prior']['timestamp']:.1f}s",topic=case["topic"],before=case["prior"]["before"],unknown=case["prior"]["unknown"],decision_time=case["prior"]["timestamp"],evidence=[{"known_at":case["prior"]["frame_time"],"text":case["prior"]["before"]}],action=value.action,original_explanation=original,interpretation=value.interpretation,after=value.after,correction=value.correction,confidence=value.confidence,status=value.status,reviewer=value.reviewer,applicability=value.applicability,split=case["split"],decision_id=case["analysis_id"],verification="human_video_review_not_engine_verified",evaluator_evidence=value.source_deck_note)
 saved=store.save_lesson(lesson.model_dump(),case.get("lesson_id") or "video-"+id)
 return store.patch("study_case",id,{"review":value.model_dump(),"status":value.status,"lesson_id":saved["id"]})
