let currentCase,studySource;
const clockLabel=t=>Math.floor(t/60)+':'+String(Math.floor(t%60)).padStart(2,'0');
async function studyBusy(button,fn){button.disabled=true;$('#studyerror').textContent='';try{await fn()}catch(e){$('#studyerror').textContent=e.message}finally{button.disabled=false}}
async function openStudy(source){
 studySource=source;$('#player').pause();$('#studycase').hidden=true;$('#studyerror').textContent='';$('#studylist').textContent='Cargando sesión…';$('#studyeditor').showModal();
 $('#studysource').textContent=source.title+' · '+source.split+' · El original se conserva. No se entrenan parámetros.';
 try{let data=await api('source/'+source.id+'/study-session');if(!data.session){await api('source/'+source.id+'/study-session','POST',{count:18});data=await api('source/'+source.id+'/study-session')}
 $('#studylist').innerHTML=data.cases.map((c,i)=>'<button data-case="'+esc(c.id)+'">'+(i+1)+'. '+clockLabel(c.candidate_start)+(c.revealed?' · '+esc(c.topic):'')+' · '+esc(statusNames[c.status]||c.status)+'</button>').join('')||'No se encontraron candidatas; revisar transcripción.';
 document.querySelectorAll('[data-case]').forEach(b=>b.onclick=()=>studyBusy(b,()=>loadCase(b.dataset.case)));
 }catch(e){$('#studyerror').textContent=e.message}
}
function fillForm(form,values){form.reset();Object.entries(values).forEach(([k,v])=>{const el=form.elements.namedItem(k);if(el){if(el.type==='checkbox')el.checked=!!v;else el.value=v??''}})}
function frameUrl(t){return '/api/source/'+studySource.id+'/frame?t='+encodeURIComponent(t)}
function showPrior(){const f=$('#priorform');const t=Number(f.elements.frame_time.value),cut=Number(f.elements.timestamp.value);if(!Number.isFinite(t)||t<0||t>=cut)throw Error('Elegí un fotograma anterior al corte.');$('#priorimage').src=frameUrl(t);$('#priorfull').href=frameUrl(t)}
async function loadCase(id){
 $('#studyplayer').pause();currentCase=await api('study/'+id);const c=currentCase;
 $('#studycase').hidden=false;$('#caseheading').textContent='Decisión candidata en '+clockLabel(c.candidate_start)+' · '+c.split;
 fillForm($('#priorform'),c.prior);$('#priorform [name=timestamp]').max=c.candidate_start;
 $('#studywarning').textContent=c.revealed?'Ya revelaste esta ventana. Nuevas consultas excluyen el comentario del prompt, pero tu revisión ya no es ciega.':'Candidata aproximada: revisá el fotograma sin usar el comentario ni el resultado.';
 showPrior();$('#revealcase').disabled=!c.analysis_id;$('#revealedcase').hidden=!c.revealed;
 $('#prioranswer').textContent=c.analysis?c.analysis.answer+'\nIncertidumbre: '+c.analysis.uncertainty.join('; ')+'\n'+c.analysis.model+' · '+c.analysis.seconds.toFixed(1)+' s':'Todavía no se consultó este estado guardado.';
 if(c.revealed){$('#originalcomment').textContent=c.commentary_segments.map(x=>clockLabel(x.start)+'–'+clockLabel(x.end)+': '+x.text).join('\n');$('#cardflags').textContent=c.card_name_flags.length?'Nombres a revisar (sugerencias, no reemplazos): '+c.card_name_flags.map(x=>x.heard+' → '+x.suggestion).join('; '):'Sin alertas de nombres conocidas; esto no garantiza exactitud.';
 $('#studyplayer').src='/api/source/'+studySource.id+'/media';$('#studyplayer').currentTime=c.candidate_start;
 fillForm($('#reviewform'),{after_time:c.candidate_end,source_deck_note:c.source_deck_note,reviewer:c.prior.reviewer,...c.review});showAfter();}
 if(typeof loadVisualHistory==='function')await loadVisualHistory(c);
 $('#studycase').scrollIntoView();
}
function priorValues(){const f=$('#priorform'),d=Object.fromEntries(new FormData(f));d.visual_proposal_id=d.visual_proposal_id||null;d.timestamp=Number(d.timestamp);d.frame_time=Number(d.frame_time);d.frame_confirmed=f.elements.frame_confirmed.checked;return d}
async function savePrior(){await api('study/'+currentCase.id+'/prior','PUT',priorValues())}
function showAfter(){const t=Number($('#reviewform [name=after_time]').value);if(!Number.isFinite(t)||t<currentCase.prior.timestamp||t>studySource.duration)throw Error('Tiempo posterior fuera del video.');$('#afterimage').src=frameUrl(t)}
$('#studylaunch').onclick=e=>studyBusy(e.target,()=>openStudy(selected));
$('#closestudy').onclick=()=>{$('#studyplayer').pause();$('#studyeditor').close()};
$('#studyeditor').addEventListener('close',()=>$('#studyplayer').pause());
$('#previewprior').onclick=e=>studyBusy(e.target,async()=>showPrior());
$('#previewafter').onclick=e=>studyBusy(e.target,async()=>showAfter());
$('#saveprior').onclick=e=>studyBusy(e.target,async()=>{await savePrior();await loadCase(currentCase.id);$('#studyerror').textContent='Borrador guardado. Volvé a consultar si cambiaste el estado.'});
$('#priorform').onsubmit=e=>{e.preventDefault();studyBusy(e.submitter,async()=>{await savePrior();$('#studyerror').textContent='Consultando Qwen3 8B sólo con el estado previo…';await api('study/'+currentCase.id+'/analyze','POST',{});await loadCase(currentCase.id);$('#studyerror').textContent='Análisis guardado. Ahora podés revelar el comentario.'})};
$('#revealcase').onclick=e=>studyBusy(e.target,async()=>{await api('study/'+currentCase.id+'/reveal','POST',{});await loadCase(currentCase.id);if(typeof startVisual==='function')await startVisual('post')});
$('#replaycomment').onclick=e=>studyBusy(e.target,async()=>{const v=$('#studyplayer');v.currentTime=currentCase.candidate_start;await v.play()});
$('#studyplayer').ontimeupdate=()=>{if(currentCase&&$('#studyplayer').currentTime>=currentCase.candidate_end)$('#studyplayer').pause()};
$('#reviewform').onsubmit=e=>{e.preventDefault();studyBusy(e.submitter,async()=>{const d=Object.fromEntries(new FormData(e.target));d.after_time=Number(d.after_time);d.applicability_confirmed=e.target.elements.applicability_confirmed.checked;await api('study/'+currentCase.id+'/review','POST',d);await refresh();await loadCase(currentCase.id);$('#studyerror').textContent='Revisión guardada con procedencia y partición. Sólo aprobadas y aplicables se recuperan; no se entrenaron parámetros.';const b=document.querySelector('[data-case="'+currentCase.id+'"]');if(b)b.textContent=clockLabel(currentCase.candidate_start)+' · '+(statusNames[currentCase.status]||currentCase.status)})};
for(const id of ['priorimage','afterimage'])$('#'+id).onerror=()=>$('#studyerror').textContent='No se pudo obtener el fotograma. Revisá el tiempo y que el video siga disponible.';
window.addEventListener('magic-ready',()=>{const id=new URLSearchParams(location.search).get('study');if(id){const src=state.sources.find(x=>x.id===id);if(src)openStudy(src)}},{once:true});
