import test from 'node:test';
import assert from 'node:assert/strict';
import {analyze} from '../src/workflow.mjs';
test('redacted alias and profile do not duplicate contextual warnings',()=>{
const r=analyze('My alias is Sample Person. My profile is https://instagram.com/fictional_user.','en');
assert.equal(r.direct.length,2);assert.equal(r.contexts.length,0);
});
test('redacted name does not suppress independent employment clue',()=>{
const r=analyze('My name is Fictional Person and I work at the clinic.','en');
assert.ok(r.contexts.some(c=>c.categories.includes('employment')));
});
