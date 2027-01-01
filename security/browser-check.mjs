// Requires installed Playwright and Chromium; start dedicated service first.
// --advanced exercises the real provisioned transformer via the browser.
import {chromium} from 'playwright';
import assert from 'node:assert/strict';
const origin=process.env.SAFEREPORT_ORIGIN||'http://127.0.0.1:8765';
const advanced=process.argv.includes('--advanced');
const browser=await chromium.launch();
try{
 const context=await browser.newContext({serviceWorkers:'block'});
 const external=[];
 let blockInference=false,successfulInference=0;
 await context.route('**/*',route=>{
  const url=new URL(route.request().url());
  if(url.origin!==origin){external.push(url.origin);return route.abort();}
  if(blockInference&&url.pathname==='/api/ner')return route.abort();
  return route.continue();
 });
 const page=await context.newPage();
 page.on('response',r=>{if(r.url()===origin+'/api/ner'&&r.ok())successfulInference++;});
 await page.goto(origin);
 await page.locator('#report').fill('My name is Fictional Person. I work at the clinic.');
 await page.locator('#review').click();
 await page.waitForFunction(()=>document.getElementById('directCount').textContent==='1');
 assert.equal(await page.locator('#download').isDisabled(),true);
 if(advanced){
  await page.waitForFunction(()=>document.getElementById('modelStatus').textContent==='Local transformer available');
  for(const mode of ['advanced','hybrid']){
   await page.locator('#engine').selectOption(mode);
   await page.locator('#report').fill('My name is Fictional Person. Contact demo@example.invalid.');
   const before=successfulInference;
   await page.locator('#review').click();
   await page.waitForFunction(()=>document.getElementById('directCount').textContent!=='—');
   assert.ok(successfulInference>before,'No successful transformer inference');
   const decisions=page.locator('#context select');
   for(let i=0;i<await decisions.count();i++)await decisions.nth(i).selectOption('keep');
   await page.locator('#recheck').click();
   await page.waitForFunction(()=>!document.getElementById('confirmExport').disabled);
   await page.locator('#confirmExport').check();
   assert.equal(await page.locator('#download').isDisabled(),false);
   await page.locator('#output').fill('Contact edited@example.invalid.');
   assert.equal(await page.locator('#download').isDisabled(),true);
   await page.locator('#recheck').click();
   await page.waitForFunction(()=>!document.getElementById('confirmExport').disabled);
   assert.match(await page.locator('#exportRisk').textContent(),/direct identifiers: [1-9]/);
   // Simulate a local connection failure, not a model result, after editing.
   blockInference=true;
   await page.locator('#output').fill('Contact another@example.invalid.');
   await page.locator('#recheck').click();
   await page.waitForFunction(()=>document.getElementById('exportRisk').textContent.includes('Analysis failed'));
   assert.equal(await page.locator('#download').isDisabled(),true);
   assert.equal(await page.locator('#confirmExport').isDisabled(),true);
   blockInference=false;
  }
 }
 const storage=await page.evaluate(async()=>({local:localStorage.length,session:sessionStorage.length,db:(await indexedDB.databases()).length,cookies:document.cookie}));
 assert.deepEqual(storage,{local:0,session:0,db:0,cookies:''});
 await page.reload();
 assert.equal(await page.locator('#report').inputValue(),'');
 assert.deepEqual(external,[]);
 console.log(JSON.stringify({browser:'chromium',advanced,successfulInference,externalRequests:external.length,storage,passed:true,limitation:'Monitored application requests only; not OS network isolation or independent audit.'}));
}finally{await browser.close();}
