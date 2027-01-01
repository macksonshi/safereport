// Local, conservative report drafting. Only consume an explicitly reviewed testimony.
export const schema='org.vijanaafrica.safereport.incident.v1';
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
 sexual_violence:/sexual violence|sexual assault|\brape[d]?\b|violence sexuelle|\bviol(?:ée?s?|s)?\b|ubakaji|ukatili wa kingono/iu,
 physical_violence:/physical violence|beaten|assaulted|torture|violence physique|frappé|torturé|kupigwa|mateso/iu,
 armed_conflict:/armed conflict|armed group|conflit armé|groupe armé|migogoro ya silaha|kundi lenye silaha/iu,
 smuggling:/smuggl(?:ing|ed)|contrebande|magendo/iu,
 mining_abuse:/mining abuse|mine workers|mining site|site minier|mineurs|migodi|mgodi/iu,
 property_seizure:/confiscat|seizure of belongings|biens saisis|mali.{0,20}kunyang/iu,
 human_trafficking:/human trafficking|traite des personnes|usafirishaji haramu wa watu/iu,
 abduction:/abduct|kidnap|enlèvement|enlevé|utekaji nyara/iu,
 intimidation:/intimidat|threaten|menace|vitisho/iu,
 hazardous_mining:/hazardous mining|unsafe mine|conditions minières dangereuses|hali hatari za uchimbaji/iu,
 environmental_harm:/environmental harm|water pollution|pollution de l['’]eau|uchafuzi wa maji/iu,
 humanitarian_need:/humanitarian assistance|humanitarian aid|aide humanitaire|msaada wa kibinadamu/iu
};
const masks=/\[(?:CONTEXT MASKED|CONTEXTE MASQUÉ|MUKTADHA UMEFICHWA|NAME|NOM|JINA|EMAIL|COURRIEL|BARUA PEPE|PHONE|TÉLÉPHONE|SIMU|ID|IDENTIFIANT|KITAMBULISHO|ADDRESS|ADRESSE|ANWANI|SOCIAL HANDLE|PROFIL SOCIAL|AKAUNTI|ALIAS|PSEUDONYME|JINA MBADALA|COORDINATES|COORDONNÉES|VIWIANISHI|IDENTIFIER)\]/gu;
export function sentences(text){return [...text.matchAll(/[^\n]+?(?:[.!?](?=\s|$)|(?=\n|$))/gu)].map(m=>m[0].trim()).filter(Boolean);}
export function draftFromReviewed(text){
 if(typeof text!=='string'||!text.trim()||text.length>8000)throw Error('invalid_reviewed_text');
 const all=sentences(text);
 // Keep complete unmasked sentences, not guessed facts or auto-translations.
 const clean=all.filter(s=>{masks.lastIndex=0;return !masks.test(s);});
 // Keep all unmasked text for human editorial selection; category proposals are never facts.
 const suggestions=Object.entries(cues).flatMap(([code,re])=>clean.some(s=>re.test(s))?[{code,evidence:clean.filter(s=>re.test(s))}]:[]);
 const dateMatches=[...new Set(clean.flatMap(s=>s.match(/\b\d{1,2}\s+(?:January|February|March|April|May|June|July|August|September|October|November|December|janvier|février|mars|avril|mai|juin|juillet|août|septembre|octobre|novembre|décembre|Januari|Februari|Machi|Aprili|Mei|Juni|Julai|Agosti|Septemba|Oktoba|Novemba|Desemba)\s+\d{4}\b|\b\d{4}-\d{2}-\d{2}\b/giu)||[]))];
 const needs=clean.filter(s=>cues.humanitarian_need.test(s)).join(' ');
 return {narrative:clean.join('\n\n'),suggestions,omitted:all.length-clean.length,hints:{date:dateMatches.length===1?dateMatches[0]:'',needs:needs.length<=400?needs:''}};
}
export const fields=['title','narrative','date','location','affected','actors','needs'];
export function makeIncident(values, selected, metadata={}){
 const record={schema,synthetic:true,status:'unverified',requires_editorial_review:true,
  source_type:metadata.source_type||'unspecified',urgency:metadata.urgency||'unspecified',categories:[...new Set(selected)],language:metadata.language||'mixed'};
 if(!['witness','secondhand','document','unspecified'].includes(record.source_type)||!['urgent','routine','unspecified'].includes(record.urgency)||!['en','fr','sw','mixed','unspecified'].includes(record.language))throw Error('invalid_metadata');
 if(!record.categories.length||record.categories.some(c=>!categories.some(x=>x[0]===c)))throw Error('invalid_category');
 for(const f of fields){const v=String(values[f]??'').trim();if(v.length>(f==='narrative'?6500:400))throw Error('field_limit');record[f]=v||null;}
 if(!record.title||!record.narrative)throw Error('missing_required');
 record.safeguarding_review_required=record.categories.some(c=>['child_labor','sexual_violence','forced_labor','physical_violence','armed_conflict','human_trafficking','abduction','intimidation','hazardous_mining'].includes(c));
 return record;
}
export function incidentText(r){return [r.title,r.narrative,...fields.slice(2).map(k=>r[k]).filter(Boolean)].join('\n\n');}
export function reportText(r,markdown=false){
 const labels={date:'Incident date (reported)',location:'Location (approved)',affected:'Affected people (reported)',actors:'Alleged actors',needs:'Reported needs'};
 return [markdown?'# '+r.title:r.title,'FICTIONAL — UNVERIFIED — REQUIRES EDITORIAL REVIEW',r.narrative,'Categories: '+r.categories.join(', '),...fields.slice(2).map(k=>labels[k]+': '+(r[k]||'Not provided')), 'Source type: '+r.source_type,'Urgency (reporter-selected): '+r.urgency].join('\n\n')+'\n';
}
export function incidentCSV(r){
 const quote=v=>{let x=Array.isArray(v)?v.join(';'):String(v??'');if(/^[\s\u0000-\u001f]*[=+@-]/u.test(x)||/^[\t\r\n]/u.test(x))x="'"+x;return '"'+x.replaceAll('"','""')+'"';};
 const keys=Object.keys(r);return keys.map(quote).join(',')+'\r\n'+keys.map(k=>quote(r[k])).join(',')+'\r\n';
}
