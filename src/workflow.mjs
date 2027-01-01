import {review,redact} from './review.mjs';
import {contextualReview} from './context-model.mjs';
const supported=['en','fr','sw'];
const cues={en:/\b(?:the|my|i|work|live|witnessed|people|near)\b/gi,fr:/\b(?:je|mon|ma|les|des|du|près|travaille|personnes)\b/gi,sw:/\b(?:mimi|yangu|ninaishi|ninafanya|karibu|shule|watu|kijiji)\b/gi};
export function languageHint(text){const scores=supported.map(l=>[l,(text.match(cues[l])||[]).length]).sort((a,b)=>b[1]-a[1]);return scores[0][1]<2?'uncertain':scores[1][1]>=2?'mixed':scores[0][0];}
const riskRules=[
 ['employment',/\b(?:i work|my employer|je travaille|mon employeur|ninafanya kazi)\b/iu],
 ['relationship',/\b(?:my (?:brother|sister|father|mother|husband|wife|cousin|uncle|aunt|son|daughter)|mon frère|ma sœur|mon père|ma mère|mon cousin|ma cousine|mon oncle|ma tante|mon fils|ma fille|ndugu yangu|kaka yangu|dada yangu|mtoto wangu|mama yangu|baba yangu)\b/iu],
 ['location',/\b(?:i live|my home|je réside|j'habite|ninaishi|nyumbani kwangu)\b/iu],
 ['unique_role',/\b(?:the only|le seul|la seule|pekee)\b/iu]];
// Only suppress a whole sentence consisting of explicit identifier labels/connectors.
export function identifierOnly(text){
 const t=text.replace(/\[(?:NAME|NOM|JINA|ID|IDENTIFIANT|KITAMBULISHO|EMAIL|COURRIEL|BARUA PEPE|PHONE|TÉLÉPHONE|SIMU|ADDRESS|ADRESSE|ANWANI|SOCIAL HANDLE|PROFIL SOCIAL|AKAUNTI|ALIAS|PSEUDONYME|JINA MBADALA|COORDINATES|COORDONNÉES|VIWIANISHI|IDENTIFIER)\]/gu,'#');
 if(!t.includes('#'))return false;
 const clauses=t.replace(/(?:[,;]\s*|\s+)(?:and|et|na)\s+/giu,';').split(';');
 return clauses.every(c=>/^(?:(?:my (?:name|(?:telephone|phone|mobile)(?: number)?|email(?: address)?|(?:social media )?(?:username|handle)|profile|alias|(?:identification|identity|passport|national id) number|address)|mon (?:nom|numéro de téléphone|courriel|pseudonyme|profil|numéro d['’]identité)|mon adresse(?: électronique)?|ma (?:ligne|adresse)|je m['’]appelle|j['’]habite (?:au|à)|jina langu(?: la utani)? ni|anwani yangu ni|akaunti yangu ni|nambari ya kitambulisho ni|contact(?: me at)?|coord(?:inate)?s?)\s*(?:is|est|ni|:)?\s*)?#\s*[.!?]?$/iu.test(c.trim()));
}
export function analyze(text,lang,mode='auto'){
 const direct=review(text,lang).findings, contexts=[];
 for(const m of text.matchAll(/[^\n]+?(?:[.!?](?=\s|$)|(?=\n|$))/gu)){
  // Sentence boundaries inside email addresses are not treated as boundaries.
  const sentence=m[0].trim();if(!sentence)continue;
  const start=m.index+m[0].indexOf(sentence),end=start+sentence.length;
  const local=direct.filter(f=>f.start>=start&&f.end<=end).map(f=>({...f,start:f.start-start,end:f.end-start}));
  const masked=redact(sentence,local,lang);
  const models=mode==='auto'||mode==='mixed'?supported:[mode];const categories=riskRules.filter(([,pattern])=>pattern.test(masked)).map(([category])=>category);const matched=models.filter(l=>contextualReview(masked,l).some(x=>x.flag));const contactOnly=identifierOnly(masked);if(!contactOnly&&(categories.length||matched.length))contexts.push({start,end,sentence,categories,models:matched});
 }
 return {direct,contexts,languageHint:languageHint(text)};
}
export function compose(text,analysis,lang,excluded,decisions){
 const replacements=[];
 for(const c of analysis.contexts){const d=decisions.get(c.start);if(d?.mode==='mask')replacements.push({...c,value:({en:'[CONTEXT MASKED]',fr:'[CONTEXTE MASQUÉ]',sw:'[MUKTADHA UMEFICHWA]'})[lang]});else if(d?.mode==='generalize'&&d.value.trim())replacements.push({...c,value:d.value.trim()+(/[.!?]$/u.test(c.sentence)&&!/[.!?]$/u.test(d.value.trim())?c.sentence.at(-1):'')});}
 for(const f of analysis.direct){if(excluded.has(f.start))continue;
 const overlaps=replacements.filter(c=>c.start<f.end&&f.start<c.end);
 if(overlaps.length){
   if(overlaps.length===1&&overlaps[0].start<=f.start&&overlaps[0].end>=f.end)continue;
   // A partially overlapping decision must never expose the unmasked portion.
   const start=Math.min(f.start,...overlaps.map(c=>c.start)),end=Math.max(f.end,...overlaps.map(c=>c.end));
   for(const c of overlaps)replacements.splice(replacements.indexOf(c),1);
   replacements.push({start,end,value:({en:'[CONTEXT MASKED]',fr:'[CONTEXTE MASQUÉ]',sw:'[MUKTADHA UMEFICHWA]'})[lang]});
   continue;
 }replacements.push({...f,value:redact(text.slice(f.start,f.end),[{...f,start:0,end:f.end-f.start}],lang)});}
 let output=text;for(const f of replacements.sort((a,b)=>b.start-a.start))output=output.slice(0,f.start)+f.value+output.slice(f.end);
 // Recheck manually supplied generalizations and retained text only for suggestions; never silently alter user decisions.
 return output;
}

