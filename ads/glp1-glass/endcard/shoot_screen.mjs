// node shoot_screen.mjs <fmt> <outdir> <sema.png> <tirz.png> : the end card as the phone's app page, every layer as a
// transparent @3x PNG (1179 x 2556) named like v1ugc/phone/shoot.mjs, for phone.py --layers
import {createRequire} from 'module'; const {chromium}=createRequire(import.meta.url)('playwright'); import fs from 'fs';
const [fmt,out,sema,tirz]=process.argv.slice(2); fs.mkdirSync(out,{recursive:true});
const br=await chromium.launch({args:['--allow-file-access-from-files']});
const p=await br.newPage({viewport:{width:393,height:852},deviceScaleFactor:3});
for(const l of ['all','base','sema','tirz','checks','button','ring']){
  await p.goto(`file://${process.cwd()}/endcard.html?fmt=${fmt}&screen=1&layer=${l}&sema=${encodeURIComponent(sema)}&tirz=${encodeURIComponent(tirz)}`);
  await p.waitForFunction('window.READY===true'); await p.waitForTimeout(200);
  await p.screenshot({path:`${out}/screen_${l}.png`,omitBackground:true}); }
await br.close(); console.log('ok');
