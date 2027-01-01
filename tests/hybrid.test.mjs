import test from 'node:test';import assert from 'node:assert/strict';import {hybridAnalyze} from '../advanced/hybrid.mjs';
test('unicode offsets and advanced name',()=>{const r=hybridAnalyze('😀 Mtu Mfano spoke.','en',[{start:2,end:11,label:'PER',score:.9}]);assert.equal(r.direct[0].start,3);assert.equal(r.direct[0].end,12);});
test('invalid offsets fail closed',()=>assert.throws(()=>hybridAnalyze('abc','en',[{start:0,end:9,label:'PER',score:.9}])));
test('baseline remains active',()=>assert.equal(hybridAnalyze('demo@example.invalid','en',[]).direct.length,1));
test('missing model output fails closed',()=>assert.throws(()=>hybridAnalyze('abc','en',null)));
