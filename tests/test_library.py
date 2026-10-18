import pytest,json
from magic2.store import Store,Lesson,DECK
from magic2.media import check_segments,import_segments,candidates
from magic2.llm import validate_answer
@pytest.fixture
def s(tmp_path):return Store(tmp_path/"db.sqlite")
def source(s,split="train"):
 return s.put("source",{"title":"test","split":split,"duration":100})
def lesson(s,**kw):
 src=source(s)
 return s.save_lesson(Lesson(source_id=src["id"],title="Conservar burn",topic="burn",interpretation="Evaluar Lightning Bolt según bloqueadores",**kw).model_dump())
def test_deck():
 assert sum(DECK["main"].values())==60
 assert sum(DECK["sideboard"].values())==15
 assert DECK["main"]["Inventor's Axe"]==4
def test_persistence(s):
 l=lesson(s)
 assert Store(s.path).get("lesson",l["id"])["title"]==l["title"]
def test_review_retrieval_and_withdraw(s):
 l=lesson(s);assert not s.retrieve("burn")
 l.pop("id");l.pop("updated");l.update(status="approved",reviewer="Test")
 x=s.save_lesson(l);assert s.retrieve("burn")[0]["id"]==x["id"]
 l["status"]="withdrawn";s.save_lesson(l,x["id"]);assert not s.retrieve("burn")
 with s.db() as db:assert db.execute("select count(*) from revisions").fetchone()[0]==1
def test_future_evidence_rejected():
 with pytest.raises(ValueError):Lesson(source_id="x",title="x",topic="x",decision_time=3,evidence=[{"known_at":4,"text":"later"}])
def test_post_state_not_retrieved(s):
 l=lesson(s,status="approved",reviewer="Test",after="secret_card",outcome="won")
 assert "secret_card" not in json.dumps(s.retrieve("burn"))
def test_deck_version_rejected():
 with pytest.raises(ValueError):Lesson(source_id="x",title="x",topic="x",deck_version="other")
def test_split_bound_to_whole_source(s):
 src=source(s,"test")
 with pytest.raises(ValueError):s.save_lesson(Lesson(source_id=src["id"],title="x",topic="x").model_dump())
 s.save_lesson(Lesson(source_id=src["id"],title="burn",topic="burn",split="test",status="approved",reviewer="Test",interpretation="burn").model_dump())
 assert not s.retrieve("burn")
@pytest.mark.parametrize("rows",[[{"start":2,"end":1,"text":"bad"}],[{"start":float("nan"),"end":3,"text":"bad"}],[{"start":0,"end":101,"text":"bad"}]])
def test_timestamp_errors(rows):
 with pytest.raises(ValueError):check_segments(rows,100)
def test_transcript_association(s):
 src=source(s);t=import_segments(s,src["id"],[{"start":0,"end":3,"text":"Keep Bolt because removal matters"}])
 assert t["source_id"]==src["id"]
 ls=candidates(s,src["id"]);assert len(ls)==1 and ls[0]["before"]=="Desconocido"
 assert len(candidates(s,src["id"]))==1
 with pytest.raises(ValueError):import_segments(s,src["id"],[])
def test_uncertain_guide_not_retrieved(s):
 lesson(s,status="approved",reviewer="Test",applicability="doubtful")
 assert not s.retrieve("burn")
def test_exclude_source(s):
 l=lesson(s,status="approved",reviewer="Test")
 assert not s.retrieve("burn",exclude_source=l["source_id"])
def test_output_ids():
 base={"answer":"x","action_id":"legal","uncertainty":[],"lesson_ids":["l"]}
 assert validate_answer(base,[{"id":"legal"}],[{"id":"l"}])["action_id"]=="legal"
 with pytest.raises(ValueError):validate_answer(base,[],[{"id":"l"}])
 base["action_id"]=None
 with pytest.raises(ValueError):validate_answer(base,[],[])
def test_review_requires_person():
 with pytest.raises(ValueError):Lesson(source_id="s",topic="burn",title="x",interpretation="x",status="approved")
def test_score_three_requires_evidence():
 with pytest.raises(ValueError):Lesson(source_id="s",topic="x",title="x",score=3)
def test_retrieval_ignores_common_words(s):
 lesson(s,status="approved",reviewer="Test")
 assert not s.retrieve("El motor sólo ofrece una acción legal: pasar prioridad")
