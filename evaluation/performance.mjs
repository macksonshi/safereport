import {analyze} from '../src/workflow.mjs';
import {performance} from 'node:perf_hooks';
const text='My name is Fictional Person. Je travaille près du village. Ninaishi karibu na shule.';
for(let i=0;i<100;i++)analyze(text,'en');
const times=[];for(let i=0;i<1000;i++){const t=performance.now();analyze(text,'en');times.push(performance.now()-t);}
times.sort((a,b)=>a-b);console.log(JSON.stringify({engine:'baseline',iterations:times.length,p50_ms:times[499],p95_ms:times[949],rss_bytes:process.memoryUsage().rss,node:process.version,platform:process.platform,arch:process.arch}));
