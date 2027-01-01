// Same developer-authored fixtures for each engine. Direct = exact span, context = one-to-one overlap.
import fs from 'node:fs';
import {analyze} from '../src/workflow.mjs';
import {hybridAnalyze} from '../advanced/hybrid.mjs';
import {spanCoverage} from './coverage.mjs';
const read=p=>fs.readFileSync(p,'utf8').trim().split('\n').map(JSON.parse);
const cases=read(new URL('./diverse.jsonl',import.meta.url));
const pred=process.argv[2]?read(process.argv[2]):null;
const predictions=new Map(pred?.map(x=>[x.id,x.findings])||[]);
if(pred&&(pred.length!==cases.length||predictions.size!==cases.length||cases.some(c=>!predictions.has(c.id))))throw Error('Incomplete predictions');
const modes=pred?['standard','advanced','hybrid']:['standard'];
const groups=new Map(),errors=[],coverageGroups=new Map();
function gold(text,phrases){return phrases.map(p=>{const start=text.indexOf(p);if(start<0||text.indexOf(p,start+1)!==-1)throw Error('Invalid or ambiguous annotation');return {start,end:start+p.length};});}
function compare(a,b,kind){
 const used=new Set(),extra=[];
 for(const f of b){const i=a.findIndex((g,i)=>!used.has(i)&&(kind==='direct'?g.start===f.start&&g.end===f.end:g.start<f.end&&f.start<g.end));if(i<0)extra.push([f.start,f.end]);else used.add(i);}
 return {tp:used.size,fp:extra.length,fn:a.length-used.size,missed:a.filter((_,i)=>!used.has(i)).map(g=>[g.start,g.end]),extra};
}
for(const c of cases){
 if(c.synthetic!==true)throw Error('Synthetic fixtures only');
 for(const mode of modes){
  const r=mode==='standard'?analyze(c.text,'en','auto'):hybridAnalyze(c.text,'en',predictions.get(c.id),mode);
  for(const lang of [c.lang,'all']){
   const key=[mode,lang].join(':');const v=coverageGroups.get(key)||{fullyCovered:0,partiallyCovered:0,uncovered:0};
   for(const span of gold(c.text,c.direct))v[spanCoverage(span,r.direct)]++;
   coverageGroups.set(key,v);
  }
  for(const kind of ['direct','contexts']){
   const result=compare(gold(c.text,c[kind]),r[kind],kind);
   if(result.fp||result.fn)errors.push({id:c.id,mode,kind,missed:result.missed,extra:result.extra});
   for(const lang of [c.lang,'all']){const key=[mode,lang,kind].join(':');const g=groups.get(key)||{tp:0,fp:0,fn:0};for(const k of ['tp','fp','fn'])g[k]+=result[k];groups.set(key,g);}
  }
 }
}
const metrics=[...groups].map(([key,{tp,fp,fn}])=>{const [mode,lang,kind]=key.split(':');return {mode,lang,kind,tp,fp,fn,precision:tp+fp?tp/(tp+fp):null,recall:tp+fn?tp/(tp+fn):null,f1:2*tp+fp+fn?2*tp/(2*tp+fp+fn):null};});
const directCoverage=[...coverageGroups].map(([key,counts])=>{const [mode,lang]=key.split(':');return {mode,lang,...counts};});
console.log(JSON.stringify({dataset:'42 developer-authored fictional cases; not independent',directMatching:'exact span, type agnostic',contextMatching:'greedy one-to-one overlap, category agnostic; context boundaries differ by engine',metrics,directCoverage,coverageMethod:'Union of detected direct spans over each gold direct span; assumes every direct finding is masked, not actual output or field anonymity.',errors},null,2));
