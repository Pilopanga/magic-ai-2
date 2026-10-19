import json
from PIL import Image
import pytest
from magic2 import temporal
from magic2.store import Store


def test_prior_request_has_no_commentary():
 images=[{'frame_id':0,'timestamp':2,'region':'full_native','bytes':b'pixel'}]
 p=temporal.request_payload(images,1,'prior',[{'text':'SECRET_FUTURE'}])
 assert 'SECRET_FUTURE' not in json.dumps(p)
 assert 'SECRET_FUTURE' in json.dumps(temporal.request_payload(images,1,'post',[{'text':'SECRET_FUTURE'}]))

def test_crop_manifest_keeps_timestamp_and_native_pixels():
 frames=[{'image':Image.new('RGB',(640,360)),'frame_id':i,'timestamp':float(i+1)} for i in range(3)]
 images=temporal.images_for(frames)
 assert [x['timestamp'] for x in images]==[1,2,3,3,3,3]
 assert Image.open(__import__('io').BytesIO(images[0]['bytes'])).size==(640,360)
 assert images[-1]['frame_id']==2

def test_catalog_is_not_visual_confirmation(tmp_path):
 path=tmp_path/'catalog.json';path.write_text(json.dumps({'names':['Lightning Bolt']}))
 cards=[{'name':'Imagined Flame','confidence':'probable'},{'name':'Lightning Bolt','confidence':'probable'}]
 r=temporal.catalog_cards({'snapshots':[{'cards':cards}]},path)
 assert cards[0]['name'] is None and cards[0]['identification']=='unknown'
 assert cards[0]['candidate_name']=='Imagined Flame'
 assert cards[1]['identification']=='probable' and not cards[1]['human_confirmed']

def test_ordered_calls_never_mix_times(monkeypatch):
 frames=[{'image':Image.new('RGB',(64,36)),'frame_id':i,'timestamp':float(i+1)} for i in range(3)]
 images=temporal.images_for(frames);seen=[]
 def fake(views,id):
  assert len(views)==1
  seen.append((id,views[0]['timestamp']))
  return temporal.Snapshot(frame_id=id).model_dump(),{'digest':'test','seconds':0}
 monkeypatch.setattr(temporal,'infer_snapshot',fake);monkeypatch.setattr(temporal,'c_version',lambda:'test')
 r=temporal.infer_sequential(images,3,'prior',[])
 assert [x['frame_id'] for x in r['reading']['snapshots']]==[0,1,2]
 assert seen==[(0,1),(1,2),(2,3),(2,3),(2,3)]

def test_run_prior_does_not_read_transcript_or_change_case(tmp_path,monkeypatch):
 s=Store(tmp_path/'v.sqlite');src=s.put('source',{'file':'v.mp4','duration':40,'sha256':'hash','split':'test','transcript_id':'FORBIDDEN'})
 case=s.put('study_case',{'source_id':src['id'],'prior':{'timestamp':20},'prior_revision':0,'analysis_id':None,'revealed':False})
 class GPU:
  def start(self):pass
  def finish(self):return 1
 monkeypatch.setattr(temporal,'GPUSampler',GPU)
 def sample(path,start,end,n):
  assert start==0 and end<20
  return [{'image':Image.new('RGB',(64,36)),'timestamp':t,'frame_id':i,'change_score':0} for i,t in enumerate([0,end])],10
 monkeypatch.setattr(temporal,'sample',sample)
 def infer(images,n,side,commentary):
  assert side=='prior' and commentary==[] and max(x['timestamp'] for x in images)<20
  return {'reading':{'snapshots':[temporal.Snapshot(frame_id=i).model_dump() for i in range(n)],'changes':[],'unknown':[]},'model':'test'}
 monkeypatch.setattr(temporal,'infer_sequential',infer)
 r=temporal.run(s,case,temporal.Options())
 assert r['side']=='prior' and r['commentary']==[] and s.get('study_case',case['id'])==case
 with pytest.raises(ValueError):temporal.launch(s,case['id'],temporal.Options(side='post'))
