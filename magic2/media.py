"""Bounded local media processing. Commentary is not a pre-decision observation."""
import json,math,re,time,subprocess,sys,os
import av
from .store import Store,ROOT,Lesson
def probe(path):
 with av.open(str(path)) as c:
  if not c.streams.audio:raise ValueError("El archivo no tiene audio")
  duration=float(c.duration or 0)/av.time_base
  if not 0<duration<=14400:raise ValueError("Duración no válida; límite cuatro horas")
  videos=list(c.streams.video)
  return {"duration":duration,"width":videos[0].width if videos else None,"height":videos[0].height if videos else None,"audio_streams":len(c.streams.audio)}
def check_segments(segments,duration=None):
 if not isinstance(segments,list) or len(segments)>20000:raise ValueError("Segmentos no válidos")
 result=[];last=-1
 for x in segments:
  if not isinstance(x,dict) or not {"start","end","text"}<=set(x):raise ValueError("Cada segmento necesita start, end y text")
  a,b=float(x["start"]),float(x["end"]);text=str(x["text"]).strip()
  if not math.isfinite(a+b) or not 0<=a<b or a<last or (duration and b>duration+.5) or len(text)>10000:raise ValueError("Timestamps inválidos o fuera del material")
  result.append({"start":a,"end":b,"text":text});last=a
 return result
def import_segments(store,source_id,segments,model="human_transcript"):
 source=store.get("source",source_id);segments=check_segments(segments,source.get("duration"))
 if source.get("transcript_id"):raise ValueError("La fuente ya tiene transcripción; conservar original y crear otra fuente para otra versión")
 record=store.put("transcript",{"source_id":source_id,"segments":segments,"model":model})
 source["transcript_id"]=record["id"];source["status"]="transcribed";store.put("source",source,source_id)
 return record
def candidates(store,source_id):
 source=store.get("source",source_id)
 existing=[x for x in store.all("lesson") if x["source_id"]==source_id and x.get("model")=="keyword-segmentation-v1"]
 if existing:return existing
 transcript=store.get("transcript",source["transcript_id"]);result=[]
 words=("because","should","attack","keep","mulligan","bolt","porque","atac","conserv","bloque","mana","maná","rally","bushwhacker","kicker")
 for segment in transcript["segments"]:
  if len(result)>=100:break
  if not any(w in segment["text"].lower() for w in words):continue
  result.append(store.save_lesson(Lesson(source_id=source_id,topic="revisar",title=f"Comentario en {segment['start']:.1f}s",decision_time=segment["start"],original_explanation=segment["text"],interpretation="",split=source["split"],model="keyword-segmentation-v1").model_dump()))
 return result
def worker(job_id):
 store=Store();job=store.get("job",job_id)
 try:
  from faster_whisper import WhisperModel
  source=store.get("source",job["source_id"])
  start=time.perf_counter()
  # No implicit model download in normal use.
  model=WhisperModel(str(ROOT/"models/whisper-base"),device="cpu",compute_type="int8",cpu_threads=4,local_files_only=True)
  segments,info=model.transcribe(str(ROOT/"uploads"/source["file"]),vad_filter=True,beam_size=3)
  result=[]
  for seg in segments:
   while True:
    control=store.get("job",job_id)
    if control["status"] in ("cancel_requested","interrupted"):
     control["status"]="cancelled";store.put("job",control,job_id);return
    if control["status"]!="paused":break
    time.sleep(.25)
   result.append({"start":seg.start,"end":seg.end,"text":seg.text})
   store.patch("job",job_id,{"progress_seconds":seg.end})
  control=store.get("job",job_id)
  if control["status"] in ("cancel_requested","interrupted"):control["status"]="cancelled";store.put("job",control,job_id);return
  while store.get("job",job_id)["status"]=="paused":time.sleep(.25)
  try:store.patch("job",job_id,{"status":"committing"},allowed=("running",))
  except ValueError:
   store.patch("job",job_id,{"status":"cancelled"});return
  import_segments(store,source["id"],result,"faster-whisper/base/cpu-int8")
  candidates(store,source["id"])
  store.patch("job",job_id,{"status":"completed","seconds":time.perf_counter()-start,"language":info.language})
 except Exception as e:
  job=store.get("job",job_id);job.update(status="error",error=str(e)[:1000]);store.put("job",job,job_id)
def frame(source,t):
 import imageio_ffmpeg
 if not source.get("file") or not source.get("width"):raise ValueError("La fuente no tiene video local")
 if not math.isfinite(t) or not 0<=t<=source["duration"]:raise ValueError("Tiempo inválido")
 # Output is a selected observation candidate, not authoritative game state.
 r=subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),"-nostdin","-v","error","-ss",str(t),"-i",str(ROOT/"uploads"/source["file"]),"-frames:v","1","-vf","scale=960:-2","-f","image2pipe","-vcodec","mjpeg","pipe:1"],capture_output=True,timeout=25)
 if r.returncode or not r.stdout:raise ValueError("No se pudo extraer el fotograma")
 return r.stdout
if __name__=="__main__":worker(sys.argv[1])
