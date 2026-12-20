import {createRequire} from 'module'; const {chromium}=createRequire(import.meta.url)('playwright');
const [fmt,out,t='9',sema='',tirz='']=process.argv.slice(2);
const dims={'9x16':[1080,1920],'4x5':[1080,1350],'1x1':[1080,1080]}[fmt];
const b=await chromium.launch(); const p=await b.newPage({viewport:{width:dims[0],height:dims[1]}});
await p.goto(`file://${process.cwd()}/endcard.html?fmt=${fmt}&t=${t}&sema=${encodeURIComponent(sema)}&tirz=${encodeURIComponent(tirz)}`);
await p.waitForFunction('window.READY===true'); await p.waitForTimeout(150);
console.log(JSON.stringify(await p.evaluate('window.META')));
await p.screenshot({path:out}); await b.close();
