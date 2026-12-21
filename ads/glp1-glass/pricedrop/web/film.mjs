// Frame assembly for the Video 2 animatic. One output frame = the average of K sub-frames spread over a 180-degree
// shutter (motion blur) with Halton sub-pixel jitter (anti-aliasing), each sub-frame = 3D plate + type at that instant.
// Never interpolates across a cut. Deterministic: no clocks, no Math.random, everything is a function of the frame.
import * as S3 from './plates2d.mjs';   // Cycles sprites only (the three.js vials are retired)
import * as T2 from './type2d.mjs';

let CARD = null, CARDM = null, CARDI = {}, WIPL = false;
let TL, R, F, gl3, comp, cg, out, og, acc, overlay = false, logo;
const halton = (i, b) => { let f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = Math.floor(i / b); } return r; };

export async function init(timeline, ratio, opts = {}) {
  TL = timeline; R = ratio; F = TL.formats[R]; overlay = !!opts.overlay;
  gl3 = document.createElement('canvas'); gl3.width = F.w; gl3.height = F.h;
  comp = document.createElement('canvas'); comp.width = F.w; comp.height = F.h; cg = comp.getContext('2d', {willReadFrequently: true});
  out = document.createElement('canvas'); out.width = F.w; out.height = F.h; og = out.getContext('2d', {willReadFrequently: true});
  logo = await new Promise((res, rej) => { const im = new Image(); im.onload = () => res(im); im.onerror = rej; im.src = '/images/logo_myfastrx_official.jpg'; });
  await S3.init(TL, gl3, R, {wip: !!opts.wip}); WIPL = !!opts.wip;
  // the shared end card (pricedrop/endcard_frames.mjs): one image per build-in frame + 'final', with DOM text meta
  CARD = TL.type.elements.find(e => e.kind === 'sharedCard');
  if (CARD) {
    CARDM = await fetch(`/pricedrop/endcard_frames/${R}/meta.json`).then(r => r.ok ? r.json() : null);
    const names = CARDM ? Object.keys(CARDM.frames).concat(['final_bg']) : [];
    await Promise.all(names.map(n => new Promise(res => { const im = new Image(); im.onload = () => { CARDI[n] = im; res(); }; im.onerror = res; im.src = `/pricedrop/endcard_frames/${R}/${n}.png`; })));
    // force a full decode of every card frame now (a first draw of a not-yet-decoded image is not bit-identical)
    await Promise.all(Object.values(CARDI).map(im => im.decode().catch(() => 0)));
    const wc = document.createElement('canvas'); wc.width = F.w; wc.height = F.h; const wg = wc.getContext('2d', {willReadFrequently: true});
    for (const im of Object.values(CARDI)) { wg.drawImage(im, 0, 0); wg.getImageData(0, 0, 1, 1); }
  }
  T2.setup(TL, R, logo);
  acc = new Float32Array(F.w * F.h * 4);
  return {ratio: R, w: F.w, h: F.h};
}

// motion estimate for adaptive sampling: how far does anything move between f-0.5 and f+0.5 (px)?
function motionPx(f) {
  const a = S3.cameraState(Math.max(0, f - 0.5), R), b = S3.cameraState(Math.min(TL.frames - 1, f + 0.5), R);
  let m = Math.hypot(a.sx - b.sx, a.sy - b.sy) + Math.abs(a.y0 - b.y0);
  for (const id of ['sema', 'tirz']) {
    const p = S3.vialScreen(id, Math.max(0, f - 0.5)), q = S3.vialScreen(id, Math.min(TL.frames - 1, f + 0.5));
    m = Math.max(m, Math.hypot(p.x - q.x, p.y - q.y) + Math.abs(p.h - q.h));
  }
  for (const el of TL.type.elements) {     // type speeds (px/frame, peak) by animation kind
    const fast = ['gravity', 'slideR'].includes(el.anim_in) ? 600 : el.anim_in === 'strike' ? 120 : 100;
    if (el.f_in != null && el.f_land != null && f >= el.f_in - 1 && f <= el.f_land + 1) m = Math.max(m, fast);
    if (el.f_out != null && f >= el.f_out - 1 && f <= el.f_gone) m = Math.max(m, 600);
    if (el.kind === 'sharedCard' && f >= el.f_in - 1 && f <= el.f_land + 1) m = Math.max(m, 60);
  }
  return m;
}

