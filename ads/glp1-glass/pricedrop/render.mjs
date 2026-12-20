// Deterministic render harness for the Video 2 animatic (three.js plate + canvas type), frame-accurate:
// headless Chromium renders frame i (t = i / fps, fixed step, no real-time clock) as the average of K jittered
// sub-frames over a 180-degree shutter, posts raw RGBA here, and ffmpeg encodes it. Workers split the frame range.
//
//   node pricedrop/render.mjs --vo gia4|talia1 --ratio 9x16   full animatic (out/<vo>/<ratio>/)
//   node pricedrop/render.mjs --ratio 9x16                 full animatic (video only) -> pricedrop/out/9x16/video.mp4 + meta.json
//   node pricedrop/render.mjs --ratio all --workers 2      all three formats
//   node pricedrop/render.mjs --ratio 9x16 --only 0,45,135  stills -> pricedrop/out/9x16/stills/f0045.png
//   options: --overlay (safe zones + beat counter), --spp N (fixed samples), --draft (1 sample), --from/--to,
//            --determinism (renders 3 frames twice and compares hashes), --tag name (output sub-folder suffix)
import {createRequire} from 'node:module';
import http from 'node:http';
import {readFileSync, existsSync, mkdirSync, writeFileSync, statSync, rmSync} from 'node:fs';
import {spawn, spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import path from 'node:path';
const require = createRequire('/opt/node22/lib/node_modules/');
const {chromium} = require('playwright');

const HERE = path.dirname(new URL(import.meta.url).pathname), ROOT = path.dirname(HERE);
const argv = process.argv.slice(2), flag = k => { const i = argv.indexOf(k); return i >= 0 ? argv[i + 1] : undefined; }, has = k => argv.includes(k);
const VO = flag('--vo') || 'gia4';
const TL = JSON.parse(readFileSync(path.join(HERE, `timeline_${VO}.json`), 'utf8'));
const ratios = (flag('--ratio') || '9x16') === 'all' ? Object.keys(TL.formats) : (flag('--ratio') || '9x16').split(',');
const overlay = has('--overlay'), workers = +(flag('--workers') || 1);
const frameOpts = has('--draft') ? {spp: 1} : flag('--spp') ? {spp: +flag('--spp')} : {};
const wip = has('--wip');
const tag = (flag('--tag') ? '_' + flag('--tag') : '') + (overlay ? '_overlay' : '') + (wip ? '_wip' : '');

const MIME = {'.html': 'text/html', '.mjs': 'text/javascript', '.js': 'text/javascript', '.json': 'application/json', '.png': 'image/png',
  '.jpg': 'image/jpeg', '.woff2': 'font/woff2', '.ttf': 'font/ttf'};
const sinks = new Map();
const server = http.createServer((req, res) => {
  const u = new URL(req.url, 'http://x');
  if (req.method === 'POST' && u.pathname === '/frame') {
    const chunks = []; req.on('data', c => chunks.push(c));
    req.on('end', async () => { await sinks.get(u.searchParams.get('w'))(+u.searchParams.get('i'), Buffer.concat(chunks)); res.end('ok'); });
    return;
  }
  const f = path.join(ROOT, decodeURIComponent(u.pathname));
  if (!f.startsWith(ROOT) || !existsSync(f) || statSync(f).isDirectory()) { res.statusCode = 404; return res.end(); }
  res.setHeader('Content-Type', MIME[path.extname(f)] || 'application/octet-stream'); res.end(readFileSync(f));
});
await new Promise(r => server.listen(0, '127.0.0.1', r));
const port = server.address().port;
const browser = await chromium.launch({args: ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist',
  '--font-render-hinting=none', '--disable-lcd-text', '--force-color-profile=srgb']});

async function openPage(ratio, wid) {
  const page = await browser.newPage({viewport: {width: 600, height: 1000}, deviceScaleFactor: 1});
  const errs = []; page.on('pageerror', e => errs.push(String(e))); page.on('console', m => { if (['error', 'warning'].includes(m.type())) errs.push(m.text()); });
  await page.goto(`http://127.0.0.1:${port}/pricedrop/web/index.html?tl=${VO}&ratio=${ratio}&overlay=${overlay ? 1 : 0}&wip=${wip ? 1 : 0}&w=${wid}`);
  await page.waitForFunction('window.__ready === true', null, {timeout: 300000}).catch(e => { console.error(errs.join('\n')); throw e; });
  await page.evaluate(w => { window.__post = async (i) => { const c = document.querySelector('canvas'); const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
    return (await fetch(`/frame?w=${w}&i=${i}`, {method: 'POST', body: d})).status; }; }, wid);
  return {page, errs};
}

