import {analyze} from './workflow.mjs';
import {hybridAnalyze} from '../advanced/hybrid.mjs';
const protocol='safereport-local-v1';
const local=()=>location.protocol==='http:' && location.hostname==='127.0.0.1';
async function request(path, options={}){
 if(!local())throw new Error('model_unavailable');
 let response;
 try {response=await fetch(path,{...options,cache:'no-store',credentials:'omit',redirect:'error',signal:AbortSignal.timeout(30000)});}
 catch {throw new Error('model_unavailable');}
 if(!response.ok){let code;try{code=(await response.json()).error;}catch{}throw new Error(['input_limit','model_unavailable','inference_failed'].includes(code)?code:'inference_failed');}
 const data=await response.json();
 if(data.protocol!==protocol)throw new Error('model_unavailable');
 return data;
}
export async function modelReady(){
 try{return (await request('/api/status')).ready===true;}catch{return false;}
}
export async function runAnalysis(text,lang,reportLang,mode){
 if(mode==='standard')return analyze(text,lang,reportLang);
 if(!['advanced','hybrid'].includes(mode)||!await modelReady())throw new Error('model_unavailable');
 const data=await request('/api/ner',{method:'POST',headers:{'Content-Type':'application/json','X-SafeReport':'1'},body:JSON.stringify({text})});
 return hybridAnalyze(text,lang,data.findings,mode,reportLang);
}