function cardName(f) {   // nearest quarter-frame pose of the build-in, then the complete card
  const q = Math.round((f - CARD.f_in) * CARDM.sub); return q < CARDM.build_frames * CARDM.sub ? 'q' + String(Math.max(0, q)).padStart(4, '0') : 'final'; }
// the hold is never frozen: a slow 2 % push-in of the whole card (layout unchanged), starting while the build-in finishes (+0.6 s)
function cardPush(f) { const f0 = CARD.f_in + 18; const p = Math.max(0, Math.min(1, (f - f0) / (TL.frames - 1 - f0))); return 1 + 0.02 * (p * p * (3 - 2 * p) * 0.5 + p * 0.5); }
function layer(f, jx, jy, wantMeta) {
  if (CARD && f >= CARD.f_in) {               // end card: the shared component's own frame, nothing of ours on top
    const cam = S3.cameraState(f, R), n = CARDM ? cardName(f) : null;
    cg.setTransform(1, 0, 0, 1, 0, 0); cg.globalAlpha = 1; cg.globalCompositeOperation = 'source-over';
    if (!n || !CARDI[n]) { cg.fillStyle = '#ff00ff'; cg.fillRect(0, 0, F.w, F.h); return {meta: [{id: 'endcard:missing', role: 'error', text: 'missing end card frame', px: 0, color: '#000000', alpha: 1, bbox: [0, 0, 1, 1], settled: false}], bg: null, cam}; }
    // push anchored at the bottom-centre of the card's disclaimer, so the disclaimer never moves down past its limit
    const dz = (CARDM.frames.final.find(x => x.id === 'disclaimer:0') || {}).bbox;
    const k = cardPush(f), cx = F.w / 2, cy = dz ? dz[3] : F.h / 2;
    cg.fillStyle = '#F7F7F7'; cg.fillRect(0, 0, F.w, F.h);
    cg.save(); cg.translate(cx + jx, cy + jy); cg.scale(k, k); cg.translate(-cx, -cy); cg.drawImage(CARDI[n], 0, 0); cg.restore();
    let bg = null;
    if (wantMeta) { const t = document.createElement('canvas'); t.width = F.w; t.height = F.h; const tg = t.getContext('2d');
      tg.translate(cx, cy); tg.scale(k, k); tg.translate(-cx, -cy);
      tg.drawImage(CARDI.final_bg ?? CARDI[n], 0, 0);   // contrast against the card's text-free plate, never its own glyphs
      bg = tg.getImageData(0, 0, F.w, F.h).data; }
    const sc = b => [cx + (b[0] - cx) * k, cy + (b[1] - cy) * k, cx + (b[2] - cx) * k, cy + (b[3] - cy) * k];
    return {meta: wantMeta ? CARDM.frames[n].map(x => ({...x, px: x.px * k, bbox: sc(x.bbox)})) : null, bg, cam};
  }
  const cam = S3.cameraState(f, R);
  const c3 = S3.render(f, R, jx, jy);
  cg.setTransform(1, 0, 0, 1, 0, 0); cg.globalAlpha = 1; cg.globalCompositeOperation = 'source-over';
  cg.drawImage(c3, 0, 0);

  // ground colour behind the disclaimer, read from the plate's left edge (the backdrop is uniform across x; no vial
  // ever reaches x < 30), so the disclaimer scrim matches the ground exactly
  const DL = TL.type.elements.find(e => e.kind === 'disclaimer').layout[R];
  const col = cg.getImageData(2, Math.max(0, DL.y_top - 40), 1, DL.y_bottom - DL.y_top + 60).data;
  let rr = 0, gg = 0, bb = 0; const nn = col.length / 4;
  for (let i = 0; i < col.length; i += 4) { rr += col[i]; gg += col[i + 1]; bb += col[i + 2]; }
  const ground = [rr / nn, gg / nn, bb / nn].map(Math.round);
  T2.drawScrim(cg, ground);
  let bg = null;
  if (wantMeta) bg = cg.getImageData(0, 0, F.w, F.h).data;
  cg.save(); cg.translate(jx, jy);
  const meta = T2.draw(cg, f, cam, (id, ff) => S3.vialScreen(id, ff), wantMeta, ground);
  cg.restore();
  return {meta, bg, cam};
}

