// Kinetic type for Video 2, drawn on a 2D canvas over the vial plate at output resolution (HTML/canvas type, never 3D
// text: research/04). Every element, size and frame comes from timeline.json; this file only knows how to draw and move
// them. draw() returns one meta record per visible text run (bbox in output px, size, colour, alpha, settled) for QA.
let TL, R, LOGO;
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const E = {
  outCubic: t => 1 - (1 - t) ** 3, inCubic: t => t ** 3, outQuint: t => 1 - (1 - t) ** 5, outQuad: t => 1 - (1 - t) ** 2,
  inQuad: t => t * t, inOutCubic: t => (t < .5 ? 4 * t ** 3 : 1 - (-2 * t + 2) ** 3 / 2), smooth: t => t * t * (3 - 2 * t),
};
const CAP = 0.71;

export function setup(timeline, ratio, logoImg) { TL = timeline; R = ratio; LOGO = logoImg; }

function worldAt(f) { const fi = Math.max(0, Math.min(TL.frames - 1, Math.round(f))); return TL.worlds[TL.segments.find(s => fi >= s.f0 && fi <= s.f1).world]; }

// ---------------------------------------------------------------- text primitive with bbox capture
let META = null;
function font(px, wt) { return `${wt} ${px}px Geist`; }
function txt(g, s, x, y, o) {   // o: {px, wt, color, align, track(em), alpha, id, role, settled, bg}
  g.save();
  g.font = font(o.px, o.wt); g.letterSpacing = `${(o.track || 0) * o.px}px`; g.textAlign = o.align || 'left'; g.textBaseline = 'alphabetic';
  g.fillStyle = o.color; g.globalAlpha *= (o.alpha ?? 1);
  g.fillText(s, x, y);
  if (META && (o.alpha ?? 1) > 0.02) {
    const m = g.measureText(s), w = m.width;
    const lx = o.align === 'center' ? x - w / 2 : o.align === 'right' ? x - w : x;
    const box = [lx, y - Math.max(m.actualBoundingBoxAscent, o.px * CAP), lx + w, y + m.actualBoundingBoxDescent];
    const T = g.getTransform(), pts = [[box[0], box[1]], [box[2], box[1]], [box[0], box[3]], [box[2], box[3]]].map(([px, py]) => T.transformPoint({x: px, y: py}));
    const xs = pts.map(p => p.x), ys = pts.map(p => p.y);
    META.push({id: o.id, role: o.role, text: s, px: o.px * Math.abs(T.d || 1), weight: o.wt, color: o.color, alpha: g.globalAlpha,
      bbox: [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)].map(v => Math.round(v * 10) / 10),
      settled: !!o.settled, bg: o.bg || null});
  }
  g.restore();
}
function width(g, s, px, wt, track = 0) { g.save(); g.font = font(px, wt); g.letterSpacing = `${track * px}px`; const w = g.measureText(s).width; g.restore(); return w; }

// price: superior "$", Black numerals, "/mo" in Bold accent on the baseline. Returns total width.
// price, styled like the V1 price card (v1ugc/overlay.html .sb): small raised "$" and the number in Geist Bold navy
// (tracking -4.5 %), "/mo" SemiBold in the small-text blue on the baseline
function priceWidth(g, amount, N) { return width(g, '$', N * 0.46, 700) + N * 0.03 + width(g, amount, N, 700, -0.045) + N * 0.045 + width(g, '/mo', N * 0.34, 600); }
function drawPrice(g, x, base, amount, N, ink, accent, meta) {
  const capN = N * CAP;
  let cx = x;
  txt(g, '$', cx, base - capN + N * 0.46 * CAP, {px: N * 0.46, wt: 700, color: ink, ...meta, id: meta.id + ':$'}); cx += width(g, '$', N * 0.46, 700) + N * 0.03;
  txt(g, amount, cx, base, {px: N, wt: 700, color: ink, track: -0.045, ...meta, id: meta.id + ':amount'}); cx += width(g, amount, N, 700, -0.045) + N * 0.045;
  txt(g, '/mo', cx, base, {px: N * 0.34, wt: 600, color: accent, ...meta, id: meta.id + ':unit'});
  return cx + width(g, '/mo', N * 0.34, 600) - x;
}

