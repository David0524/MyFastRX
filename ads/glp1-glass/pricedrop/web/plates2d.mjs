// The vial layer of the Video 2 animatic, built only from Cycles renders (tools/blender/vial.py via
// pricedrop/blender/render_plates.py). Client, Dec 20: no three.js vials, ever. Each vial is a transparent-film sprite
// rendered at a 'home' position on the 1080x1920 plate with its angle locked for the shot; here it is moved, scaled
// and rolled in 2D over a ground gradient that matches the backdrop the glass refracted in Blender.
// Same interface as the old scene3d.mjs: init, render(f, ratio, jx, jy) -> canvas, cameraState, vialScreen, cutAt.
let TL, R, F, cv, g, IMG = {}, META = {}, missing = new Set(), WIP = false, standins = new Set();
const PLATE = {w: 1080, h: 1920};
const lerp = (a, b, t) => a + (b - a) * t;

export async function init(timeline, canvas, ratio, opts = {}) {
  TL = timeline; R = ratio; F = TL.formats[R]; WIP = !!opts.wip;
  cv = canvas; cv.width = F.w; cv.height = F.h; g = cv.getContext('2d', {willReadFrequently: true});
  const loads = [];
  for (const job of TL.plates.filter(j => !j.card)) {
    const m = await fetch(`/pricedrop/plates/${job.id}/meta.json`).then(r => r.ok ? r.json() : null);
    if (!m) { missing.add(job.id + ':meta'); continue; }
    META[job.id] = m;
    for (const fr of job.renders) {
      const key = `${job.id}:${fr}`, src = `/pricedrop/plates/${job.id}/${fr}.png`;
      loads.push(new Promise(res => { const im = new Image(); im.onload = () => { IMG[key] = im; res(); }; im.onerror = () => { missing.add(key); res(); }; im.src = src; }));
    }
  }
  await Promise.all(loads);
  await Promise.all(Object.values(IMG).map(im => im.decode().catch(() => 0)));   // decoded before frame 0: bit-identical draws
  return {missing: [...missing]};
}
export function missingPlates() { return [...missing]; }
export function standinPlates() { return [...standins]; }

const fiOf = f => Math.max(0, Math.min(TL.frames - 1, Math.floor(f)));
function worldAt(f) { const fi = Math.max(0, Math.min(TL.frames - 1, Math.round(f))); return TL.segments.find(s => fi >= s.f0 && fi <= s.f1).world; }
export function cutAt(fi) {
  return (TL.cuts || []).includes(fi) || TL.segments.some(s => s.f0 === fi) ||
    Math.abs((TL.plate.camera.shift_px.x[fi] ?? 0) - (TL.plate.camera.shift_px.x[fi - 1] ?? 0)) > 900 ||
    Math.abs((TL.plate.camera.shift_px.y[fi] ?? 0) - (TL.plate.camera.shift_px.y[fi - 1] ?? 0)) > 900;
}
function chan(arr, f) { const i = fiOf(f), j = Math.min(TL.frames - 1, i + 1); return cutAt(i + 1) ? arr[i] : lerp(arr[i], arr[j], f - i); }
export function cameraState(f, ratio) {
  const C = TL.plate.camera;
  return {sx: chan(C.shift_px.x, f), sy: chan(C.shift_px.y, f), roll: chan(C.roll_deg, f), y0: chan(TL.formats[ratio].window_y0, f)};
}
export function vialScreen(id, f) {
  const fr = TL.vials[id], i = fiOf(f), a = fr[i], b = fr[Math.min(TL.frames - 1, i + 1)], t = cutAt(i + 1) ? 0 : f - i;
  return {x: lerp(a.screen[0], b.screen[0], t), y: lerp(a.screen[1], b.screen[1], t), h: lerp(a.screen[2], b.screen[2], t),
          roll: lerp(a.rot_deg[2], b.rot_deg[2], t), visible: a.visible};
}

function ground(cam) {   // the world's ground, in plate coordinates (matches the Blender backdrop gradient)
  const W = TL.worlds[worldAt(cam.f)], top = -(cam.y0 + cam.sy);
  const gr = g.createLinearGradient(0, top, 0, top + PLATE.h);
  if (W.bg_split) { gr.addColorStop(0, W.bg_top); gr.addColorStop(W.bg_split, W.bg_top); gr.addColorStop(1, W.bg_bot); }
  else { gr.addColorStop(0, W.bg_top); gr.addColorStop(1, W.bg_bot); }
  g.fillStyle = gr; g.fillRect(-50, -50, F.w + 100, F.h + 100);
}

export function render(f, ratio, jx = 0, jy = 0) {
  const cam = {...cameraState(f, ratio), f};
  g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; g.globalCompositeOperation = 'source-over';
  g.translate(jx, jy);
  ground(cam);
  // camera roll about the frame centre, like the type layer
  g.translate(F.w / 2, F.h / 2); g.rotate(cam.roll * Math.PI / 180); g.translate(-F.w / 2, -F.h / 2);
  for (const id of ['sema', 'tirz']) {
    const v = vialScreen(id, f); if (!v.visible) continue;
    const pf = TL.plate_frames[id][fiOf(f)]; if (!pf) continue;
    const job = TL.plates.find(j => j.id === pf.job), m = META[job.id];
    let im = IMG[`${job.id}:${pf.frame}`];
    if (!im && WIP && IMG[`${job.id}:still`]) { im = IMG[`${job.id}:still`]; standins.add(`${job.id}:${pf.frame}`); }   // WIP only: the job's finished still stands in
    if (!m || !im) { missing.add(`${job.id}:${pf.frame}`); continue; }
    const k = v.h / m.home[2];                                    // on-screen height / rendered height (the sprite's own meta)
    const cx = v.x - cam.sx, cy = v.y - cam.y0 - cam.sy;            // vial centre in output px
    g.save(); g.translate(cx, cy); g.rotate(v.roll * Math.PI / 180); g.scale(k, k);
    g.imageSmoothingEnabled = true; g.imageSmoothingQuality = 'high';
    g.drawImage(im, m.crop.x0 - m.home[0], m.crop.y0 - m.home[1], m.crop.w, m.crop.h);
    // "any dose": a fine level line tracking the meniscus while the levels swing (no numbers), in sprite space
    const q = job.seq.find(q => q.name === 'fill' && f >= q.f0 - 4 && f < q.f0 + q.n + 4);
    if (q) {
      const fill = TL.vials[id][fiOf(f)].fill, ppmm = m.home[2] / m.vial_mm;
      const y = -(fill + 0.6 - m.vial_mm / 2) * ppmm * Math.cos(m.elev_deg * Math.PI / 180) + Math.sin(m.elev_deg * Math.PI / 180) * 11.9 * ppmm * 0.5;
      const a = Math.min(1, (f - (q.f0 - 4)) / 4, (q.f0 + q.n + 4 - f) / 4), half = 12.4 * ppmm + 26;
      g.save(); g.globalAlpha = Math.max(0, a); g.strokeStyle = TL.worlds[worldAt(f)].accent; g.lineWidth = 3 / k; g.lineCap = 'round';
      g.beginPath(); g.moveTo(-half, y); g.lineTo(-12.4 * ppmm - 6, y); g.moveTo(12.4 * ppmm + 6, y); g.lineTo(half, y); g.stroke(); g.restore();
    }
    g.restore();
  }
  return cv;
}