// WCAG contrast of each text run against the plate pixels under its box (worst of the 10th / 90th luminance percentile)
const lin = c => { c /= 255; return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4; };
const lum = (r, g, b) => 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b);
const hexLum = h => lum(parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16));
const ratio = (a, b) => (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
function contrast(meta, bg) {
  for (const m of meta) {
    const tl = hexLum(m.color);
    if (m.bg) { m.contrast = +ratio(tl, hexLum(m.bg)).toFixed(2); continue; }
    const [x0, y0, x1, y1] = m.bbox.map(Math.round), ls = [];
    for (let y = Math.max(0, y0); y < Math.min(F.h, y1); y += 2) for (let x = Math.max(0, x0); x < Math.min(F.w, x1); x += 2) {
      const i = (y * F.w + x) * 4; ls.push(lum(bg[i], bg[i + 1], bg[i + 2]));
    }
    if (!ls.length) { m.contrast = null; continue; }
    ls.sort((a, b) => a - b);
    const p10 = ls[Math.floor(ls.length * 0.1)], p90 = ls[Math.floor(ls.length * 0.9)];
    m.contrast = +Math.min(ratio(tl, p10), ratio(tl, p90)).toFixed(2);
  }
}

let lastMeta = null;
export function renderFrame(fi, opts = {}) {
  // samples per frame from speed: ~1 sample per 2 px of travel within the shutter, 3 minimum (AA), 256 maximum. At 1 per
  // 8 px (cap 32) the whips/tilts drew thin bright edges (the navy shoulder outline) as a ladder of separate copies.
  const mp = motionPx(fi), spp = opts.spp ?? Math.max(opts.sppStill ?? 3, Math.min(opts.sppMax ?? 256, Math.ceil(mp * 0.5 / 2)));
  // shutter: 180 degrees centred on the frame; never reach across a cut (clamp to the side of the cut we're on)
  const cutNext = S3.cutAt(fi + 1), cutHere = S3.cutAt(fi);
  acc.fill(0);
  let meta = null;
  for (let k = 0; k < spp; k++) {
    let off = spp === 1 ? 0 : ((k + 0.5) / spp - 0.5) * 0.5;
    if (cutHere && off < 0) off = -off * 0.5;          // first frame of a shot: no blur from the previous shot
    if (cutNext && off > 0) off = off * 0.5;           // last frame before a cut: stay on this side
    let f = Math.max(0, Math.min(TL.frames - 1 + 0.49, fi + off));
    const jx = spp === 1 ? 0 : halton(k + 1, 2) - 0.5, jy = spp === 1 ? 0 : halton(k + 1, 3) - 0.5;
    const L = layer(f, jx, jy, false);
    const d = cg.getImageData(0, 0, F.w, F.h).data;
    for (let i = 0; i < d.length; i++) acc[i] += d[i];
  }
  // + fine luminance grain (+-2.5 levels, seeded per pixel and frame: deterministic), the same on 3D and type, so the
  // plate reads as photographed rather than rendered
  const img = og.createImageData(F.w, F.h), inv = 1 / spp, seed = (fi + 1) * 0x9E3779B1;
  for (let p = 0, i = 0; p < F.w * F.h; p++, i += 4) {
    let h = Math.imul(p ^ seed, 0x85EBCA6B); h ^= h >>> 13; h = Math.imul(h, 0xC2B2AE35); h ^= h >>> 16;
    const n = ((h >>> 0) / 4294967296 - 0.5) * 5;
    img.data[i] = acc[i] * inv + n; img.data[i + 1] = acc[i + 1] * inv + n; img.data[i + 2] = acc[i + 2] * inv + n; img.data[i + 3] = 255;
  }
  og.putImageData(img, 0, 0);
  if (opts.meta !== false) {      // exact-time pass (no jitter, no blur) for QA measurements
    const L = layer(fi, 0, 0, true);
    contrast(L.meta, L.bg);
    lastMeta = {f: fi, spp, cam: L.cam, items: L.meta, missing_plates: S3.missingPlates(), standin_plates: S3.standinPlates(), wip: WIPL, vials: ['sema', 'tirz'].map(id => ({id, ...S3.vialScreen(id, fi)}))};
  }
  if (overlay) drawOverlay(og, fi);
  if (WIPL) {   // work-in-progress label: never on a delivery render
    og.save(); og.font = '600 30px Geist'; const t = 'WIP: motion vials still rendering', w = og.measureText(t).width;
    og.fillStyle = 'rgba(0,0,0,0.62)'; og.fillRect(F.w - w - 44, F.h - 66, w + 28, 46); og.fillStyle = '#FFD23B'; og.fillText(t, F.w - w - 30, F.h - 32); og.restore();
  }
  return spp;
}
export function meta() { return lastMeta; }
export function canvas() { return out; }

// review overlay: safe box, Meta UI zones, the triple-safe region, beat counter, current VO line and cues
function drawOverlay(g, fi) {
  const S = F.safe;
  g.save();
  g.fillStyle = 'rgba(255,40,40,0.16)';
  g.fillRect(0, 0, F.w, S.y0); g.fillRect(0, S.y1, F.w, F.h - S.y1); g.fillRect(0, S.y0, S.x0, S.y1 - S.y0); g.fillRect(S.x1, S.y0, F.w - S.x1, S.y1 - S.y0);
  g.strokeStyle = '#18c964'; g.lineWidth = 3; g.strokeRect(S.x0, S.y0, S.x1 - S.x0, S.y1 - S.y0);
  const cb = F.content_box; g.setLineDash([10, 8]); g.strokeStyle = '#ffb020'; g.strokeRect(cb.x0, cb.y0, cb.x1 - cb.x0, cb.y1 - cb.y0);
  if (R === '9x16') { const t = TL.triple_safe; g.strokeStyle = '#2aa8ff'; g.strokeRect(t.x0, t.y0, t.x1 - t.x0, t.y1 - t.y0); }
  g.setLineDash([]);
  const fpb = TL.music.frames_per_beat, bar = Math.floor(fi / TL.music.frames_per_bar) + 1, beat = Math.floor((fi % TL.music.frames_per_bar) / fpb) + 1;
  const onBeat = fi % fpb === 0;
  g.fillStyle = 'rgba(0,0,0,0.72)'; g.fillRect(0, 0, F.w, 92);
  g.font = '600 34px Geist'; g.fillStyle = '#fff'; g.textAlign = 'left';
  g.fillText(`f${String(fi).padStart(3, '0')}  ${(fi / TL.fps).toFixed(2)}s  bar ${bar}.${beat}`, 24, 44);
  for (let b = 0; b < 4; b++) { g.fillStyle = b + 1 === beat ? (onBeat ? '#ff3b3b' : '#ffd23b') : '#555'; g.beginPath(); g.arc(720 + b * 44, 32, 14, 0, 7); g.fill(); }
  const shot = TL.shots.find(s => fi >= s.f0 && fi <= s.f1);
  g.font = '500 24px Geist'; g.fillStyle = '#cfd8e6'; g.fillText(`${shot.id} ${shot.name}`.slice(0, 70), 24, 78);
  const vo = TL.vo.find(v => fi >= v.f0 && fi <= v.f1), sfx = TL.sfx.filter(s => Math.abs(s.f - fi) <= 1);
  g.fillStyle = 'rgba(0,0,0,0.72)'; g.fillRect(0, F.h - 96, F.w, 96);
  g.font = '600 30px Geist'; g.fillStyle = '#9fd0ff'; g.fillText(vo ? `VO: ${vo.text}` : 'VO: -', 24, F.h - 56);
  g.font = '500 24px Geist'; g.fillStyle = '#ffd23b'; g.fillText(sfx.length ? 'SFX: ' + sfx.map(s => s.id).join(', ') : '', 24, F.h - 20);
  g.restore();
}