function checkIcon(g, cx, cy, size, p, fillCol, alpha = 1) {   // filled circle, white check drawn by p in [0,1]
  if (alpha <= 0) return;
  g.save(); g.globalAlpha *= alpha;
  g.fillStyle = fillCol; g.beginPath(); g.arc(cx, cy, size / 2, 0, Math.PI * 2); g.fill();
  if (p > 0) {
    const pts = [[-0.24, 0.02], [-0.07, 0.19], [0.26, -0.17]].map(([a, b]) => [cx + a * size, cy + b * size]);
    const l1 = Math.hypot(pts[1][0] - pts[0][0], pts[1][1] - pts[0][1]), l2 = Math.hypot(pts[2][0] - pts[1][0], pts[2][1] - pts[1][1]);
    let d = p * (l1 + l2);
    g.strokeStyle = '#FFFFFF'; g.lineWidth = size * 0.11; g.lineCap = 'round'; g.lineJoin = 'round';
    g.beginPath(); g.moveTo(...pts[0]);
    if (d <= l1) g.lineTo(pts[0][0] + (pts[1][0] - pts[0][0]) * d / l1, pts[0][1] + (pts[1][1] - pts[0][1]) * d / l1);
    else { g.lineTo(...pts[1]); d -= l1; g.lineTo(pts[1][0] + (pts[2][0] - pts[1][0]) * d / l2, pts[1][1] + (pts[2][1] - pts[1][1]) * d / l2); }
    g.stroke();
  }
  g.restore();
}

// arrival / exit helpers -> {s, dx, dy, a, done}
function oversize(f, f0, f1, s0 = 1.3, dy0 = 0, fade = 2) {   // elements arrive by moving; a 2-frame alpha ramp only
  if (f < f0) return null;
  const p = f1 > f0 ? clamp((f - f0) / (f1 - f0)) : 1, e = E.outCubic(p);
  return {s: 1 + (s0 - 1) * (1 - e), dx: 0, dy: dy0 * (1 - e), a: fade ? clamp((f - f0 + 1) / fade) : 1, done: p >= 1};
}
function exitMove(f, f0, f1, kind, dist = 1500) {
  if (f0 == null || f < f0 || kind === 'none') return {dx: 0, dy: 0};
  const p = clamp((f - f0) / (f1 - f0)), e = E.inCubic(p);
  return kind === 'fall' ? {dx: 0, dy: dist * e} : kind === 'up' ? {dx: 0, dy: -dist * e} : {dx: 0, dy: 0};
}
function scaled(g, ox, oy, s, sy = s) { g.translate(ox, oy); g.scale(s, sy); g.translate(-ox, -oy); }

// ---------------------------------------------------------------- elements
export function draw(g, f, cam, vialScreen, wantMeta, ground) {
  META = wantMeta ? [] : null;
  const W = worldAt(f), F = TL.formats[R];
  const camStill = Math.abs(cam.sx) < 0.5 && Math.abs(cam.sy) < 0.5 && Math.abs(cam.roll) < 0.01;
  const card = TL.type.elements.find(e => e.kind === 'sharedCard'), ownDisc = !card || f < card.f_in;
  // the moving type is drawn on its own layer; while our disclaimer is on screen, a feathered keep-out band over it is
  // cut from that layer, so whips / drops / rises pass BEHIND the fine print and it stays legible on every frame
  const tg = ownDisc ? typeLayer(g) : g;
  tg.save();
  // the type layer rides the camera: lens shift (whips/tilts) and roll; the disclaimer does not
  tg.translate(F.w / 2, F.h / 2); tg.rotate(cam.roll * Math.PI / 180); tg.translate(-F.w / 2, -F.h / 2);
  tg.translate(-cam.sx, -cam.sy);
  for (const el of TL.type.elements) {
    if (el.kind === 'disclaimer' || el.kind === 'sharedCard') continue;
    if (f < el.f_in - 0.001) continue;
    if (el.f_gone != null && f >= el.f_gone) continue;
    tg.save();
    ({glp: drawGlp, word: drawWord, priceBlock: drawPriceBlock, benefit: drawBenefit})[el.kind](tg, el, f, W, cam, camStill, vialScreen);
    tg.restore();
  }
  tg.restore();
  if (ownDisc) {
    const L = TL.type.elements.find(e => e.kind === 'disclaimer').layout[R], y0 = L.y_top - 14, y1 = L.y_bottom + 10, fe = 22;
    const m = tg.createLinearGradient(0, y0 - fe, 0, y1 + fe);
    m.addColorStop(0, 'rgba(0,0,0,0)'); m.addColorStop(fe / (y1 - y0 + 2 * fe), 'rgba(0,0,0,1)');
    m.addColorStop(1 - fe / (y1 - y0 + 2 * fe), 'rgba(0,0,0,1)'); m.addColorStop(1, 'rgba(0,0,0,0)');
    tg.save(); tg.setTransform(1, 0, 0, 1, 0, 0); tg.globalCompositeOperation = 'destination-out'; tg.fillStyle = m;
    tg.fillRect(0, y0 - fe, F.w, y1 - y0 + 2 * fe); tg.restore();
    const tr = g.getTransform(); g.save(); g.setTransform(1, 0, 0, 1, 0, 0); g.drawImage(tg.canvas, 0, 0); g.restore(); g.setTransform(tr);
    drawDisclaimer(g, f, W);   // the shared end card carries its own disclaimer
  }
  const out = META; META = null; return out;
}

