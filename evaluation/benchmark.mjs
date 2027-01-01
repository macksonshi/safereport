import {analyze} from '../src/workflow.mjs';
const templates=[
['en','My name is ','My email is ','I work at the clinic.','People witnessed an incident.'],
['fr',"Je m'appelle ",'Mon adresse électronique est ','Je travaille près du village.','Des personnes ont vu un incident.'],
['sw','Jina langu ni ','Barua pepe yangu ni ','Ninaishi karibu na shule.','Watu waliona tukio.']];
const cases=[];
for(const [lang,name,email,risk,neutral] of templates)for(let i=0;i<100;i++){
const entity=['Sample Person','Fictional Witness','Example Reporter','Demo Subject'][i%4],address='sample'+i+'@example.invalid';
const parts=i%4===0?[neutral]:i%4===1?[name+entity+'.',neutral]:i%4===2?[email+address+'.',risk,neutral]:[name+entity+'.',email+address+'.',risk,neutral];
const text=parts.join(' ');const direct=[entity,address].filter(v=>text.includes(v)).map(v=>({start:text.indexOf(v),end:text.indexOf(v)+v.length}));const contexts=text.includes(risk)?[{start:text.indexOf(risk),end:text.indexOf(risk)+risk.length}]:[];
cases.push({lang,text,direct,contexts});}
function score(expected,actual){const e=new Set(expected.map(x=>x.start+':'+x.end)),a=new Set(actual.map(x=>x.start+':'+x.end));return {tp:[...a].filter(x=>e.has(x)).length,fp:[...a].filter(x=>!e.has(x)).length,fn:[...e].filter(x=>!a.has(x)).length};}
for(const lang of ['en','fr','sw','all'])for(const kind of ['direct','contexts']){const total={tp:0,fp:0,fn:0};for(const c of cases.filter(c=>lang==='all'||c.lang===lang)){const s=score(c[kind],analyze(c.text,'en')[kind]);for(const k of Object.keys(total))total[k]+=s[k];}const {tp,fp,fn}=total;console.log(JSON.stringify({lang,kind,...total,precision:tp/(tp+fp)||0,recall:tp/(tp+fn)||0,f1:2*tp/(2*tp+fp+fn)||0}));}
