import {createRequire} from 'node:module';
import {mkdir,readFile} from 'node:fs/promises';
import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
const require=createRequire(import.meta.url);
const {chromium}=require(process.env.PLAYWRIGHT_PACKAGE || 'C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1112-737-0_26.1112.737.0_x64__3k8sg7r9htsxt/dependencies/node/node_modules/playwright');
const server=process.env.QA_URL?null:spawn(process.execPath,['server.mjs'],{env:{...process.env,PORT:'4174'},stdio:['ignore','pipe','inherit']});
if(server)await new Promise((resolve,reject)=>{server.stdout.once('data',resolve);server.once('error',reject);server.once('exit',code=>reject(Error(`server exited ${code}`)));});
const browser=await chromium.launch({channel:'msedge',headless:true});
const context=await browser.newContext({viewport:{width:1440,height:1050},permissions:['clipboard-read','clipboard-write']});
const page=await context.newPage(),errors=[];page.on('pageerror',e=>errors.push(e.message));
await mkdir('test-results',{recursive:true});
try{
 await page.goto(process.env.QA_URL||'http://127.0.0.1:4174');await page.locator('#copy-button:enabled').waitFor();
 assert.ok(await page.locator('#portrait').evaluate(img=>img.complete&&img.naturalWidth>0),'portrait loaded');
 assert.equal(await page.locator('.skill-row').count(),3);
 await page.locator('#task').fill('檢查這個構想 <script>alert(1)</script>');
 await page.locator('#preview-button').click();const prompt=await page.locator('#reading-content .full-prompt').textContent();assert.ok(prompt.includes('<script>alert(1)</script>'));await page.locator('#reading-dialog .close-dialog').click();
 await page.locator('#copy-button').click();assert.equal((await page.evaluate(()=>navigator.clipboard.readText())).replace(/\r\n/g,'\n'),prompt);
 const downloadPromise=page.waitForEvent('download');await page.locator('.export-actions [data-export]').click();const download=await downloadPromise;assert.equal(await readFile(await download.path(),'utf8'),prompt);
 await page.locator('#add-skill').click();assert.equal(await page.locator('.library-skill').count(),130);
 await page.locator('#skill-search').fill('grill-me');assert.equal(await page.locator('.library-skill').count(),1);await page.locator('.library-skill>button').click();await page.locator('#skill-dialog .dialog-bottom button').click();assert.equal(await page.locator('.skill-row').count(),4);assert.match(await page.locator('#dependency-note').textContent(),/1/);
 await page.getByRole('button',{name:'上移 計畫拷問',exact:true}).click();assert.equal(await page.locator('.skill-row').nth(2).getAttribute('data-slug'),'grill-me');
 await page.getByRole('button',{name:'移除 計畫拷問',exact:true}).click();assert.equal(await page.locator('.skill-row').count(),3);
 await page.locator('#reset-button').click();assert.equal(await page.locator('#task').inputValue(),'');
 await page.locator('#character-search').fill('nobody');assert.ok(await page.locator('#no-character').isVisible());assert.ok(await page.locator('#nadia-select').isHidden());await page.locator('#character-search').fill('');
 await page.screenshot({path:'test-results/desktop.png',fullPage:true});
 for(const width of [1440,1024,768,390,320]){await page.setViewportSize({width,height:844});assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),`overflow at ${width}`);}
 await page.setViewportSize({width:390,height:844});await page.screenshot({path:'test-results/mobile.png',fullPage:true});
 await page.locator('#add-more').click();await page.locator('#skill-search').fill('');await page.locator('[data-group="life"]').click();assert.ok(await page.locator('.library-skill').count()>0);await page.locator('#skill-search').fill('nothing-matches-123');assert.equal(await page.locator('.library-skill').count(),0);await page.locator('#skill-search').blur();await page.keyboard.press('Escape');await page.locator('#skill-dialog').waitFor({state:'hidden'});
 assert.deepEqual(errors,[]);console.log('Browser QA passed: full copy/export parity, 130 skills, dependency, reorder, reset, search, soft-skill filter, 5 widths, dialogs, no page errors.');
}finally{await browser.close();server?.kill();}
