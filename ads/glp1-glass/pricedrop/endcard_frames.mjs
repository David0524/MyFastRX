// Pre-renders the shared V1/V2 end card (endcard/endcard.html, owned by the orchestrator) for the V2 animatic:
// one PNG per build-in frame (t = k / 30 s, k = 0..CARD_BUILD_F-1) plus the complete card ('final'), per format,
// with the Cycles card vials (pricedrop/plates/{sema,tirz}_card/still.png). It also records every text run's box,
// size, colour and opacity from the DOM, so pricedrop/qa.py checks the card exactly like the rest of the spot.
//   node pricedrop/endcard_frames.mjs [--ratio all|9x16,...]   -> pricedrop/endcard_frames/<ratio>/{k000..,final}.png + meta.json
import {createRequire} from 'node:module';
import {readFileSync, existsSync, mkdirSync, writeFileSync} from 'node:fs';
import path from 'node:path';
const require = createRequire('/opt/node22/lib/node_modules/');
const {chromium} = require('playwright');
const HERE = path.dirname(new URL(import.meta.url).pathname), ROOT = path.dirname(HERE);
const argv = process.argv.slice(2), flag = k => { const i = argv.indexOf(k); return i >= 0 ? argv[i + 1] : undefined; };
const TL = JSON.parse(readFileSync(path.join(HERE, 'timeline_gia4.json'), 'utf8'));   // the card is voice-independent
const card = TL.type.elements.find(e => e.kind === 'sharedCard'), NB = card.f_land - card.f_in;
const ratios = (flag('--ratio') || 'all') === 'all' ? Object.keys(TL.formats) : flag('--ratio').split(',');
import {spawnSync} from 'node:child_process';
spawnSync('python3', [path.join(HERE, 'blender', 'trim_card.py')], {stdio: 'inherit'});   // tight alpha crop of the Cycles card vials
const vialPng = id => { const p = path.join(HERE, 'plates', id, 'still_trim.png'); return existsSync(p) ? '../pricedrop/plates/' + id + '/still_trim.png' : ''; };
const sema = vialPng('sema_card'), tirz = vialPng('tirz_card');
if (!sema || !tirz) console.warn('WARNING: Cycles card vials missing -> the card shows its dashed placeholders (do not show to the client)');
const LB = [167, 172, 1384, 372], LW = 1600, LH = 532;   // logo content box inside the official JPG (px)

const browser = await chromium.launch({args: ['--no-sandbox', '--font-render-hinting=none', '--force-color-profile=srgb']});
for (const r of ratios) {
  const F = TL.formats[r], dir = path.join(HERE, 'endcard_frames', r); mkdirSync(dir, {recursive: true});
  const page = await browser.newPage({viewport: {width: F.w, height: F.h}, deviceScaleFactor: 1});
  const url = `file://${ROOT}/endcard/endcard.html?fmt=${r}&t=0&sema=${encodeURIComponent(sema)}&tirz=${encodeURIComponent(tirz)}`;
  await page.goto(url); await page.waitForFunction('window.READY===true');
  await page.evaluate(() => Promise.all([...document.images].map(im => im.complete ? 1 : new Promise(res => { im.onload = im.onerror = res; }))));
  const meta = {};
  const SUB = 4;   // build-in rendered at quarter-frame steps, so the compositor's shutter samples real in-between poses
  for (const k of [...Array(NB * SUB).keys(), 'final']) {
    const t = k === 'final' ? 9 : k / (TL.fps * SUB);
    await page.evaluate(t => window.pose(t), t);
    const name = k === 'final' ? 'final' : 'q' + String(k).padStart(4, '0');
    await page.screenshot({path: path.join(dir, name + '.png'), clip: {x: 0, y: 0, width: F.w, height: F.h}});
    meta[name] = await page.evaluate(([LB, LW, LH, settled]) => {
      const op = el => { let o = 1; for (let e = el; e && e.id !== 'card'; e = e.parentElement) o *= +getComputedStyle(e).opacity; return o; };
      const box = el => { const b = el.getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom].map(v => Math.round(v * 10) / 10); };
      const tight = el => { const rg = document.createRange(); rg.selectNodeContents(el); const b = rg.getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom].map(v => Math.round(v * 10) / 10); };
      const rec = (el, id, role, extra = {}) => { const cs = getComputedStyle(el); const rgb = cs.color.match(/\d+/g).slice(0, 3).map(Number);
        return {id, role, text: el.textContent.trim().replace(/\s+/g, ' '), px: parseFloat(cs.fontSize), weight: +cs.fontWeight,
          color: '#' + rgb.map(v => v.toString(16).padStart(2, '0')).join('').toUpperCase(), alpha: op(el), bbox: tight(el), settled, bg: null, ...extra}; };
      const out = [], q = s => [...document.querySelectorAll(s)];
      const lg = q('.logo img')[0]; if (lg) { const b = lg.getBoundingClientRect(), s = b.width / LW;
        out.push({id: 'end:logo', role: 'logo', text: '[logo]', px: (LB[3] - LB[1]) * s, weight: 0, color: '#001E46', alpha: op(lg), settled, bg: null,
          bbox: [b.left + LB[0] * s, b.top + LB[1] * s, b.left + LB[2] * s, b.top + LB[3] * s]}); }
      q('.head').forEach(e => out.push(rec(e, 'end:eyebrow', 'label')));
      q('.col').forEach((c, i) => {
        c.querySelectorAll('.drug').forEach(e => out.push(rec(e, `end:c${i}:name`, 'label')));
        c.querySelectorAll('.start').forEach(e => out.push(rec(e, `end:c${i}:starting`, 'qualifier')));
        c.querySelectorAll('.price').forEach(e => { const sp = [...e.querySelectorAll('span')], big = sp.find(x => !x.className) || sp[1];
          out.push({...rec(big, `end:c${i}:price:amount`, 'price'), text: e.textContent.trim(), bbox: tight(e)}); });
      });
      q('.qual').forEach(e => out.push(rec(e, 'end:qualifier', 'qualifier')));
      q('.ck').forEach((e, i) => out.push(rec(e, `end:check${i}`, 'label')));
      q('.cta').forEach(e => { const r = rec(e, 'end:cta', 'cta'); r.bg = '#0171FD'; out.push(r); });
      q('.url').forEach(e => out.push(rec(e, 'end:url', 'label')));
      q('.disc').forEach(e => out.push(rec(e, 'disclaimer:0', 'fine')));
      return out;
    }, [LB, LW, LH, k === 'final']);
  }
  // background-only plate for contrast measurement (text made transparent; the CTA fill stays)
  await page.evaluate(() => window.pose(9));
  await page.addStyleTag({content: '#card, #card * {color: transparent !important; text-shadow: none !important}'});
  await page.screenshot({path: path.join(dir, 'final_bg.png'), clip: {x: 0, y: 0, width: F.w, height: F.h}});
  writeFileSync(path.join(dir, 'meta.json'), JSON.stringify({vials: {sema, tirz}, build_frames: NB, sub: SUB, frames: meta}));
  console.log(r, 'end card frames:', NB * SUB + 1, sema && tirz ? '(Cycles vials)' : '(PLACEHOLDER vials)');
  await page.close();
}
await browser.close();