let TLC = null;
function typeLayer(g) {   // a cleared full-frame layer with the caller's current transform (sub-pixel jitter)
  const F = TL.formats[R];
  if (!TLC) { TLC = document.createElement('canvas'); TLC.width = F.w; TLC.height = F.h; }
  const t = TLC.getContext('2d'); t.setTransform(1, 0, 0, 1, 0, 0); t.globalAlpha = 1; t.globalCompositeOperation = 'source-over';
  t.clearRect(0, 0, F.w, F.h); t.setTransform(g.getTransform()); return t;
}

function headlineExit(el, f, idx) {   // lines keep falling, bottom line first, half a frame apart; t² like gravity
  if (f < el.f_out) return {dx: 0, dy: 0};
  const st = [3, 2, 1, 0][idx] * 0.5, p = Math.max(0, (f - el.f_out - (1.5 - st)) / (el.f_gone - el.f_out));
  return {dx: 0, dy: 2000 * p * p};
}
function hlPush(g, f) {   // the whole headline stack pushes in slowly (~1.4 % by f34): the hook is never a still frame
  const ys = TL.type.elements.filter(e => e.id && e.id.startsWith('hl_')).map(e => e.layout[R].baseline);
  scaled(g, TL.formats[R].w / 2, (Math.min(...ys) + Math.max(...ys)) / 2, 1 + 0.0004 * Math.min(f, 34));
}
function drawGlp(g, el, f, W, cam, camStill, vialScreen) {
  hlPush(g, f);
  const L = el.layout[R], fa = Math.min(f, 34), v = vialScreen('sema', fa), y0 = TL.formats[R].window_y0[Math.round(fa)];
  const vx = v.x, vy = v.y - y0, vw = v.h * TL.vial_model.body_od_cm / TL.vial_model.height_cm;
  const an = oversize(f, el.f_in, el.f_land, 1.2, 0, 0); if (!an) return;   // hard open: full strength on frame 0
  const ex = headlineExit(el, f, 0);
  g.translate(ex.dx, ex.dy);
  // "GLP-" is laid out against the settled vial, then scaled with the vial about its centre: one word arriving from oversize
  const h1 = TL.vials.sema[el.f_land].screen[2], k = v.h / h1, ar = TL.vial_model.body_od_cm / TL.vial_model.height_cm;
  g.save(); scaled(g, vx, vy, k);
  txt(g, el.text, vx - h1 * ar / 2 - el.gap_px, L.baseline, {px: L.px, wt: 900, color: W.ink, align: 'right', track: -0.01, alpha: an.a,
    id: el.id, role: 'headline', settled: an.done && f < el.f_out && camStill});
  g.restore();
}
function drawWord(g, el, f, W, cam, camStill) {
  hlPush(g, f);
  const L = el.layout[R], idx = ['hl_glp', 'hl_prices', 'hl_just', 'hl_dropped'].indexOf(el.id);
  const ex = headlineExit(el, f, idx);
  g.translate(ex.dx, ex.dy);
  let a = 1, settled = false;
  if (el.anim_in === 'gravity') {
    const p = clamp((f - el.f_in) / (el.f_land - el.f_in)), drop = -(L.baseline + L.px * 0.35);
    if (f < el.f_land) {
      g.translate(0, drop * (1 - p * p));
      scaled(g, L.x, L.baseline, 1, 1 + 0.1 * p);             // stretch as it falls
    } else {
      const q = clamp((f - el.f_land) / 4), k = 1 - E.outQuad(q);
      scaled(g, L.x, L.baseline, 1 + 0.05 * k, 1 - 0.14 * k);  // squash on impact, recover over 8 frames
      settled = q >= 1;
    }
  } else {
    const an = oversize(f, el.f_in, el.f_land, el.f_in === 0 ? 1.2 : 1.35, 0, el.f_in === 0 ? 0 : 2); if (!an) return;   // frame 0 at full strength
    scaled(g, L.x, L.baseline - L.px * CAP / 2, an.s); a = an.a; settled = an.done;
  }
  txt(g, el.text, L.x, L.baseline, {px: L.px, wt: 900, color: W.ink, align: 'center', track: -0.01, alpha: a, id: el.id, role: 'headline',
    settled: settled && f < el.f_out && camStill});
}

