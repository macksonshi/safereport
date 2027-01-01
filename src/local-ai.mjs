import {analyze} from './workflow.mjs';
import {hybridAnalyze} from '../advanced/hybrid.mjs';
const protocol='safereport-local-v1';
const local=()=>location.protocol==='http:' && location.hostname==='127.0.0.1';
async function request(path, options={}, timeout=30000){
 if(!local())throw new Error('model_unavailable');
 let response;const controller=new AbortController();const timer=setTimeout(()=>controller.abort(),timeout);
 const headers=new Headers(options.headers||{});
 if(typeof window.__SAFEREPORT_DESKTOP_SESSION__==='string')headers.set('X-SafeReport-Session',window.__SAFEREPORT_DESKTOP_SESSION__);
 try {response=await fetch(path,{...options,headers,cache:'no-store',credentials:'omit',redirect:'error',signal:controller.signal});}
 catch {throw new Error('model_unavailable');}finally{clearTimeout(timer);}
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

export async function writerReady(){try{return (await request('/api/status')).writer_available===true;}catch{return false;}}
export async function runDraft(text,language){const data=await request('/api/draft',{method:'POST',headers:{'Content-Type':'application/json','X-SafeReport':'1'},body:JSON.stringify({text,language})},180000);if(typeof data.draft!=='string'||!data.draft.trim()||data.draft.length>6500)throw Error('invalid_draft');return data.draft;}
