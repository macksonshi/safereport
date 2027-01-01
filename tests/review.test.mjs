import test from 'node:test';import assert from 'node:assert/strict';import {review} from '../src/review.mjs';
for(const text of ["My name is Fictional Person.","Je m'appelle Personne Fictive.","Jina langu ni Mtu Mfano."]) test(text,()=>assert.equal(review(text).output,'[REDACTED].'));
test('email and phone',()=>assert.equal(review('Contact demo@example.invalid or +243 000 000 000.').output,'Contact [REDACTED] or [REDACTED].'));
test('no match is not safety proof',()=>assert.equal(review('Near the market.').findings.length,0));
