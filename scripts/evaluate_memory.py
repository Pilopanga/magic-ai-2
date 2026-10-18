"""Bounded real Ollama A/B diagnostic. Does not approve lessons or train.
Outputs local private reports. Fixtures are analytical, not XMage trajectories.
"""
import argparse,hashlib,json,statistics,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from magic2.store import Store,ROOT
from magic2 import llm

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--output',default='reports/memory-ab.json');args=parser.parse_args()
 path=ROOT/args.output
 if path.exists():raise SystemExit('Refusing to overwrite an experiment')
 corpus=ROOT/'tests/fixtures/memory_holdout.json';cases=json.loads(corpus.read_text(encoding='utf-8'))
 store=Store();snapshot={c['id']:store.retrieve(c['question']) for c in cases}
 result={'kind':'analytical_diagnostic_not_competitive','fixture_sha256':hashlib.sha256(corpus.read_bytes()).hexdigest(),'model':'qwen3:8b','temperature':0,'seed':17,'selection':'fixed before inference; no tuning','retrieval_snapshot':snapshot,'rows':[],'started':time.time()}
 path.parent.mkdir(exist_ok=True,parents=True)
 # Warm both conditions equally before timing; discarded and not scored.
 llm.ask('Diagnóstico técnico: no hay estado ni acciones. Reconocé que faltan datos.',[],[])
 for i,c in enumerate(cases):
  for mode in (('A','B') if i%2==0 else ('B','A')):
   lessons=snapshot[c['id']] if mode=='B' else []
   row={'case':c['id'],'mode':mode,'expected':c['expected'],'retrieved_ids':[x['id'] for x in lessons]}
   attempt_start=time.perf_counter()
   try:
    r=llm.ask(c['question'],c['actions'],lessons)
    row.update({k:v for k,v in r.items() if k!='prompt'})
    row['action_correct']=r['action_id']==c['expected']
    row['citation_ids_valid']=set(r['lesson_ids'])<=set(row['retrieved_ids'])
    row['required_uncertainty_present']=bool(r['uncertainty']) if c['needs_uncertainty'] else None
   except Exception as exc:row['error']=str(exc)
   row['attempt_seconds']=time.perf_counter()-attempt_start
   result['rows'].append(row);path.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
   print(c['id'],mode,'error' if 'error' in row else row['action_correct'],flush=True)
 result['summary']={}
 for mode in ('A','B'):
  rows=[r for r in result['rows'] if r['mode']==mode];ok=[r for r in rows if 'error' not in r]
  result['summary'][mode]={'n':len(rows),'errors':len(rows)-len(ok),'correct':sum(r['action_correct'] for r in ok),'citations':sum(len(r['lesson_ids']) for r in ok),'required_uncertainty_present':sum(r['required_uncertainty_present'] is True for r in ok),'median_seconds':statistics.median(r['seconds'] for r in ok) if ok else None}
 result['digests']=sorted({r['digest'] for r in result['rows'] if 'digest' in r});result['elapsed_seconds']=time.time()-result['started']
 path.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(result['summary']))
 if len(result['digests'])!=1:raise SystemExit('Model digest changed; comparison invalid')
if __name__=='__main__':main()
