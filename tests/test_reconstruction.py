import pytest
from pydantic import ValidationError
from magic2.reconstruction import Reconstruction,save
from magic2.store import Store,DECK

def test_prior_allowlist_and_temporal():
 r=Reconstruction(timestamp=10,prior_frame_time=9,known_before=[{"text":"mesa","observed_at":9}],commentary={"text":"FUTURE","observed_at":12},after={"text":"FUTURE","observed_at":13},observed_action={"text":"ACTION","observed_at":11})
 assert "FUTURE" not in str(r.prior_payload()) and "ACTION" not in str(r.prior_payload())
 for data in ({"prior_frame_time":10},{"known_before":[{"text":"future","observed_at":11}]},{"after":{"text":"past","observed_at":9}},{"confidence":"high"},{"timestamp":float("nan")}):
  with pytest.raises(ValidationError):Reconstruction(**({"timestamp":10}|data))

def test_association_preserves_partition(tmp_path):
 s=Store(tmp_path/"test.sqlite")
 src=s.put("source",{"file":"demo.mp4","width":640,"duration":20,"sha256":"technical-fixture","split":"test","deck_version":DECK["version"]})
 r=save(s,src["id"],Reconstruction(timestamp=10))
 assert r["split"]=="test" and not r["recognition_validated"]
 assert not s.all("lesson")
 with pytest.raises(ValueError):save(s,src["id"],Reconstruction(timestamp=21))
 assert Store(s.path).get("reconstruction",r["id"])==r
