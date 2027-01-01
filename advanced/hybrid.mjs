import {analyze,identifierOnly} from '../src/workflow.mjs';
import {redact} from '../src/review.mjs';
// Python offsets count Unicode code points; JavaScript indexes UTF-16 units.
const types={PER:'name',PERSON:'name',LOC:'location',LOCATION:'location',GPE:'location',
 ORG:'organization',ORGANIZATION:'organization',DATE:'date',MISC:'misc'};
export function hybridAnalyze(text,lang,entities,mode='hybrid',reportLang='auto'){
 if(!Array.isArray(entities)||!['advanced','hybrid'].includes(mode))throw new Error('Invalid model response');
 const offsets=[0];for(const c of text)offsets.push(offsets.at(-1)+c.length);
 const baseline=analyze(text,lang,reportLang);
 // Advanced mode keeps structured identifiers as a safety floor, not baseline contextual/person predictions.
 const direct=baseline.direct.filter(f=>mode==='hybrid'||f.type!=='name').map(f=>({...f,source:'standard'}));
 const contexts=mode==='hybrid'?baseline.contexts.map(c=>({...c,categories:[...c.categories],models:[...c.models]})):[];
 const modelContexts=[],modelNames=[];
 for(const e of entities){
   if(!e||!Number.isInteger(e.start)||!Number.isInteger(e.end)||e.start<0||e.end<=e.start||e.end>=offsets.length||!Number.isFinite(e.score)||e.score<0||e.score>1)throw new Error('Invalid model finding');
   const start=offsets[e.start],end=offsets[e.end],key=String(e.label).toUpperCase(),category=Object.hasOwn(types,key)?types[key]:null;
   if(!category)throw new Error('Unsupported model label');
   if(category==='name')modelNames.push({start,end,type:'name',source:'model'});
   else modelContexts.push({start,end,categories:[category],models:['advanced'],score:e.score,clues:[{start,end,category}]});
 }
 // Rejoin touching PER fragments only when the boundary is internal to a Unicode word.
 // Never join across whitespace or punctuation, or invent missing characters.
 modelNames.sort((a,b)=>a.start-b.start||b.end-a.end);
 const joined=[];
 for(const f of modelNames){
   const last=joined.at(-1);
   const internal=last&&last.end===f.start&&/[\p{L}\p{M}]$/u.test(text.slice(0,f.start))&&/^[\p{L}\p{M}]/u.test(text.slice(f.start));
   if(last&&(f.start<last.end||internal))last.end=Math.max(last.end,f.end);
   else joined.push({...f});
 }
 direct.push(...joined);
 direct.sort((a,b)=>a.start-b.start||b.end-a.end);
 const merged=[];
 for(const f of direct){const last=merged.at(-1);if(last&&f.start<last.end){last.end=Math.max(last.end,f.end);if(last.type!==f.type)last.type='identifier';last.source='combined';}else merged.push({...f});}
 // Do not repeat a model clue wholly covered by an already masked direct identifier.
 for(const c of modelContexts)if(!merged.some(f=>f.start<=c.start&&f.end>=c.end)){
   const sentence=[...text.matchAll(/[^\n]+?(?:[.!?](?=\s|$)|(?=\n|$))/gu)].find(m=>m.index<=c.start&&m.index+m[0].length>=c.end);
   if(sentence){const left=sentence.index,local=merged.filter(f=>f.start>=left&&f.end<=left+sentence[0].length).map(f=>({...f,start:f.start-left,end:f.end-left}));if(identifierOnly(redact(sentence[0],local,lang)))continue;}
   contexts.push(c);
 }
 contexts.sort((a,b)=>a.start-b.start||b.end-a.end);
 const distinct=[];
 for(const c of contexts){
   const last=distinct.at(-1);
   if(last&&c.start<last.end){last.end=Math.max(last.end,c.end);last.categories=[...new Set([...last.categories,...c.categories])];last.models=[...new Set([...last.models,...c.models])];last.clues=[...(last.clues||[]),...(c.clues||[])];}
   else distinct.push({...c});
 }
 for(const c of distinct)c.sentence=text.slice(c.start,c.end);
 return {...baseline,direct:merged,contexts:distinct,advanced:true,mode};
}
