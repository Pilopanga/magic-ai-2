"""Manual, auditable video associations. Not a recognizer or an engine state."""
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator

class Observation(BaseModel):
 model_config=ConfigDict(extra="forbid")
 text:str=Field(min_length=1,max_length=6000)
 observed_at:float=Field(ge=0,allow_inf_nan=False)

class Reconstruction(BaseModel):
 model_config=ConfigDict(extra="forbid")
 timestamp:float=Field(ge=0,allow_inf_nan=False)
 prior_frame_time:float|None=Field(default=None,ge=0,allow_inf_nan=False)
 commentary:Observation|None=None
 observed_action:Observation|None=None
 known_before:list[Observation]=Field(default_factory=list,max_length=100)
 unknown:list[str]=Field(default_factory=lambda:["Estado y acciones legales sin verificar"],max_length=100)
 after:Observation|None=None
 confidence:Literal["unknown","low","medium","high"]="unknown"
 reviewer:str=Field(default="",max_length=100)
 evidence_notes:str=Field(default="",max_length=6000)
 @model_validator(mode="after")
 def temporal(self):
  if self.prior_frame_time is not None and self.prior_frame_time>=self.timestamp:
   raise ValueError("El fotograma previo debe anteceder a la decisión")
  if any(x.observed_at>self.timestamp for x in self.known_before):
   raise ValueError("La observación previa no puede provenir del futuro")
  if any(x is not None and x.observed_at<self.timestamp for x in (self.observed_action,self.after)):
   raise ValueError("Acción y estado posterior deben observarse desde la decisión")
  if self.confidence!="unknown" and (not self.reviewer.strip() or not self.evidence_notes.strip()):
   raise ValueError("Asignar confianza requiere revisor y evidencia")
  return self
 def prior_payload(self):
  # Never include commentary, observed action, confidence rationale or outcome.
  return self.model_dump(include={"timestamp","prior_frame_time","known_before","unknown"})

def save(store,source_id,value):
 source=store.get("source",source_id)
 if not source.get("file") or not source.get("width"):
  raise ValueError("La reconstrucción requiere un video local autorizado")
 times=[value.timestamp,value.prior_frame_time]+[x.observed_at for x in value.known_before]+[x.observed_at for x in (value.commentary,value.observed_action,value.after) if x]
 if any(t is not None and t>source["duration"] for t in times):raise ValueError("Tiempo fuera del video")
 return store.put("reconstruction",{**value.model_dump(),"source_id":source_id,"source_sha256":source["sha256"],"split":source["split"],"deck_version":source["deck_version"],"status":"manual_unverified","recognition_validated":False})
