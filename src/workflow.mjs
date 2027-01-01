import {review,redact} from './review.mjs';
import {contextualReview} from './context-model.mjs';
export function analyze(text,lang){
 const direct=review(text,lang).findings, contexts=[];
 for(const m of text.matchAll(/[^.!?\n]+(?:[.!?](?!\S)|$)|[^ \n]+/gu)){
  // Sentence boundaries inside email addresses are not treated as boundaries.
  const sentence=m[0].trim();if(!sentence)continue;
  const start=m.index+m[0].indexOf(sentence),end=start+sentence.length;
  const local=direct.filter(f=>f.start>=start&&f.end<=end).map(f=>({...f,start:f.start-start,end:f.end-start}));
  const masked=redact(sentence,local,lang);
  if(contextualReview(masked,lang).some(x=>x.flag))contexts.push({start,end,sentence});
 }
 return {direct,contexts};
}
export function compose(text,analysis,lang,excluded,decisions){
 const replacements=[];
 for(const c of analysis.contexts){const d=decisions.get(c.start);if(d?.mode==='mask')replacements.push({...c,value:({en:'[CONTEXT MASKED]',fr:'[CONTEXTE MASQUÉ]',sw:'[MUKTADHA UMEFICHWA]'})[lang]});else if(d?.mode==='generalize'&&d.value.trim())replacements.push({...c,value:d.value});}
 for(const f of analysis.direct){if(excluded.has(f.start)||replacements.some(c=>c.start<f.end&&f.start<c.end))continue;replacements.push({...f,value:redact(text.slice(f.start,f.end),[{...f,start:0,end:f.end-f.start}],lang)});}
 let output=text;for(const f of replacements.sort((a,b)=>b.start-a.start))output=output.slice(0,f.start)+f.value+output.slice(f.end);
 // Recheck manually supplied generalizations and retained text only for suggestions; never silently alter user decisions.
 return output;
}
