// node shoot.mjs <outdir> : every screen layer as a transparent PNG at @3x (1179 x 2556), plus the flattened screen
import {createRequire} from 'module'; const {chromium}=createRequire(import.meta.url)('playwright'); import fs from 'fs';
const out=process.argv[2]; fs.mkdirSync(out,{recursive:true});
const br=await chromium.launch({args:['--allow-file-access-from-files']});
const p=await br.newPage({viewport:{width:393,height:852},deviceScaleFactor:3});
for(const l of ['all','base','sema','tirz','checks','button','ring']){
  await p.goto(`file://${process.cwd()}/screen.html?layer=${l}`); await p.waitForFunction('window.READY===true'); await p.waitForTimeout(100);
  await p.screenshot({path:`${out}/screen_${l}.png`,omitBackground:true}); }
await br.close(); console.log('ok');
