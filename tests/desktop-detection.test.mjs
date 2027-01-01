import assert from 'node:assert/strict';
import test from 'node:test';
import {hybridAnalyze} from '../advanced/hybrid.mjs';
import {compose} from '../src/workflow.mjs';
const e=(start,end,label='PER')=>({start,end,label,score:.9});
for(const name of ['Aline Zuri','Amani Zuri']){
 test('within-word model fragmentation: '+name,()=>{
  const text=name+' spoke.';
  for(const mode of ['advanced','hybrid']){
   const r=hybridAnalyze(text,'en',[e(0,1),e(1,10)],mode);
   assert.deepEqual(r.direct.map(({start,end,type})=>({start,end,type})),[{start:0,end:10,type:'name'}]);
   assert.equal(compose(text,r,'en',new Set(),new Map()),'[NAME] spoke.');
  }
 });
}
test('do not merge distinct names across whitespace or punctuation',()=>{
 const r=hybridAnalyze('Ada, Bea','en',[e(0,3),e(5,8)],'advanced');
 assert.equal(r.direct.length,2);
});
test('fragmentation handles astral Unicode offsets',()=>{
 const r=hybridAnalyze('😀 Amani Zuri','en',[e(2,3),e(3,12)],'advanced');
 assert.deepEqual(r.direct.map(({start,end})=>[start,end]),[[3,13]]);
});
test('merged contextual groups retain distinct model evidence',()=>{
 const text='Mon frère works at Kivu Clinic on Monday.';
 const r=hybridAnalyze(text,'en',[e(19,30,'ORG'),e(34,40,'DATE')]);
 assert.equal(r.contexts.length,1);
 assert.deepEqual(r.contexts[0].clues.map(c=>c.category),['organization','date']);
});

import {spanCoverage} from '../evaluation/coverage.mjs';
test('coverage separates complete fragmented masks, partial masks and misses',()=>{
 const gold={start:0,end:10};
 assert.equal(spanCoverage(gold,[{start:0,end:1},{start:1,end:10}]),'fullyCovered');
 assert.equal(spanCoverage(gold,[{start:0,end:1},{start:2,end:10}]),'partiallyCovered');
 assert.equal(spanCoverage(gold,[{start:11,end:15}]),'uncovered');
 assert.equal(spanCoverage(gold,[{start:0,end:4},{start:1,end:6}]),'partiallyCovered');
});
