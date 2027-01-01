import test from 'node:test';
import assert from 'node:assert/strict';
import {contextualReview} from '../src/context-model.mjs';
const cases=[["en","I work at the village clinic.",true],["fr","Je travaille près du village.",true],["sw","Ninaishi karibu na shule.",true],["en","Several residents reported damage.",false],["fr","Des habitants signalent des dégâts.",false],["sw","Wakazi waliripoti tukio.",false],["en","xyzzy.",false]];
for(const [lang,text,expected] of cases)test(lang+': '+text,()=>assert.equal(contextualReview(text,lang)[0].flag,expected));
