import test from 'node:test';
import assert from 'node:assert/strict';
import {hybridAnalyze} from '../advanced/hybrid.mjs';
import {analyze,compose} from '../src/workflow.mjs';
const entity=(start,end,label)=>({start,end,label,score:.91});
test('all checkpoint entity categories, including DATE, are represented',()=>{
 const r=hybridAnalyze('Ada Kivu Clinic Monday X','en',[entity(0,3,'PER'),entity(4,8,'LOC'),entity(9,15,'ORG'),entity(16,22,'DATE'),entity(23,24,'MISC')],'advanced');
 assert.equal(r.direct[0].type,'name');assert.deepEqual(r.contexts.flatMap(c=>c.categories),['location','organization','date','misc']);
});
test('advanced mode preserves structured contacts but differs from hybrid',()=>{
 const t='My name is Fictional Person. demo@example.invalid';
 assert.equal(hybridAnalyze(t,'en',[],'advanced').direct.length,1);
 assert.equal(hybridAnalyze(t,'en',[],'hybrid').direct.length,2);
});
test('conservative complementary person cues across languages',()=>{
 for(const t of ['Mr. Tano Kivu spoke.','Mme Aline Zuri témoigne.','Bw. Juma Kito alizungumza.','shahidi anayeitwa Amani Kito alisema.'])assert.ok(analyze(t,'en').direct.some(f=>f.type==='name'),t);
});
test('model clues overlapping a baseline context merge',()=>{
 const t='I work at the village clinic.';
 const r=hybridAnalyze(t,'en',[entity(14,28,'ORG')]);assert.equal(r.contexts.length,1);assert.ok(r.contexts[0].categories.includes('organization'));
});
test('overlapping context and direct replacements never expose partial direct span',()=>{
 const text='abcdefghij';
 const output=compose(text,{direct:[{start:2,end:8,type:'name'}],contexts:[{start:5,end:9}]},'en',new Set(),new Map([[5,{mode:'generalize',value:'nearby'}]]));
 assert.equal(output,'ab[CONTEXT MASKED]j');
});
test('unknown labels and malformed model findings fail closed',()=>{
 for(const es of [[entity(0,2,'UNKNOWN')],[null],[{start:0,end:2,label:'PER',score:NaN}]])assert.throws(()=>hybridAnalyze('abc','en',es));
});
