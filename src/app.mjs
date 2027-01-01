import {review} from './review.mjs';
const strings={
en:['Experimental. Fictional data only. Missed identifiers are possible.','Sample report','Review','Clear','Suggested redaction (review manually)','Potential identifiers'],
fr:['Expérimental. Données fictives uniquement. Des identifiants peuvent être manqués.','Rapport fictif','Vérifier','Effacer','Masquage proposé (vérifier manuellement)','Identifiants possibles'],
sw:['Majaribio. Tumia taarifa za kubuni pekee. Baadhi ya vitambulisho vinaweza kukosekana.','Ripoti ya mfano','Kagua','Futa','Ufichaji uliopendekezwa (kagua mwenyewe)','Vitambulisho vinavyowezekana']};
const el=id=>document.getElementById(id);
function labels(){const lang=el('language').value;document.documentElement.lang=lang;const s=strings[lang];['warning','label','review','clear','outputLabel'].forEach((id,i)=>el(id).textContent=s[i]);el('status').textContent='';}
el('language').addEventListener('change',labels);
el('review').addEventListener('click',()=>{const result=review(el('report').value);el('output').value=result.output;el('status').textContent=strings[el('language').value][5]+': '+result.findings.length;});
el('clear').addEventListener('click',()=>{el('report').value='';el('output').value='';el('status').textContent='';});
el('report').addEventListener('input',()=>{el('output').value='';el('status').textContent='';});labels();
