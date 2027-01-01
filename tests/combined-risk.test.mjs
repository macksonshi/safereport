import test from 'node:test';import assert from 'node:assert/strict';import {combinedRisk} from '../advanced/combined-risk.mjs';
test('combined clues trigger review',()=>{const r=combinedRisk({direct:[],contexts:[{categories:['employment']},{categories:['location']}]});assert.equal(r.linkedCategories,true);assert.equal(r.reviewRequired,true);});
test('no findings is not an anonymity score',()=>assert.equal('safe' in combinedRisk({direct:[],contexts:[]}),false));
