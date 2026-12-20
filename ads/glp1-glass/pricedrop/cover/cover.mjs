// Renders the V2 cover frames: node pricedrop/cover/cover.mjs -> pricedrop/delivery/covers/v2_cover_{9x16,4x5,1x1}.png
// and checks every element against the format's safe box (and the centre 1080x1440 for 9:16, the Instagram grid crop).
import {createRequire} from 'node:module'; import {mkdirSync, writeFileSync} from 'node:fs'; import path from 'node:path';
const {chromium} = createRequire('/opt/node22/lib/node_modules/')('playwright');
const HERE = path.dirname(new URL(import.meta.url).pathname), OUT = path.join(HERE, '..', 'delivery', 'covers'); mkdirSync(OUT, {recursive: true});
const b = await chromium.launch({args: ['--force-color-profile=srgb', '--font-render-hinting=none']}); let bad = 0; const rep = {};
for (const [fmt, w, h] of [['9x16', 1080, 1920], ['4x5', 1080, 1350], ['1x1', 1080, 1080]]) {
  const p = await b.newPage({viewport: {width: w, height: h}, deviceScaleFactor: 1});
  await p.goto(`file://${HERE}/cover.html?fmt=${fmt}`); await p.waitForFunction('window.READY===true');
  const m = await p.evaluate('window.META'); const [x0, y0, x1, y1] = m.safe; const errs = [];
  if (m.overflow) errs.push('stack overflows the content area');
  for (const it of m.items) { if ((it.cls === 'q' || it.cls === 'sa') && it.px < 30) errs.push(`${it.cls} ${it.px}px < 30 px qualifier floor`);
    if (it.cls === 'disc' || it.cls === '') { if (it.px < {'9x16': 22, '4x5': 21, '1x1': 21}[fmt]) errs.push('disclaimer below floor'); } }
  for (const it of m.items) { const [a, t, r, bt] = it.box;
    if (a < x0 - 1 || r > x1 + 1 || t < y0 - 1 || bt > y1 + 1) errs.push(`${it.cls} outside safe box ${it.box}`);
    if (fmt === '9x16' && (t < 240 || bt > 1680)) errs.push(`${it.cls} outside the 3:4 grid crop`); }
  await p.screenshot({path: path.join(OUT, `v2_cover_${fmt}.png`)});
  rep[fmt] = {errors: errs, items: m.items}; bad += errs.length; console.log(fmt, errs.length ? errs : 'all elements inside the safe box; qualifiers >= 30 px', m.items.filter(i => ['q', 'sa'].includes(i.cls)).map(i => i.px)); await p.close();
}
writeFileSync(path.join(OUT, 'cover_check.json'), JSON.stringify(rep, null, 1)); await b.close(); process.exitCode = bad ? 1 : 0;
