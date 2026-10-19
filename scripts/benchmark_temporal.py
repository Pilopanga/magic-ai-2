"""Private bounded diagnostics. Never promotes or edits study cases/lessons."""
import sys,json,time,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from magic2.store import Store,ROOT
from magic2 import temporal,llm
s=Store();sid=sys.argv[1];session=next(x for x in s.all('study_session') if x['source_id']==sid)
indices=[0,3,8,13,15,17];out=ROOT/'reports'/('temporal-benchmark-'+str(int(time.time())));out.mkdir()
rows=[]
for index in indices:
 case=s.get('study_case',session['case_ids'][index]);row={'index':index+1,'cutoff':case['prior']['timestamp']}
 try:
  before=temporal.run(s,case,temporal.Options(max_frames=3));row['prior_id']=before['id']
  # This is an unconfirmed-proposal probe, not a human-reviewed teaching.
  q=llm.ask('Borrador visual NO confirmado, posiblemente incorrecto. No asumir decklist. Señalá limitaciones antes de decidir.\n'+before['draft']['before']+'\n'+before['draft']['unknown'],[],[])
  probe=s.put('temporal_strategy_probe',{'case_id':case['id'],'prior_visual_id':before['id'],'review_status':'unconfirmed_experiment',**q});row['strategy_id']=probe['id']
  after=temporal.run(s,{**case,'analysis_id':probe['id']},temporal.Options(side='post',max_frames=3));row['post_id']=after['id']
  for side,r in [('prior',before),('post',after)]:
   source=s.get('source',sid);t=r['frames'][-1]['timestamp'];actual,image=temporal.preceding_frame(ROOT/'uploads'/source['file'],t);image.resize((1280,720)).save(out/(str(index+1)+'-'+side+'.png'))
   row[side]={'seconds':r['seconds'],'peak_mib':r['device_peak_mib'],'frames':len(r['frames']),'timestamp':t,'snapshot':r['reading']['snapshots'][-1],'changes':r['reading']['changes']}
 except Exception as e:row['error']=str(e)
 rows.append(row);(out/'results.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8');print(index+1,row.get('error') or ('ok '+str(round(row['prior']['seconds'],2))+' / '+str(round(row['post']['seconds'],2))),flush=True)
print(out,flush=True)
