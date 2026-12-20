// node render.mjs <fmt> <outdir> [from] [to] : transparent overlay PNG per frame (24 fps) for t < picture_end
import {createRequire} from 'module'; const {chromium}=createRequire(import.meta.url)('playwright');
import fs from 'fs';
const [fmt,outdir,from='0',to='']=process.argv.slice(2);
const TL=JSON.parse(fs.readFileSync(new URL('./timeline.json',import.meta.url)));
const N=Math.round(TL.picture_end*TL.fps); const a=+from, b=to?+to:N;
const dims={'9x16':[1080,1920],'4x5':[1080,1350],'1x1':[1080,1080]}[fmt];
fs.mkdirSync(outdir,{recursive:true});
const br=await chromium.launch({args:['--allow-file-access-from-files']}); const p=await br.newPage({viewport:{width:dims[0],height:dims[1]}});
await p.goto(`file://${process.cwd()}/overlay.html?fmt=${fmt}`); await p.waitForFunction('window.READY===true');
for(let f=a;f<b;f++){ await p.evaluate(t=>draw(t),f/TL.fps); await p.screenshot({path:`${outdir}/${String(f).padStart(4,'0')}.png`,omitBackground:true}); }
await br.close(); console.log('wrote',b-a,'frames');
