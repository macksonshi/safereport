// Experimental direct identifier detection. No safety guarantee.
const labels={en:{coordinate:'COORDINATES',social:'SOCIAL HANDLE',alias:'ALIAS',email:'EMAIL',phone:'PHONE',name:'NAME',id:'ID',address:'ADDRESS',identifier:'IDENTIFIER'},fr:{coordinate:'COORDONNÉES',social:'PROFIL SOCIAL',alias:'PSEUDONYME',email:'COURRIEL',phone:'TÉLÉPHONE',name:'NOM',id:'IDENTIFIANT',address:'ADRESSE',identifier:'IDENTIFIANT'},sw:{coordinate:'VIWIANISHI',social:'AKAUNTI',alias:'JINA MBADALA',email:'BARUA PEPE',phone:'SIMU',name:'JINA',id:'KITAMBULISHO',address:'ANWANI',identifier:'KITAMBULISHO'}};
export function redact(text,findings,lang='en',excluded=new Set()){
 let output=text;for(const f of [...findings].reverse())if(!excluded.has(f.start))output=output.slice(0,f.start)+'['+(labels[lang]||labels.en)[f.type]+']'+output.slice(f.end);return output;
}
export function review(text,lang='en'){
 const rules=[
 ['coordinate',/(?<![\d.])[+-]?\d{1,2}\.\d{3,}\s*,\s*[+-]?\d{1,3}\.\d{3,}(?!\d|\.\d)/gu,0],
 ['social',/https?:\/\/(?:www\.)?(?:facebook\.com|instagram\.com|x\.com|twitter\.com|tiktok\.com|linkedin\.com\/in)\/[^\s<>"',;!?]+(?<!\.)/giu,0],
 ['social',/(?<![\p{L}\p{N}._%+-])@[\p{L}\p{N}_]{2,30}(?:\.[\p{L}\p{N}_]+)*/gu,0],
 ['alias',/(?:also known as|my alias is|alias|mon pseudonyme est|jina langu la utani ni)\s*[:=]?\s+([\p{L}\p{M}\p{N}_-]+(?:[ ]+[\p{L}\p{M}\p{N}_-]+){0,2})(?=[,.!?;\n]|$)/giu,1],
 ['email',/[\p{L}\p{N}._%+-]+@[\p{L}\p{N}.-]+\.[\p{L}]{2,}/giu,0],
 ['id',/(?:passport|identity number|identification number|national id(?: number)?|numéro de passeport|numéro d['’]identité|namba(?:ri)? ya kitambulisho)\s*(?:[:=]\s*|is\s+|est\s+|ni\s+)?([A-Z0-9][A-Z0-9-]{4,24})\b/giu,1],
 ['phone',/(?<![\p{L}\d])\+?\d(?:[ .()-]*\d){7,14}(?![\p{L}\d])/gu,0],
 ['name',/(?:my name is|je m['’]appelle|jina langu ni)\s+([\p{L}\p{M}]+(?:[ ’'-]+[\p{L}\p{M}]+){0,3})(?=[,.!?;\n]|$)/giu,1],
 // Conservative honorific/role cue; no general capitalization-only name rule.
 ['name',/(?:\bMr\.|\bMrs\.|\bMs\.|\bDr\.|\bM\.|\bMme\.?|\bMlle\.?|\bBw\.|\bBi\.|\bDkt\.|\bwitness named|\btémoin nommé|\btémoin nommée|\bshahidi anayeitwa)\s+(\p{Lu}[\p{L}\p{M}'’-]+(?:[ ]+\p{Lu}[\p{L}\p{M}'’-]+){0,2})/gu,1],

 ['address',/(?:my address is|mon adresse est|anwani yangu ni)\s+([^\n;.!?]+)/giu,1],
 ['address',/(?:j['’]habite (?:au|à)|je réside (?:au|à)|i live at|ninaishi (?:katika|kwenye))\s+(\d{1,6}\s*,?\s*(?:[\p{L}\p{M}'’-]+[ \t]+){0,5}(?:avenue|rue|boulevard|route|street|road|lane|drive|mtaa|barabara)\b[^\n;.!?]{0,100})/giu,1]];
 const findings=[];for(const [type,pattern,group] of rules)for(const m of text.matchAll(pattern)){const value=m[group];const start=m.index+(group?m[0].lastIndexOf(value):0);findings.push({type,start,end:start+value.length});}
 findings.sort((a,b)=>a.start-b.start||b.end-a.end);const merged=[];for(const f of findings){const last=merged.at(-1);if(last&&f.start<last.end){if(f.end>last.end||!['id','address'].includes(last.type)){last.end=Math.max(last.end,f.end);last.type='identifier';}}else merged.push({...f});}
 return {findings:merged,output:redact(text,merged,lang)};
}