function priceStack(g, L) {   // baselines of the price column, vertically centred on L.cy
  const capE = L.eyebrow_px * CAP, capN = L.name_px * CAP, capS = L.starting_px * CAP, capP = L.N * CAP, capQ = L.qual_px * CAP;
  const g1 = L.name_px * 0.36, g2 = L.name_px * 0.62, g3 = L.starting_px * 0.34, g4 = L.qual_px * 0.42, g5 = L.qual_px * 0.5;
  const total = capE + g1 + capN + g2 + capS + g3 + capP + g4 + 2 + g5 + capQ, top = L.cy - total / 2;
  const b = {}; b.eyebrow = top + capE; b.name = b.eyebrow + g1 + capN; b.starting = b.name + g2 + capS; b.price = b.starting + g3 + capP;
  b.rule = b.price + g4; b.qual = b.rule + 2 + g5 + capQ;
  return {b, top, total};
}
function drawPriceBlock(g, el, f, W, cam, camStill) {
  const L = el.layout[R], {b, top, total} = priceStack(g, L);
  let an = el.anim_in === 'oversize' ? oversize(f, el.f_in, el.f_land, 1.22, -150) : {s: 1, dx: 0, dy: 0, a: 1, done: true};
  if (!an) return;
  g.translate(an.dx, an.dy); scaled(g, L.x0, top + total / 2, an.s);
  const settled = an.done && camStill && f < el.f_out;
  const m = {alpha: an.a, role: 'price', settled};
  txt(g, el.eyebrow, L.x0, b.eyebrow, {px: L.eyebrow_px, wt: 700, color: W.accent_small, track: 0.13, ...m, id: el.id + ':eyebrow', role: 'label'});
  txt(g, el.name, L.x0, b.name, {px: L.name_px, wt: 700, color: W.ink, track: -0.01, ...m, id: el.id + ':name', role: 'label'});
  txt(g, el.starting, L.x0, b.starting, {px: L.starting_px, wt: 600, color: W.sub, ...m, id: el.id + ':starting', role: 'qualifier'});
  g.save(); g.globalAlpha *= an.a;
  const pw = drawPrice(g, L.x0 - L.N * 0.02, b.price, el.amount, L.N, W.ink, W.accent_small, {id: el.id + ':price', role: 'price', settled});
  g.fillStyle = W.rule; g.fillRect(L.x0, b.rule, Math.max(pw, width(g, el.qualifier, L.qual_px, 600)), 2);    // thin rule, then the qualifier
  g.restore();
  txt(g, el.qualifier, L.x0, b.qual, {px: L.qual_px, wt: 600, color: W.sub, ...m, id: el.id + ':qualifier', role: 'qualifier'});
}

