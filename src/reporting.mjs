// Local, conservative report drafting. Only consume an explicitly reviewed testimony.
export const schema='org.vijanaafrica.safereport.incident.v2';
export const categories=[
 ['forced_displacement','Forced displacement','Déplacement forcé','Uhamisho wa kulazimishwa'],
 ['child_labor','Child labor','Travail des enfants','Ajira ya watoto'],
 ['forced_labor','Forced labor','Travail forcé','Kazi ya kulazimishwa'],
 ['sexual_violence','Sexual violence','Violence sexuelle','Ukatili wa kingono'],
 ['physical_violence','Physical violence','Violence physique','Ukatili wa kimwili'],
 ['armed_conflict','Armed conflict','Conflit armé','Migogoro ya silaha'],
 ['smuggling','Suspected smuggling','Contrebande présumée','Magendo yanayoshukiwa'],
 ['mining_abuse','Mining-related abuse','Abus liés aux mines','Ukiukaji unaohusiana na migodi'],
 ['property_seizure','Property seizure','Confiscation de biens','Unyang’anyi wa mali'],
 ['humanitarian_need','Humanitarian need','Besoin humanitaire','Mahitaji ya kibinadamu'],
 ['human_trafficking','Human trafficking','Traite des personnes','Usafirishaji haramu wa watu'],
 ['abduction','Abduction','Enlèvement','Utekaji nyara'],
 ['intimidation','Threats or intimidation','Menaces ou intimidation','Vitisho'],
 ['hazardous_mining','Hazardous mining conditions','Conditions minières dangereuses','Hali hatari za uchimbaji'],
 ['environmental_harm','Environmental harm','Atteintes environnementales','Uharibifu wa mazingira'],
 ['other','Other / unclear','Autre / incertain','Nyingine / haijulikani']
];
const cues={
 forced_displacement:/forcibly displaced|forced displacement|forced to (?:leave|flee)|déplacement forcé|chassés de|kuhamishwa kwa lazima|walilazimishwa kuondoka/iu,
 child_labor:/child labou?r|children.{0,40}(?:work|working).{0,30}(?:mine|mining)|travail des enfants|enfants.{0,35}travaill.{0,30}mine|ajira ya watoto|watoto.{0,40}migodi/iu,
 forced_labor:/forced labou?r|forced to work|travail forcé|kazi ya kulazimishwa|walilazimishwa kufanya kazi/iu,
 sexual_violence:/sexual violence|sexual assault|\brape[d]?\b|violences? sexuelles?|\bviol(?:ée?s?|s)?\b|ubakaji|ukatili wa kingono/iu,
 physical_violence:/physical violence|beaten|assaulted|torture|violences? physiques?|frappé|torturé|kupigwa|mateso/iu,
 armed_conflict:/armed conflict|armed group|conflit armé|groupe armé|migogoro ya silaha|kundi lenye silaha/iu,
 smuggling:/smuggl(?:ing|ed)|contrebande|transport(?:és?|ées?)? clandestinement|clandestinement|magendo/iu,
 mining_abuse:/mining abuse|abus miniers|ukiukaji.{0,30}migodi|(?:child labou?r|children.{0,20}work(?:ing)?|forced labou?r|forced to work|violence|abuse|enfants.{0,20}travaill|travail forcé|watoto.{0,20}kazi).{0,65}(?:mine|mining|site minier|mgodi|migodi)|(?:mine|mining|site minier|mgodi|migodi).{0,65}(?:child labou?r|forced labou?r|violence|abuse|travail forcé|ajira ya watoto)/iu,
 property_seizure:/confiscat|seizure of belongings|biens saisis|mali.{0,20}kunyang/iu,
 human_trafficking:/human trafficking|traite des personnes|usafirishaji haramu wa watu/iu,
 abduction:/abduct|kidnap|enlèvement|enlevé|utekaji nyara/iu,
 intimidation:/intimidat|threaten|menace|vitisho/iu,
 hazardous_mining:/hazardous mining|unsafe mine|conditions minières dangereuses|hali hatari za uchimbaji/iu,
 environmental_harm:/environmental harm|water pollution|pollution de l['’]eau|uchafuzi wa maji/iu,
 humanitarian_need:/humanitarian assistance|humanitarian aid|aide humanitaire|msaada wa kibinadamu|msaada wa (?:chakula|matibabu|ulinzi|makazi)|(?:food|medical care|shelter|protection) (?:assistance|aid)|besoin(?:s)? (?:de nourriture|d[’']aide)/iu
};
const masks=/\[(?:CONTEXT MASKED|CONTEXTE MASQUÉ|MUKTADHA UMEFICHWA|NAME|NOM|JINA|EMAIL|COURRIEL|BARUA PEPE|PHONE|TÉLÉPHONE|SIMU|ID|IDENTIFIANT|KITAMBULISHO|ADDRESS|ADRESSE|ANWANI|SOCIAL HANDLE|PROFIL SOCIAL|AKAUNTI|ALIAS|PSEUDONYME|JINA MBADALA|COORDINATES|COORDONNÉES|VIWIANISHI|IDENTIFIER)\]/gu;
export function sentences(text){return [...text.matchAll(/[^\n]+?(?:[.!?](?=\s|$)|(?=\n|$))/gu)].map(m=>m[0].trim()).filter(Boolean);}
export const attributionTypes=['firsthand','secondhand','document','mixed','unclear'];
export const dataFields=['date','location','affected','actors','needs'];
export const fields=['title','narrative',...dataFields];
export const safeTitle={en:'Reported incident',fr:'Incident signalé',sw:'Tukio lililoripotiwa'};
const datePattern=/\b\d{1,2}\s+(?:January|February|March|April|May|June|July|August|September|October|November|December|janvier|février|mars|avril|mai|juin|juillet|août|septembre|octobre|novembre|décembre|Januari|Februari|Machi|Aprili|Mei|Juni|Julai|Agosti|Septemba|Oktoba|Novemba|Desemba)\s+\d{4}\b|\b\d{4}-\d{2}-\d{2}\b/giu;
function attribution(s){
 const direct=/\b(?:I witnessed|I saw|I observed|j['’]ai vu|j['’]ai été témoin|nilishuhudia|niliona)\b/iu.test(s);
 const indirect=/\b(?:reported|alleged|suspect(?:ed|s)?|told me|signalé|déclaré|soupçonne|présumé(?:s)?|waliripoti|walisema|wana(?:shuku|dai))\b/iu.test(s);
 return direct&&indirect?'mixed':direct?'firsthand':indirect?'secondhand':'unclear';
}
export function draftFromReviewed(text){
 if(typeof text!=='string'||!text.trim()||text.length>8000)throw Error('invalid_reviewed_text');
 const all=sentences(text);
 const clean=all.filter(s=>{masks.lastIndex=0;return !masks.test(s);});
 const evidence=clean.map((text,i)=>({id:'E'+(i+1),text,attribution:attribution(text)}));
 const suggestions=Object.entries(cues).flatMap(([code,re])=>evidence.some(s=>re.test(s.text))?[{code,evidence:evidence.filter(s=>re.test(s.text)).map(s=>s.text),ids:evidence.filter(s=>re.test(s.text)).map(s=>s.id)}]:[]);
 // Suggestions are exact substrings, never normalized claims or estimated counts.
 const hints={date:[],affected:[],needs:[],location:[],actors:[]};
 function add(field,value,id){if(value.length<=400&&!hints[field].some(x=>x.value===value))hints[field].push({value,id});}
 for(const e of evidence){
   for(const m of e.text.matchAll(datePattern))add('date',m[0],e.id);
   for(const m of e.text.matchAll(/\b(?:children|workers|families|residents|survivors|enfants|travailleurs|familles|habitants|victimes|watoto|wafanyakazi|familia|wakazi|waathirika)\b/giu))add('affected',m[0],e.id);
   if(cues.humanitarian_need.test(e.text))add('needs',e.text,e.id);
 }
 return {narrative:clean.join('\n\n'),evidence,suggestions,omitted:all.length-clean.length,hints};
}
function requireValue(value){if(typeof value!=='string'||value!==value.trim()||!value||value.length>400)throw Error('invalid_field');return value;}
export function makeIncident(values, selected, metadata={}){
 const source=draftFromReviewed(metadata.approved);
 const sourceById=new Map(source.evidence.map(e=>[e.id,e.text]));
 const claims=metadata.claims;
 if(!Array.isArray(claims)||!claims.length||claims.length>120)throw Error('missing_evidence');
 const known=new Set();
 for(const c of claims){if(!c||Object.keys(c).length!==3||known.has(c.id)||sourceById.get(c.id)!==c.text||!attributionTypes.includes(c.attribution))throw Error('unsupported_narrative');known.add(c.id);}
 // Selection must preserve the original source order and exact sentence text.
 const order=source.evidence.filter(c=>known.has(c.id)).map(c=>c.id);
 if(order.join(',')!==claims.map(c=>c.id).join(','))throw Error('unsupported_narrative');
 const narrative=claims.map(c=>c.text).join('\n\n');
 if(narrative.length>6500||values.narrative!==narrative)throw Error('unsupported_narrative');
 const title=safeTitle[metadata.uiLang||'en'];
 if(values.title!==title)throw Error('unsupported_title');
 const types=[...new Set(claims.map(c=>c.attribution))];
 const type=types.length===1?({firsthand:'witness',secondhand:'secondhand',document:'document',mixed:'mixed',unclear:'unspecified'})[types[0]]:'mixed';
 const record={schema,synthetic:true,status:'unverified',requires_editorial_review:true,
  source_type:type,urgency:metadata.urgency||'unspecified',categories:[...new Set(selected)],language:metadata.language||'unspecified',
  title,narrative,evidence:claims.map(c=>({...c})),field_evidence:{},category_evidence:{}};
 if(!['urgent','routine','unspecified'].includes(record.urgency)||!['en','fr','sw','mixed','unspecified'].includes(record.language))throw Error('invalid_metadata');
 if(!record.categories.length||record.categories.some(c=>!categories.some(x=>x[0]===c)))throw Error('invalid_category');
 for(const f of dataFields){
   const v=String(values[f]??'').trim();if(!v){record[f]=null;record.field_evidence[f]=[];continue;}
   requireValue(v);
   const parts=v.split('; ').map(requireValue);
   const ids=new Set();
   for(const part of parts){const matching=claims.filter(c=>c.text.includes(part));if(!matching.length)throw Error('unsupported_field:'+f);for(const c of matching)ids.add(c.id);}
   record[f]=v;record.field_evidence[f]=[...ids];
 }
 for(const code of record.categories){const ids=claims.filter(c=>code==='other'||cues[code]?.test(c.text)).map(c=>c.id);if(!ids.length)throw Error('unsupported_category:'+code);record.category_evidence[code]=ids;}
 record.safeguarding_review_required=record.categories.some(c=>['child_labor','sexual_violence','forced_labor','physical_violence','armed_conflict','human_trafficking','abduction','intimidation','hazardous_mining'].includes(c));
 // Do not export any unreviewed original content or AI-generated prose.
 if(new TextEncoder().encode(JSON.stringify(record)).length>60000)throw Error('field_limit');
 return record;
}
export function incidentText(r){return [r.title,r.narrative,...dataFields.map(k=>r[k]).filter(Boolean)].join('\n\n');}
export function reportText(r,markdown=false){
 const labels={date:'Incident date (reported)',location:'Location (approved)',affected:'Affected people (reported)',actors:'Alleged actors',needs:'Reported needs'};
 const cat=r.categories.map(c=>categories.find(x=>x[0]===c)[1]).join(', ');
 const attr={firsthand:'Firsthand observation',secondhand:'Secondhand report / allegation',document:'Document-reported',mixed:'Mixed attribution',unclear:'Attribution unclear'};
 return [markdown?'# '+r.title:r.title,'FICTIONAL — UNVERIFIED — REQUIRES EDITORIAL REVIEW',...r.evidence.map(c=>'['+c.id+' · '+attr[c.attribution]+'] '+c.text),'Categories: '+cat,...dataFields.map(k=>labels[k]+': '+(r[k]||'Not provided')+(r.field_evidence[k].length?' ['+r.field_evidence[k].join(', ')+']':'')), 'Source type: '+r.source_type,'Urgency (reporter-selected): '+r.urgency].join('\n\n')+'\n';
}
export function incidentCSV(r){
 const quote=v=>{let x=v&&typeof v==='object'?JSON.stringify(v):String(v??'');if(/^[\s\u0000-\u001f]*[=+@-]/u.test(x)||/^[\t\r\n]/u.test(x))x="'"+x;return '"'+x.replaceAll('"','""')+'"';};
 const keys=Object.keys(r);return keys.map(quote).join(',')+'\r\n'+keys.map(k=>quote(r[k])).join(',')+'\r\n';
}
