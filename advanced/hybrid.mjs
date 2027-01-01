import {analyze,compose} from '../src/workflow.mjs';
// Python offsets are Unicode code points; browser offsets are UTF-16.
export function hybridAnalyze(text,lang,entities){
 if(!Array.isArray(entities))throw new Error('Advanced inference unavailable');
 const offsets=[0];for(const c of text)offsets.push(offsets.at(-1)+c.length);
 const baseline=analyze(text,lang,'auto');
 const direct=baseline.direct.map(f=>({...f,source:'baseline'}));
 const contexts=baseline.contexts.map(f=>({...f}));
 for(const e of entities){
 if(!Number.isInteger(e.start)||!Number.isInteger(e.end)||e.start<0||e.end<=e.start||e.end>=offsets.length||!Number.isFinite(e.score)||e.score<0||e.score>1)throw new Error('Invalid model finding');
 const start=offsets[e.start],end=offsets[e.end],label=String(e.label).toUpperCase();
 if(['PER','PERSON'].includes(label))direct.push({start,end,type:'name',source:'model'});
 else if(['LOC','LOCATION','ORG','ORGANIZATION','GPE','MISC'].includes(label)){
 if(!contexts.some(c=>c.start<=start&&c.end>=end))contexts.push({start,end,sentence:text.slice(start,end),categories:[],models:['advanced']});
 }else throw new Error('Unsupported model label: '+label);
 }
 direct.sort((a,b)=>a.start-b.start||b.end-a.end);
 const merged=[];for(const f of direct){const last=merged.at(-1);if(last&&f.start<last.end){last.end=Math.max(last.end,f.end);if(last.type!==f.type)last.type='identifier';last.source='combined';}else merged.push({...f});}
 return {...baseline,direct:merged,contexts:contexts.sort((a,b)=>a.start-b.start),advanced:true};
}
