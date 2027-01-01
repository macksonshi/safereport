// Requires locally installed Playwright and Chromium. Start loopback server first.
import {chromium} from 'playwright';
import assert from 'node:assert/strict';
const origin=process.env.SAFEREPORT_ORIGIN||'http://127.0.0.1:8765';
const browser=await chromium.launch();
try{
const context=await browser.newContext({serviceWorkers:'block'});
const external=[];
await context.route('**/*',route=>{const url=new URL(route.request().url());if(url.origin!==origin){external.push(url.origin);return route.abort();}return route.continue();});
const page=await context.newPage();
await page.goto(origin);
await page.locator('#report').fill('My name is Fictional Person. I work at the clinic.');
await page.locator('#review').click();
await page.waitForFunction(()=>document.getElementById('directCount').textContent==='1');
assert.equal(await page.locator('#download').isDisabled(),true);
const storage=await page.evaluate(async()=>({local:localStorage.length,session:sessionStorage.length,db:(await indexedDB.databases()).length,cookies:document.cookie}));
assert.deepEqual(storage,{local:0,session:0,db:0,cookies:''});
await page.reload();
assert.equal(await page.locator('#report').inputValue(),'');
assert.deepEqual(external,[]);
console.log('Browser smoke check passed; external requests blocked and monitored. Not an OS isolation test.');
}finally{await browser.close();}

