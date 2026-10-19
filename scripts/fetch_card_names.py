"""Download public names only. Never sends videos, images or user questions."""
import json,time,sys
from pathlib import Path
import httpx
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from magic2.store import ROOT
with httpx.Client(trust_env=False,timeout=30,headers={'User-Agent':'MagicAI2-LocalResearch/0.3','Accept':'application/json'}) as c:
 r=c.get('https://api.scryfall.com/catalog/card-names');r.raise_for_status()
 names=r.json()['data']
(ROOT/'data/card-names.json').write_text(json.dumps({'source':'https://api.scryfall.com/catalog/card-names','fetched':time.time(),'names':names},ensure_ascii=False),encoding='utf-8')
print(len(names),'public card names cached locally')
