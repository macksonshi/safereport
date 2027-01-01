import {contextualReview} from './context-model.mjs';
import {review} from './review.mjs';
const strings={
en:['Experimental. Fictional data only. Missed identifiers are possible.','Sample report','Review','Clear','Suggested redaction (review manually)','Potential identifiers'],
fr:['Expérimental. Données fictives uniquement. Des identifiants peuvent être manqués.','Rapport fictif','Vérifier','Effacer','Masquage proposé (vérifier manuellement)','Identifiants possibles'],
sw:['Majaribio. Tumia taarifa za kubuni pekee. Baadhi ya vitambulisho vinaweza kukosekana.','Ripoti ya mfano','Kagua','Futa','Ufichaji uliopendekezwa (kagua mwenyewe)','Vitambulisho vinavyowezekana']};
const el=id=>document.getElementById(id);
const demos={en:'My name is Fictional Person. I work at the village clinic. Contact demo@example.invalid.',fr:"Je m'appelle Personne Fictive. Je travaille près du village. Contact demo@example.invalid.",sw:'Jina langu ni Mtu Mfano. Ninaishi karibu na shule. demo@example.invalid.'};
const extra={en:['Load fictional example','Possible contextual identifiers (manual review)'],fr:['Charger un exemple fictif','Identifiants contextuels possibles (vérification manuelle)'],sw:['Pakia mfano wa kubuni','Vitambulisho vya muktadha vinavyowezekana (kagua mwenyewe)']};
function reset(){el('context').replaceChildren();el('output').value='';el('status').textContent='';}
function labels(){const lang=el('language').value;document.documentElement.lang=lang;const s=strings[lang];el('sample').textContent=extra[lang][0];el('contextTitle').textContent=extra[lang][1];reset();['warning','label','review','clear','outputLabel'].forEach((id,i)=>el(id).textContent=s[i]);el('status').textContent='';}
el('language').addEventListener('change',labels);
el('review').addEventListener('click',()=>{const result=review(el('report').value);el('context').replaceChildren();for(const item of contextualReview(result.output,el('language').value)){if(item.flag){const li=document.createElement('li');li.textContent=item.sentence;el('context').append(li);}}el('output').value=result.output;el('status').textContent=strings[el('language').value][5]+': '+result.findings.length;});
el('clear').addEventListener('click',()=>{el('report').value='';el('output').value='';el('status').textContent='';});
el('clear').addEventListener('click',reset);el('report').addEventListener('input',reset);el('sample').addEventListener('click',()=>{el('report').value=demos[el('language').value];reset();});labels();
