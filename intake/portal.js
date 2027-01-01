'use strict';
const el=id=>document.getElementById(id);
let session=null,payload=null,timer=null,epoch=0,busy=false;
const set=(id,v)=>el(id).textContent=v;
function end(){epoch++;clearInterval(timer);timer=null;session=null;payload=null;el('token').value='';el('file').value='';el('confirm').checked=false;el('send').disabled=true;for(const id of ['submit','review','stakeholder'])el(id).hidden=true;for(const id of ['preview','receipt','metrics','records','alerts','categoryCounts','duplicates','alertAdmin'])el(id).replaceChildren();set('status','Session ended.');}
async function api(path,body){const s=session,gen=epoch;if(!s)throw Error();const headers={Authorization:'Bearer '+s.token};if(body!==undefined)headers['Content-Type']='application/json';const r=await fetch(path,{method:body===undefined?'GET':'POST',headers,body:body===undefined?undefined:JSON.stringify(body),cache:'no-store',credentials:'omit',redirect:'error'});if(!r.ok||gen!==epoch)throw Error();return r.json();}
function element(tag,text,host){const n=document.createElement(tag);n.textContent=text;host.append(n);return n;}
function button(host,label,fn){const b=element('button',label,host);b.onclick=fn;return b;}
function options(host,values){const sel=element('select','',host);for(const v of values){const o=element('option',v.replaceAll('_',' '),sel);o.value=v;}return sel;}
async function refresh(){const gen=epoch;if(busy)return;busy=true;try{
 if(session?.role==='review'){
  const [{items},summary,{items:dupes},{items:groups},{items:alerts}]=await Promise.all([api('/api/incidents'),api('/api/summary'),api('/api/duplicates'),api('/api/alert-groups'),api('/api/alert-admin')]);if(gen!==epoch)return;
  const box=el('records');box.replaceChildren();set('metrics',summary.records+' submitted records · '+summary.urgent_pending+' urgent pending · '+Object.entries(summary.states).map(([k,v])=>k.replaceAll('_',' ')+': '+v).join(' · '));
  el('categoryCounts').replaceChildren();for(const [name,count] of Object.entries(summary.categories))element('span',name.replaceAll('_',' ')+' : '+count,el('categoryCounts'));
  const filter=el('stateFilter').value;
  for(const x of items.filter(x=>filter==='all'||x.state===filter)){
   const d=x.record,card=element('article','',box);card.className='record '+(d.urgency==='urgent'?'urgent':'');element('h3',d.title,card);element('p',x.state.replaceAll('_',' ')+' · '+d.urgency+' · '+x.id,card);
   if(!d.evidence){element('p','Legacy v1 record. Not eligible for editorial approval or alerts. Re-submit using v2.',card);continue;}
   const narrative=element('details','',card);element('summary','Review evidence and source attribution',narrative);for(const c of d.evidence)element('p',c.id+' · '+c.attribution+' — '+c.text,narrative);
   for(const k of ['date','location','affected','actors','needs'])if(d[k])element('p',k+': '+d[k]+' ['+d.field_evidence[k].join(', ')+']',card);
   for(const c of d.categories)element('p',c.replaceAll('_',' ')+' ['+d.category_evidence[c].join(', ')+']',card);
   if(d.safeguarding_review_required)element('p','Sensitive allegation. Confirm consent, safeguarding, source protection and proportional disclosure. Never identify children or survivors.',card);
   if(x.state==='pending_review')button(card,'Accept for editorial review',()=>review(x.id,'accept_for_review'));
   if(['pending_review','editorial_review','editorial_checked'].includes(x.state)){button(card,'Reject',()=>review(x.id,'reject'));button(card,'Request correction',()=>review(x.id,'request_correction'));}
   if(x.state==='editorial_review')button(card,'Confirm evidence review and safeguarding',()=>review(x.id,'editorial_check'));
   if(['editorial_checked','alert_approved'].includes(x.state)){
    const pending=dupes.some(c=>c.id===x.id&&c.resolution==='pending');
    if(pending){element('p','Resolve possible duplicate before approving alerts.',card);}
    else{element('p','Choose recipient and one category. The feed omits incident details.',card);const cat=options(card,d.categories),group=options(card,groups);button(card,'Approve scoped alert',()=>review(x.id,'approve_alert',cat.value,group.value));}
   }
  }
  const duplicates=el('duplicates');duplicates.replaceChildren();for(const c of dupes){const row=element('article','',duplicates);row.className='record';element('p',c.id+' ↔ '+c.other_id+' · token overlap '+Math.round(c.score*100)+'% · '+c.resolution,row);if(c.resolution==='pending'){button(row,'Different incidents',()=>review(c.id,'distinct',null,null,c.other_id));button(row,'Mark newer as duplicate',()=>review(c.id,'duplicate',null,null,c.other_id));}}
  if(!dupes.length)element('p','No similarity candidates found. Not proof of uniqueness.',duplicates);
  const admin=el('alertAdmin');admin.replaceChildren();for(const a of alerts){const row=element('article','',admin);row.className='record';element('p',a.recipient+' · '+a.category+' · '+a.created+' · '+(a.revoked?'revoked':'active'),row);if(!a.revoked)button(row,'Revoke from feed',()=>review(a.incident_id,'revoke_alert',null,null,a.id));}
  if(!alerts.length)element('p','No alerts approved.',admin);
 }else if(session?.role==='stakeholder'){
  const {items}=await api('/api/alerts');if(gen!==epoch)return;el('alerts').replaceChildren();for(const a of items){const card=element('article','',el('alerts'));card.className='record';element('h3',a.category.replaceAll('_',' '),card);element('p',a.urgency+' · '+a.created+' · fictional, unverified',card);}
 }
}catch{if(gen===epoch)set('status','Connection or access failed. Check token and service.');}finally{busy=false;}}
async function review(id,action,category=null,recipient=null,other=null){const message=action==='editorial_check'?'Confirm that you checked every evidence link and attribution, reviewed consent, privacy, safeguarding and unsupported allegations. This does not independently verify the incident.':action==='approve_alert'?'Authorize this category-only fictional alert for the selected recipient group?':action==='revoke_alert'?'Remove the alert from the feed? Previously accessed copies may persist.':'Confirm the selected fictional record transition?';if(!confirm(message))return;try{await api('/api/review',{id,action,category,recipient,other,confirmed:true});await refresh();}catch{set('status','Review failed. Refresh and retry.');}}
el('connect').onclick=()=>{const token=el('token').value,role=el('role').value;end();if(token.length<32){set('status','Enter the assigned access token.');return;}session={token,role};el(role).hidden=false;set('status','Session ready. Requests remain restricted to this service.');if(role!=='submit'){refresh();timer=setInterval(refresh,5000);}};
el('disconnect').onclick=end;el('role').onchange=end;el('stateFilter').onchange=refresh;
el('file').onchange=async()=>{const gen=epoch;payload=null;el('confirm').checked=false;el('send').disabled=true;set('preview','');const f=el('file').files[0];if(!f||f.size>65536)return;try{const text=await f.text();if(gen!==epoch)return;const d=JSON.parse(text);if(d.synthetic!==true||d.schema!=='org.vijanaafrica.safereport.incident.v2')throw Error();payload=d;set('preview',JSON.stringify(d,null,2));}catch{set('preview','Invalid fictional v2 incident JSON.');}};
el('confirm').onchange=()=>el('send').disabled=!payload||!el('confirm').checked;
el('send').onclick=async()=>{if(!payload||!el('confirm').checked)return;el('send').disabled=true;const gen=epoch;try{const r=await api('/api/incidents',payload);if(gen!==epoch)return;set('receipt','Receipt: '+r.receipt+' · '+r.state+(r.duplicate?' · already received':''));payload=null;el('file').value='';el('confirm').checked=false;set('preview','');}catch{if(gen===epoch){set('receipt','Submission failed; no receipt. Retry only when connected.');el('send').disabled=false;}}};
async function download(path,name){try{const r=await api(path);const url=URL.createObjectURL(new Blob([JSON.stringify(r,null,2)],{type:'application/json'}));const a=document.createElement('a');a.download=name;a.href=url;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}catch{set('status','Export failed.');}}
el('stage').onclick=()=>download('/api/congo-evidence/staging','fictional-congo-evidence-staging.json');el('summary').onclick=()=>download('/api/summary','fictional-monitoring-summary.json');