function drawBenefit(g, el, f, W, cam, camStill) {
  const L = el.layout[R], I = L.icon, B = L.big_px, S = L.small_px;
  const total = I + 0.34 * B + B * CAP + 0.5 * S + S * CAP, top = L.top + (L.bottom - L.top - total) / 2;
  const iconCy = top + I / 2, bigBase = top + I + 0.34 * B + B * CAP, smallBase = bigBase + 0.5 * S + S * CAP;
  const ex = exitMove(f, el.f_out, el.f_gone, el.anim_out, 1100);
  g.translate(ex.dx, ex.dy);
  const exiting = f >= el.f_out;
  let bigA, smallA, bigS = 1, smallS = 1, bigDx = 0, smallDx = 0, iconP, iconS, strike = 0, strikeA = 0;
  if (el.act === 'lock') {
    const an = oversize(f, el.f_in, el.f_land, 1.25, 50); if (!an) return;
    bigA = smallA = an.a; bigS = smallS = an.s; g.translate(0, an.dy);
  } else if (el.act === 'strike') {
    const sm = oversize(f, el.f_in, el.f_in + 4, 1.18, 30); if (!sm) return;
    smallA = sm.a; smallS = sm.s;
    // the words land and hold, THEN the strike is drawn across them (reads as struck out, not a typo), THEN NO stamps
    const no = oversize(f, el.f_land - 3, el.f_land, 1.7);
    bigA = no ? no.a : 0; bigS = no ? no.s : 1;
    strike = clamp((f - (el.f_land - 8)) / 5); strikeA = 1;   // client: the strike stays to the end of the beat
  } else {   // slide
    const p1 = clamp((f - el.f_in) / (el.f_land - el.f_in)), p2 = clamp((f - el.f_in - 3) / (el.f_land - el.f_in));
    if (f < el.f_in) return;
    bigDx = 1150 * (1 - E.outQuint(p1)); smallDx = f < el.f_in + 3 ? 2000 : 1150 * (1 - E.outQuint(p2));
    bigA = 1; smallA = f < el.f_in + 3 ? 0 : 1;
  }
  const ic = oversize(f, el.f_land - 1, el.f_land + 6, 1.6);
  iconP = clamp((f - el.f_land - 1) / 8); iconS = ic ? ic.s : 0;
  if (ic) { g.save(); scaled(g, L.x, iconCy, iconS); checkIcon(g, L.x, iconCy, I, iconP, W.accent, ic.a); g.restore(); }
  const done = f >= el.f_land + (el.act === 'slide' ? 9 : 2);
  const settled = done && !exiting && camStill;
  g.save(); g.translate(bigDx, 0); scaled(g, L.x, bigBase - B * CAP / 2, bigS);
  txt(g, el.big, L.x, bigBase, {px: B, wt: 900, color: el.act === 'strike' ? W.accent : W.ink, align: 'center', track: -0.012, alpha: bigA, id: el.id + ':big', role: 'benefit', settled});
  g.restore();
  g.save(); g.translate(smallDx, 0); scaled(g, L.x, smallBase - S * CAP / 2, smallS);
  txt(g, el.small, L.x, smallBase, {px: S, wt: 700, color: el.act === 'strike' ? W.ink : W.accent_small, align: 'center', alpha: smallA, id: el.id + ':small', role: 'benefit', settled});
  if (strike > 0 && strikeA > 0) {
    const w = width(g, el.small, S, 700), y = smallBase - S * CAP * 0.42;
    g.save(); g.globalAlpha *= strikeA; g.strokeStyle = W.accent; g.lineWidth = S * 0.1; g.lineCap = 'round';
    g.beginPath(); g.moveTo(L.x - w / 2 - 8, y + 4); g.lineTo(L.x - w / 2 - 8 + (w + 16) * E.outCubic(strike), y - 4); g.stroke(); g.restore();
  }
  g.restore();
}