for (const ratio of ratios) {
  const F = TL.formats[ratio], outDir = path.join(HERE, 'out', VO, ratio + tag); mkdirSync(outDir, {recursive: true});
  const only = flag('--only')?.split(',').map(Number);
  if (only || has('--determinism')) {
    const {page, errs} = await openPage(ratio, 's');
    const frames = only || [0, 200, 450];
    const sd = path.join(outDir, 'stills'); mkdirSync(sd, {recursive: true});
    const hashes = {};
    for (const pass of has('--determinism') ? [0, 1] : [0]) {
      for (const i of frames) {
        const t0 = Date.now();
        const spp = await page.evaluate(([i, o]) => window.__frame(i, o), [i, frameOpts]);
        const png = Buffer.from((await page.evaluate(() => window.__png())).split(',')[1], 'base64');
        const h = createHash('sha256').update(png).digest('hex').slice(0, 16);
        (hashes[i] ||= []).push(h);
        if (pass === 0) writeFileSync(path.join(sd, `f${String(i).padStart(4, '0')}.png`), png);
        const mt = await page.evaluate(() => window.__meta());
        if (pass === 0) writeFileSync(path.join(sd, `f${String(i).padStart(4, '0')}.json`), JSON.stringify(mt));
        console.log(`${ratio} still f${i} spp ${spp} ${((Date.now() - t0) / 1000).toFixed(1)}s ${h}`);
      }
    }
    if (has('--determinism')) {
      const ok = Object.values(hashes).every(h => h[0] === h[1]);
      console.log('determinism', ok ? 'PASS' : 'FAIL', JSON.stringify(hashes));
      writeFileSync(path.join(outDir, 'determinism.json'), JSON.stringify({ok, hashes}, null, 1));
      if (!ok) process.exitCode = 1;
    }
    if (errs.length) console.error('page errors:\n' + [...new Set(errs)].join('\n'));
    await page.close();
    continue;
  }
  const from = +(flag('--from') ?? 0), to = +(flag('--to') ?? TL.frames), n = to - from;
  const per = Math.ceil(n / workers), meta = {}, parts = [];
  const t0 = Date.now(); let done = 0;
  await Promise.all(Array.from({length: workers}, async (_, w) => {
    const a = from + w * per, b = Math.min(to, a + per); if (a >= b) return;
    const file = path.join(outDir, `part_${String(a).padStart(4, '0')}.mp4`); parts[w] = file;
    const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', `${F.w}x${F.h}`, '-r', String(TL.fps), '-i', '-',
      '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-c:v', 'libx264', '-preset', 'medium', '-crf', '10', '-pix_fmt', 'yuv444p',
      '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', file], {stdio: ['pipe', 'inherit', 'inherit']});
    sinks.set(String(w), (i, buf) => new Promise(r => { if (buf.length !== F.w * F.h * 4) throw new Error('bad frame ' + i); ff.stdin.write(buf) ? r() : ff.stdin.once('drain', r); }));
    const {page, errs} = await openPage(ratio, w);
    for (let i = a; i < b; i++) {
      await page.evaluate(([i, o]) => window.__frame(i, o), [i, frameOpts]);
      await page.evaluate(i => window.__post(i), i);
      meta[i] = await page.evaluate(() => window.__meta());
      done++;
      if (done % 10 === 0) { const el = (Date.now() - t0) / 1000; process.stdout.write(`\r${ratio}${tag} ${done}/${n} frames ${el.toFixed(0)}s (eta ${(el / done * (n - done)).toFixed(0)}s)   `); }
    }
    ff.stdin.end(); await new Promise(r => ff.on('close', r));
    if (errs.length) console.error(`\npage errors (worker ${w}):\n` + [...new Set(errs)].join('\n'));
    await page.close();
  }));
  const list = path.join(outDir, 'parts.txt');
  writeFileSync(list, parts.filter(Boolean).map(p => `file '${p}'`).join('\n'));
  const vid = path.join(outDir, from === 0 && to === TL.frames ? 'video.mp4' : `video_${from}_${to}.mp4`);
  spawnSync('ffmpeg', ['-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', list, '-c', 'copy', vid], {stdio: 'inherit'});
  for (const p of parts.filter(Boolean)) rmSync(p); rmSync(list);
  writeFileSync(path.join(outDir, from === 0 && to === TL.frames ? 'meta.json' : `meta_${from}_${to}.json`), JSON.stringify(meta));
  console.log(`\n${ratio}: wrote ${vid} in ${((Date.now() - t0) / 1000).toFixed(0)}s`);
}
await browser.close(); server.close();
