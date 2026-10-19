import pytest
from magic2 import study
from magic2.store import Store,DECK,Lesson

@pytest.fixture
def sample(tmp_path):
 s=Store(tmp_path/'study.sqlite')
 src=s.put('source',{'title':'SECRET_TITLE','file':'video.mp4','width':960,'duration':100,'sha256':'hash','split':'test','deck_version':DECK['version']})
 t=s.put('transcript',{'segments':[{'start':10,'end':15,'text':'I think we should attack SECRET_ACTION and SECRET_COMMENT'}]})
 s.patch('source',src['id'],{'transcript_id':t['id']})
 opts=study.Prepare(windows=[study.Window(start=10,end=15)])
 session=study.prepare(s,src['id'],opts)
 return s,src,session

def test_session_idempotent_and_preserves_original(sample):
 s,src,session=sample
 assert study.prepare(s,src['id'],study.Prepare())==session
 assert len(s.all('study_case'))==1
 assert s.get('transcript',s.get('source',src['id'])['transcript_id'])['segments'][0]['text'].endswith('SECRET_COMMENT')
 assert s.all('study_case')[0]['prior']['before']==''
 assert 'SECRET_' not in str(study.public_case(s.all('study_case')[0]))

def test_blind_analysis_and_reveal_review(sample):
 s,src,session=sample;id=session['case_ids'][0]
 with pytest.raises(ValueError):study.reveal(s,id)
 prior=study.Prior(timestamp=10,frame_time=8,before='Mesa revisada',unknown='Mano rival',reviewer='QA',frame_confirmed=True)
 study.save_prior(s,id,prior)
 seen={}
 def fake(question,actions,lessons,model):
  seen.update(question=question,actions=actions,lessons=lessons)
  return {'answer':'Faltan datos','uncertainty':['mano rival'],'model':model,'seconds':.1,'lesson_ids':[]}
 d=study.analyze(s,id,fake)
 assert 'SECRET_' not in str(seen) and seen['actions']==[] and d['split']=='test'
 assert d['human_exposed_to_future'] is False
 study.reveal(s,id)
 assert 'SECRET_COMMENT' in str(study.public_case(s.get('study_case',id)))
 review=study.Review(after_time=16,reviewer='QA',source_deck_note='Variante del video',status='approved',interpretation='Considerar el contexto',corrected_commentary='Texto corregido')
 saved=study.review(s,id,review);lesson=s.get('lesson',saved['lesson_id'])
 assert lesson['split']=='test' and lesson['applicability']=='guide_only' and 'SECRET_COMMENT' in lesson['original_explanation']
 assert not s.retrieve('contexto')
 study.review(s,id,review.model_copy(update={'status':'rejected'}));assert len(s.all('lesson'))==1
 study.save_prior(s,id,prior)
 with pytest.raises(ValueError):study.review(s,id,review)
 d2=study.analyze(s,id,fake);assert d2['human_exposed_to_future'] is True
 assert 'SECRET_' not in str(seen)

def test_prior_cannot_advance_and_applicability_requires_confirmation(sample):
 s,src,session=sample;id=session['case_ids'][0]
 with pytest.raises(ValueError):study.save_prior(s,id,study.Prior(timestamp=12,frame_time=9,before='x',unknown='x',reviewer='QA'))
 with pytest.raises(ValueError):study.Prior(timestamp=10,frame_time=11,before='x',unknown='x',reviewer='QA')
 study.save_prior(s,id,study.Prior(timestamp=10,frame_time=9,before='x',unknown='x',reviewer='QA'))
 with pytest.raises(ValueError):study.analyze(s,id,lambda *a:None)
 s.patch('study_case',id,{'revealed':True,'analysis_id':'not-used'})
 with pytest.raises(ValueError):study.review(s,id,study.Review(after_time=15,reviewer='QA',source_deck_note='x',applicability='general'))

def test_asr_only_suggests():
 text='four Goblin Bushwacker and Burning Triamissary'
 flags=study.asr_flags(text)
 assert len(flags)==2 and all(x['status']=='unverified' for x in flags)
 assert text=='four Goblin Bushwacker and Burning Triamissary'


def test_family_exclusion_and_revision_race(sample):
 s,src,session=sample;id=session['case_ids'][0]
 s.patch('source',src['id'],{'split':'train'});s.patch('study_case',id,{'split':'train'})
 s.save_lesson(Lesson(source_id=src['id'],title='Mesa',topic='mesa',interpretation='SECRET_FAMILY',status='approved',reviewer='QA').model_dump())
 prior=study.Prior(timestamp=10,frame_time=8,before='Mesa observada',unknown='Mano',reviewer='QA',frame_confirmed=True)
 study.save_prior(s,id,prior)
 def racing(question,actions,lessons,model):
  assert not lessons and 'SECRET_' not in question
  study.save_prior(s,id,prior)
  return {'answer':'x','uncertainty':[],'model':model,'seconds':0,'lesson_ids':[]}
 with pytest.raises(ValueError,match='cambió'):study.analyze(s,id,racing)
 assert s.get('study_case',id)['analysis_id'] is None


def test_visual_provenance_rejects_other_window(sample):
 s,src,session=sample;cid=session['case_ids'][0]
 r=s.put('temporal_analysis',{'case_id':cid,'side':'post','cutoff':10})
 prior=study.Prior(timestamp=10,frame_time=8,before='Reviewed',unknown='Unknown',reviewer='QA',visual_proposal_id=r['id'])
 with pytest.raises(ValueError,match='ventana previa'):study.save_prior(s,cid,prior)
 assert not s.all('temporal_human_review')