function drawEnd(g, el, f, W, cam, camStill) {
  const L = el.layout[R], Z = L.size, Y = L.y, C = el.copy, st = el.stagger, big = R === '9x16';
  const arrive = (t0, n = 7, s0 = 1.12, dy = 26) => oversize(f, t0, t0 + n, s0, dy);
  const m = (an) => ({alpha: an.a, settled: an.done && camStill});
  // eyebrow
  let an = arrive(st.eyebrow);
  if (an) { g.save(); g.translate(0, an.dy); scaled(g, 540, Y.eyebrow + Z.eyebrow / 2, an.s);
    txt(g, C.eyebrow, 540, Y.eyebrow + Z.eyebrow * CAP, {px: Z.eyebrow, wt: 900, color: W.ink, align: 'center', track: 0.05, ...m(an), id: 'end:eyebrow', role: 'label'}); g.restore(); }
  // price columns (the vials stand to the left of each)
  an = arrive(st.cols, 8, 1.1, 0);
  if (an) {
    L.cols.forEach((col, i) => {
      const cc = C.cols[i];
      const capE = Z.col_eyebrow * CAP, capN = Z.col_name * CAP, capS = Z.col_starting * CAP, capP = Z.N * CAP;
      const g1 = Z.col_name * 0.3, g2 = Z.col_name * 0.5, g3 = Z.col_starting * 0.3;
      const total = capE + g1 + capN + g2 + capS + g3 + capP, top = L.vial_cy - total / 2;
      const bE = top + capE, bN = bE + g1 + capN, bS = bN + g2 + capS, bP = bS + g3 + capP;
      g.save(); scaled(g, col.text_x0, L.vial_cy, an.s);
      const mm = m(an);
      txt(g, cc.eyebrow, col.text_x0, bE, {px: Z.col_eyebrow, wt: 600, color: W.accent_small, track: 0.12, ...mm, id: `end:c${i}:eyebrow`, role: 'label'});
      txt(g, cc.name, col.text_x0, bN, {px: Z.col_name, wt: 700, color: W.ink, track: -0.01, ...mm, id: `end:c${i}:name`, role: 'label'});
      txt(g, C.starting, col.text_x0, bS, {px: Z.col_starting, wt: 600, color: W.ink, ...mm, id: `end:c${i}:starting`, role: 'qualifier'});
      g.save(); g.globalAlpha *= an.a; drawPrice(g, col.text_x0 - Z.N * 0.02, bP, cc.amount, Z.N, W.ink, W.accent, {id: `end:c${i}:price`, role: 'price', settled: mm.settled}); g.restore();
      g.restore();
    });
  }
  an = arrive(st.qual);
  if (an) { g.save(); g.translate(0, an.dy); scaled(g, 540, Y.qual + Z.qual / 2, an.s);
    txt(g, C.qualifier, 540, Y.qual + Z.qual * CAP, {px: Z.qual, wt: 600, color: W.ink, align: 'center', ...m(an), id: 'end:qualifier', role: 'qualifier'}); g.restore(); }
  // checks: a left-aligned block, centred as a whole
  const ws = C.checks.map(s => width(g, s, Z.check, 600)), icon = Z.check * 1.0, gap = Z.check * 0.45;
  const bw = Math.max(...ws) + icon + gap, bx = 540 - bw / 2;
  C.checks.forEach((s, i) => {
    const t0 = st.checks[i]; if (f < t0) return;
    const p = clamp((f - t0) / 7), e = E.outCubic(p), rowCy = Y.checks + Z.row * (i + 0.5);
    g.save(); g.translate(-40 * (1 - e), 0);
    checkIcon(g, bx + icon / 2, rowCy, icon, clamp((f - t0 - 1) / 7), W.accent, clamp((f - t0 + 1) / 3));
    txt(g, s, bx + icon + gap, rowCy + Z.check * CAP / 2, {px: Z.check, wt: 600, color: W.ink, alpha: clamp((f - t0 + 1) / 3), settled: p >= 1 && camStill, id: `end:check${i}`, role: 'label'});
    g.restore();
  });
  // CTA button (+ URL beside it in 4:5 / 1:1)
  an = arrive(st.cta, 7, 1.3, 0);
  if (an) {
    const tw = width(g, C.cta, Z.cta, 900, 0.04), padX = Z.cta * 1.15, bwid = tw + padX * 2, bh = Z.cta_h;
    const urlW = big ? 0 : width(g, C.url, Z.url, 700), rowW = big ? bwid : bwid + 30 + urlW;
    const bx0 = 540 - rowW / 2, by0 = Y.cta;
    const pulse = f >= st.pulse[0] && f <= st.pulse[1] ? 1 + 0.045 * Math.sin(Math.PI * (f - st.pulse[0]) / (st.pulse[1] - st.pulse[0])) : 1;
    g.save(); scaled(g, bx0 + bwid / 2, by0 + bh / 2, an.s * pulse); g.globalAlpha *= an.a;
    g.fillStyle = W.accent; g.beginPath(); g.roundRect(bx0, by0, bwid, bh, bh / 2); g.fill();
    txt(g, C.cta, bx0 + bwid / 2, by0 + bh / 2 + Z.cta * CAP / 2, {px: Z.cta, wt: 900, color: '#FFFFFF', align: 'center', track: 0.04,
      settled: an.done && camStill && pulse === 1, id: 'end:cta', role: 'cta', bg: W.accent});
    g.restore();
    if (!big) {
      const au = arrive(st.url);
      if (au) txt(g, C.url, bx0 + bwid + 30, by0 + bh / 2 + Z.url * CAP / 2, {px: Z.url, wt: 700, color: W.ink, ...m(au), id: 'end:url', role: 'label'});
    }
  }
  if (big) { const au = arrive(st.url); if (au) { g.save(); g.translate(0, au.dy); scaled(g, 540, Y.url + Z.url / 2, au.s);
    txt(g, C.url, 540, Y.url + Z.url * CAP, {px: Z.url, wt: 700, color: W.ink, align: 'center', ...m(au), id: 'end:url', role: 'label'}); g.restore(); } }
  // official logo: the whole JPG, unmodified; 'darken' makes its #F7F7F7 ground identical to the end-card ground
  if (f >= st.logo[0] && LOGO) {
    const p = clamp((f - st.logo[0]) / (st.logo[1] - st.logo[0])), e = E.outCubic(p), s = 1 + 1.4 * (1 - e), lg = L.logo;
    const ccx = lg.content_x + lg.content_w / 2, ccy = lg.content_y + lg.content_h / 2;
    g.save(); g.globalCompositeOperation = 'darken'; g.globalAlpha *= clamp((f - st.logo[0] + 1) / 3);
    scaled(g, ccx, ccy, s); g.drawImage(LOGO, lg.img_x, lg.img_y, lg.img_w, lg.img_h); g.restore();
    if (META) META.push({id: 'end:logo', role: 'logo', text: '[logo]', px: lg.content_h, weight: 0, color: '#001E46', alpha: 1,
      bbox: [ccx - lg.content_w * s / 2, ccy - lg.content_h * s / 2, ccx + lg.content_w * s / 2, ccy + lg.content_h * s / 2], settled: p >= 1 && camStill, bg: null});
  }
}

