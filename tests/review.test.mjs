import test from 'node:test';import assert from 'node:assert/strict';import {review,redact} from '../src/review.mjs';
for(const [lang,input,expected] of [['en','My name is Fictional Person.','My name is [NAME].'],['fr',"Je m’appelle Personne Fictive.","Je m’appelle [NOM]."],['sw','Jina langu ni Mtu Mfano.','Jina langu ni [JINA].']])test(lang,()=>assert.equal(review(input,lang).output,expected));
test('contact',()=>assert.equal(review('Contact demo@example.invalid or +243 000 000 000.').output,'Contact [EMAIL] or [PHONE].'));
test('identity',()=>assert.equal(review('Passport: TEST-12345.').output,'Passport: [ID].'));
test('address',()=>assert.equal(review('My address is Fictional Street.').output,'My address is [ADDRESS].'));
test('user choice',()=>{const s='demo@example.invalid';const r=review(s);assert.equal(redact(s,r.findings,'en',new Set([0])),s);});
test('no match',()=>assert.equal(review('Near the market.').findings.length,0));