// [T0=<s>] node seq.mjs <fmt> <outdir> [frames=72] [sema.png] [tirz.png] : the end card build-in + hold as a 24 fps PNG sequence
import {createRequire} from 'module'; const {chromium}=createRequire(import.meta.url)('playwright'); import fs from 'fs';
const [fmt,out,n='72',sema='',tirz='']=process.argv.slice(2);
const dims={'9x16':[1080,1920],'4x5':[1080,1350],'1x1':[1080,1080]}[fmt]; fs.mkdirSync(out,{recursive:true});
const b=await chromium.launch({args:['--allow-file-access-from-files']}); const p=await b.newPage({viewport:{width:dims[0],height:dims[1]}});
await p.goto(`file://${process.cwd()}/endcard.html?fmt=${fmt}&t=0&sema=${encodeURIComponent(sema)}&tirz=${encodeURIComponent(tirz)}`);
await p.waitForFunction('window.READY===true'); await p.waitForTimeout(150);
for(let f=0;f<+n;f++){ await p.evaluate(t=>window.pose(t),(+(process.env.T0||0))+f/24); await p.screenshot({path:`${out}/${String(f).padStart(4,'0')}.png`}); }
await b.close(); console.log('wrote',n);