function drawDisclaimer(g, f, W) {
  const el = TL.type.elements.find(e => e.kind === 'disclaimer'), L = el.layout[R];
  L.lines.forEach((s, i) => {
    txt(g, s, L.x, L.y_top + i * L.lh + L.px * 0.78, {px: L.px, wt: 500, color: W.fine, align: 'center', id: 'disclaimer:' + i, role: 'fine', settled: true});
  });
}

// drawn onto the plate before the type (and before QA reads the pixels under the text)
export function drawScrim(g, ground) {
  const L = TL.type.elements.find(e => e.kind === 'disclaimer').layout[R];
  // a feathered scrim of the world's own ground colour: invisible on a still frame, but it keeps the fine print at full
  // contrast when a vial passes behind it (tilts and whips)
  const F = TL.formats[R], y0 = L.y_top - 14, y1 = L.y_bottom + 10, sc = g.createLinearGradient(0, y0 - 24, 0, y1 + 24);
  const c = ground || [220, 230, 244], rgba = a => `rgba(${c[0]},${c[1]},${c[2]},${a})`;
  sc.addColorStop(0, rgba(0)); sc.addColorStop(24 / (y1 - y0 + 48), rgba(0.82)); sc.addColorStop(1 - 24 / (y1 - y0 + 48), rgba(0.82)); sc.addColorStop(1, rgba(0));
  g.save(); g.fillStyle = sc; g.fillRect(F.safe.x0 - 30, y0 - 24, F.safe.x1 - F.safe.x0 + 60, y1 - y0 + 48); g.restore();
}
