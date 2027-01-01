// Experimental direct identifier detection. No safety guarantee.
const labels={en:{email:'EMAIL',phone:'PHONE',name:'NAME',id:'ID',address:'ADDRESS',identifier:'IDENTIFIER'},fr:{email:'COURRIEL',phone:'TÉLÉPHONE',name:'NOM',id:'IDENTIFIANT',address:'ADRESSE',identifier:'IDENTIFIANT'},sw:{email:'BARUA PEPE',phone:'SIMU',name:'JINA',id:'KITAMBULISHO',address:'ANWANI',identifier:'KITAMBULISHO'}};
export function redact(text,findings,lang='en',excluded=new Set()){
 let output=text;for(const f of [...findings].reverse())if(!excluded.has(f.start))output=output.slice(0,f.start)+'['+(labels[lang]||labels.en)[f.type]+']'+output.slice(f.end);return output;
}
export function review(text,lang='en'){
 const rules=[
 ['email',/[\p{L}\p{N}._%+-]+@[\p{L}\p{N}.-]+\.[\p{L}]{2,}/giu,0],
 ['phone',/(?<![\p{L}\d])\+?\d(?:[ .()-]*\d){7,14}(?![\p{L}\d])/gu,0],
 ['name',/(?:my name is|je m['’]appelle|jina langu ni)\s+([\p{L}\p{M}]+(?:[ ’'-]+[\p{L}\p{M}]+){0,3})(?=[,.!?;\n]|$)/giu,1],
 ['id',/(?:passport|identity number|numéro de passeport|numéro d'identité|nambari ya kitambulisho)\s*(?:[:=]\s*|is\s+|est\s+|ni\s+)?([A-Z0-9-]{5,25})\b/giu,1],
 ['address',/(?:my address is|mon adresse est|anwani yangu ni)\s+([^\n;.!?]+)/giu,1]];
 const findings=[];for(const [type,pattern,group] of rules)for(const m of text.matchAll(pattern)){const value=m[group];const start=m.index+(group?m[0].lastIndexOf(value):0);findings.push({type,start,end:start+value.length});}
 findings.sort((a,b)=>a.start-b.start||b.end-a.end);const merged=[];for(const f of findings){const last=merged.at(-1);if(last&&f.start<last.end){last.end=Math.max(last.end,f.end);last.type='identifier';}else merged.push({...f});}
 return {findings:merged,output:redact(text,merged,lang)};
}
