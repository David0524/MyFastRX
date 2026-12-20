// three.js previz of the vial plate: procedural ISO 8362-1 10R vials (glass, liquid, label, crimp, flip-off cap, stopper)
// in a gradient sweep, lit by a studio environment (strip lights + black flags) and one travelling sweep light.
// Every value that moves comes from timeline.json (baked per frame; sub-frames are linear between frames).
// Units: cm. Camera at the origin looking down -Z, vertical fov and lens shift from timeline.plate.camera.
import * as THREE from 'three';
import {RectAreaLightUniformsLib} from 'three/addons/lights/RectAreaLightUniformsLib.js';

let TL, renderer, scene, camera, vials = {}, backdrop, worldTex = {}, envs = {}, sweepLight, key, fill;
const PLATE = {w: 1080, h: 1920};

export async function init(timeline, canvas, ratio) {
  TL = timeline;
  const F = TL.formats[ratio];
  renderer = new THREE.WebGLRenderer({canvas, antialias: false, preserveDrawingBuffer: true, alpha: false, powerPreference: 'high-performance'});
  renderer.setPixelRatio(1); renderer.setSize(F.w, F.h, false);
  renderer.toneMapping = THREE.NeutralToneMapping; renderer.toneMappingExposure = 1.0;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.transmissionResolutionScale = 1.0;
  RectAreaLightUniformsLib.init();
  scene = new THREE.Scene();
  camera = new THREE.PerspectiveCamera(TL.plate.camera.fov_v_deg, PLATE.w / PLATE.h, 1, 1000);
  camera.position.set(0, 0, 0);

  // environments: bright-field (light room, black flags) and dark-field (black room, white strips)
  const pm = new THREE.PMREMGenerator(renderer);
  envs['bright-field'] = pm.fromScene(studio(false), 0.0).texture;
  envs['dark-field'] = pm.fromScene(studio(true), 0.0).texture;
  pm.dispose();

  // backdrop: a sweep far behind the vials (refraction needs it to exist in the scene)
  for (const [id, w] of Object.entries(TL.worlds)) worldTex[id] = gradientTexture(w);
  backdrop = new THREE.Mesh(new THREE.PlaneGeometry(520, 520), new THREE.MeshBasicMaterial({map: worldTex.light, toneMapped: false}));
  backdrop.position.set(0, 0, -300); scene.add(backdrop);

  key = new THREE.DirectionalLight(0xffffff, 1.6); key.position.set(-30, 60, 40); scene.add(key);
  fill = new THREE.DirectionalLight(0xdfe9ff, 0.5); fill.position.set(40, -10, 30); scene.add(fill);
  sweepLight = new THREE.RectAreaLight(0xffffff, 0, 1.2, 16); scene.add(sweepLight);

  for (const id of ['sema', 'tirz']) { vials[id] = buildVial(TL.vial_model.labels[id]); scene.add(vials[id]); }
  renderer.compile(scene, camera);
}

function studio(dark) {
  const s = new THREE.Scene();
  const room = new THREE.Mesh(new THREE.BoxGeometry(100, 100, 100), new THREE.MeshBasicMaterial({color: dark ? 0x05080f : 0xd9dde4, side: THREE.BackSide}));
  s.add(room);
  const panel = (w, h, c, x, y, z, ry = 0, rx = 0) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({color: c, side: THREE.DoubleSide}));
    m.position.set(x, y, z); m.rotation.set(rx, ry, 0); s.add(m); return m;
  };
  const hot = new THREE.Color(1, 1, 1).multiplyScalar(dark ? 6 : 4);
  // two tall strips behind-side (+-55 deg): the clean vertical "pharma" highlight on each side of the glass
  for (const sgn of [-1, 1]) {
    const a = THREE.MathUtils.degToRad(180 - 55) * sgn, r = 30;
    panel(6, 60, hot, Math.sin(a) * r, 0, Math.cos(a) * r, a);
  }
  panel(30, 30, new THREE.Color(1, 1, 1).multiplyScalar(dark ? 2.5 : 2.2), 0, 45, 5, 0, Math.PI / 2);   // top softbox
  panel(40, 50, new THREE.Color(1, 1, 1).multiplyScalar(dark ? 0.35 : 1.2), -25, 0, 40, -0.6);          // front-left fill card
  if (!dark) for (const sgn of [-1, 1]) panel(18, 80, 0x000000, sgn * 40, 0, 0, sgn * Math.PI / 2);     // black flags: dark glass edges
  return s;
}

function gradientTexture(w) {
  const c = document.createElement('canvas'); c.width = 8; c.height = 1024;
  const g = c.getContext('2d');
  const gr = g.createLinearGradient(0, 0, 0, 1024);
  if (w.bg_split) { gr.addColorStop(0, w.bg_top); gr.addColorStop(w.bg_split, w.bg_top); gr.addColorStop(1, w.bg_bot); }
  else { gr.addColorStop(0, w.bg_top); gr.addColorStop(1, w.bg_bot); }
  g.fillStyle = gr; g.fillRect(0, 0, 8, 1024);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.magFilter = THREE.LinearFilter; return t;
}

// ---------------------------------------------------------------- vial (10R: 24 x 45 mm, 20 mm crimp)
function lathe(pts, seg = 128) { return new THREE.LatheGeometry(pts.map(([r, y]) => new THREE.Vector2(r, y)), seg); }
// seeded PRNG + value-noise canvas (deterministic surface detail: paper fibre, machining marks)
function rng(seed) { return () => { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
function noiseTex(w, h, seed, base, amp, streak = 0) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d'), im = g.createImageData(w, h), r = rng(seed);
  const row = new Float32Array(h).map(() => r());                 // streak: horizontal lines (lathe-turned / brushed metal)
  for (let i = 0; i < w * h; i++) { const y = Math.floor(i / w), v = base + amp * ((r() - 0.5) * (1 - streak) + (row[y] - 0.5) * streak * 2);
    im.data[i * 4] = im.data[i * 4 + 1] = im.data[i * 4 + 2] = Math.max(0, Math.min(255, v)); im.data[i * 4 + 3] = 255; }
  g.putImageData(im, 0, 0);
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; return t;
}
function buildVial(lbl) {
  const g = new THREE.Group(), inner = new THREE.Group(); g.add(inner); inner.position.y = -2.25;
  const R = 1.2, WALL = 0.1;
  // hollow tubular glass: outer profile up to the crown, then the inner wall back down (1.0 mm wall, thicker bore in
  // the neck, 0.9 mm base with a slight push-up) -> real front and back walls, thin bright edges, not a solid "bottle"
  const outer = [[0, 0.03], [0.9, 0.015], [1.08, 0.035], [1.16, 0.085], [1.195, 0.17], [R, 0.3], [R, 2.98], [1.19, 3.1], [1.14, 3.22],
    [1.03, 3.33], [0.9, 3.42], [0.835, 3.5], [0.825, 3.58], [0.83, 3.68], [0.95, 3.72], [1.0, 3.78], [1.0, 4.0]];
  const innerP = [[0.63, 4.0], [0.63, 3.6], [0.66, 3.45], [0.8, 3.33], [1.02, 3.2], [R - WALL, 3.05], [R - WALL, 0.32], [1.08, 0.18],
    [0.95, 0.11], [0, 0.13]];
  const glass = new THREE.Mesh(lathe([...outer, ...innerP], 160), new THREE.MeshPhysicalMaterial({
    color: 0xffffff, metalness: 0, roughness: 0.012, transmission: 1, thickness: 0.12, ior: 1.52,
    attenuationColor: new THREE.Color(0.78, 0.92, 0.9), attenuationDistance: 0.9, specularIntensity: 1, envMapIntensity: 1.35,
    dispersion: 0.08}));
  // bright-field edge lines: in a real studio the glass refracts the black flags at grazing angles; three.js samples
  // transmission in screen space and cannot see off-screen flags, so darken the transmitted light by a Fresnel term
  // (edgeDark = 1 disables it, used in the dark-field world where white strip highlights draw the edges instead)
  glass.material.userData.edge = {value: 0.15};
  glass.material.onBeforeCompile = (sh) => {
    sh.uniforms.uEdgeDark = glass.material.userData.edge;
    sh.fragmentShader = 'uniform float uEdgeDark;\n' + sh.fragmentShader.replace('#include <transmission_fragment>',
      `#include <transmission_fragment>
       float edgeK = pow(1.0 - clamp(abs(dot(normal, normalize(vViewPosition))), 0.0, 1.0), 1.5);
       totalDiffuse *= mix(1.0, uEdgeDark, edgeK);`);
  };
  inner.add(glass);
  // liquid: opaque in the previz so the glass refracts it (three.js cannot stack two transmissive surfaces); a clear
  // fill reads by its slightly denser tone, its dark lensing edges and the meniscus line
  const liquidMat = new THREE.MeshPhysicalMaterial({color: 0xd5e2f2, roughness: 0.06, metalness: 0, clearcoat: 1, clearcoatRoughness: 0.03,
    envMapIntensity: 0.9, sheen: 0.4, sheenColor: new THREE.Color(0.55, 0.62, 0.72), sheenRoughness: 0.25});
  const liquid = new THREE.Mesh(new THREE.CylinderGeometry(1.09, 1.09, 1, 128, 1, false), liquidMat);
  liquid.name = 'liquid'; inner.add(liquid);
  const meniscus = new THREE.Mesh(new THREE.TorusGeometry(1.07, 0.028, 12, 128), new THREE.MeshPhysicalMaterial({color: 0xf4f8ff, roughness: 0.03, envMapIntensity: 1.8}));
  meniscus.rotation.x = Math.PI / 2; meniscus.name = 'meniscus'; inner.add(meniscus);
  // grey bromobutyl stopper seen through the neck bore (what makes the neck read as glass)
  const stopper = new THREE.Mesh(lathe([[0, 3.32], [0.5, 3.32], [0.6, 3.36], [0.63, 3.45], [0.63, 3.95], [0, 3.95]], 96),
    new THREE.MeshPhysicalMaterial({color: 0x4a4e53, roughness: 0.72, sheen: 0.5, sheenColor: new THREE.Color(0.35, 0.36, 0.38), sheenRoughness: 0.6}));
  inner.add(stopper);
  // clear-lacquered aluminium seal: anisotropic (tangent around the axis), turning marks, a crimped skirt that rolls under the flange
  const alu = noiseTex(512, 64, 11, 150, 70, 0.85); alu.repeat.set(1, 1);
  const crimp = new THREE.Mesh(lathe([[0.86, 3.6], [0.98, 3.605], [1.03, 3.625], [1.046, 3.68], [1.046, 4.14], [1.04, 4.185], [1.0, 4.205], [0.82, 4.21]], 160),
    new THREE.MeshPhysicalMaterial({color: 0xc4c7cb, metalness: 1, roughness: 0.55, roughnessMap: alu, anisotropy: 0.5, anisotropyRotation: Math.PI / 2,
      bumpMap: alu, bumpScale: 0.004, envMapIntensity: 1.0}));
  inner.add(crimp);
  // polypropylene flip-off button: matte, soft edge radius, a moulded ring on top, a slightly desaturated colour
  const pp = noiseTex(256, 256, 23, 128, 40);
  const cap = new THREE.Mesh(lathe([[0, 4.488], [0.5, 4.488], [0.56, 4.475], [0.62, 4.475], [0.68, 4.5], [0.95, 4.5], [1.0, 4.49], [1.028, 4.465],
    [1.038, 4.43], [1.038, 4.25], [1.025, 4.215], [0.99, 4.205], [0, 4.205]], 160),
    new THREE.MeshPhysicalMaterial({color: new THREE.Color(lbl.cap).multiplyScalar(0.72), roughness: 0.66, roughnessMap: pp, bumpMap: pp, bumpScale: 0.003, metalness: 0,
      sheen: 0.12, sheenRoughness: 0.6, sheenColor: new THREE.Color(1, 1, 1), envMapIntensity: 0.4}));
  inner.add(cap);
  // label: white with blue accents, 84 % wrap, the clear window at the back; paper fibre in roughness and bump
  const wrapFrac = 0.84, lh = 2.05, lr = R + 0.012, paper = noiseTex(1024, 320, 37, 150, 60);
  const lab = new THREE.Mesh(new THREE.CylinderGeometry(lr, lr, lh, 160, 1, true, -Math.PI * wrapFrac, Math.PI * 2 * wrapFrac),
    (() => { const t = labelTexture(lbl, wrapFrac, lh, lr); return new THREE.MeshPhysicalMaterial({map: t, emissiveMap: t, emissive: 0xffffff, emissiveIntensity: 0.08,
      roughness: 0.62, roughnessMap: paper, bumpMap: paper, bumpScale: 0.002, side: THREE.DoubleSide, envMapIntensity: 0.5, sheen: 0.2, sheenRoughness: 0.8}); })());
  lab.position.y = 0.36 + lh / 2; inner.add(lab);
  g.userData = {liquid, meniscus, liquidMat, glass};
  return g;
}

function labelTexture(lbl, wrapFrac, lh, lr) {
  const W = 2048, H = Math.round(W * lh / (2 * Math.PI * lr * wrapFrac));
  const c = document.createElement('canvas'); c.width = W; c.height = H; const g = c.getContext('2d');
  g.fillStyle = '#F6F6F2'; g.fillRect(0, 0, W, H);                 // coated paper, slightly warm
  g.filter = 'blur(0.6px)';                                          // print edges are never vector-perfect
  const band = Math.round(H * 0.055);
  g.fillStyle = lbl.accent; g.fillRect(0, 0, W, band); g.fillRect(0, H - band, W, band);
  g.fillStyle = lbl.accent; g.globalAlpha = 0.85; g.fillRect(0, band + 12, W, 3); g.fillRect(0, H - band - 15, W, 3); g.globalAlpha = 1;
  const cx = W / 2; g.textAlign = 'center'; g.textBaseline = 'alphabetic';
  // the name spans ~100 degrees of the wrap (as on the client's reference vial), so it reads on a three-quarter turn
  let np = Math.round(H * 0.19); g.font = `900 ${np}px Geist`; g.letterSpacing = '4px';
  const target = W * (100 / (360 * wrapFrac)); np = Math.round(np * target / g.measureText(lbl.name).width);
  g.fillStyle = '#001E46'; g.font = `900 ${np}px Geist`; g.fillText(lbl.name, cx, H * 0.43);
  g.fillStyle = '#0171FD'; g.fillRect(cx - 110, H * 0.5, 220, 6);
  g.fillStyle = '#22324A'; g.font = `500 ${Math.round(H * 0.075)}px Geist`; g.letterSpacing = '1px';
  g.fillText(lbl.line2, cx, H * 0.65);
  // Rx symbol (a drawn R with the crossed leg, since Geist has no U+211E) + "Only"
  const s = Math.round(H * 0.075); g.font = `700 ${s}px Geist`; g.letterSpacing = '0px';
  const wr = g.measureText('R').width, wo = g.measureText(' Only').width, x0 = cx - (wr + wo) / 2, by = H * 0.79;
  g.textAlign = 'left'; g.fillText('R', x0, by); g.fillText(' Only', x0 + wr, by);
  g.strokeStyle = '#22324A'; g.lineWidth = s * 0.11; g.beginPath(); g.moveTo(x0 + wr * 0.62, by - s * 0.05); g.lineTo(x0 + wr * 1.12, by + s * 0.2); g.stroke();
  g.filter = 'none';
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}

// ---------------------------------------------------------------- per-(sub)frame state
const lerp = (a, b, t) => a + (b - a) * t;
function sample(arr, f) {          // arr: per-frame values; f: fractional frame; no interpolation across cuts
  const n = arr.length, i = Math.max(0, Math.min(n - 1, Math.floor(f))), j = Math.min(n - 1, i + 1), t = f - i;
  return [arr[i], arr[j], t];
}
function worldAt(f) { const fi = Math.max(0, Math.min(TL.frames - 1, Math.round(f))); return TL.segments.find(s => fi >= s.f0 && fi <= s.f1).world; }
export function cutAt(fi) {       // true when frame fi starts a new segment or a shift jump (no blur across it)
  return (TL.cuts || []).includes(fi) || TL.segments.some(s => s.f0 === fi) || Math.abs((TL.plate.camera.shift_px.x[fi] ?? 0) - (TL.plate.camera.shift_px.x[fi - 1] ?? 0)) > 900
    || Math.abs((TL.plate.camera.shift_px.y[fi] ?? 0) - (TL.plate.camera.shift_px.y[fi - 1] ?? 0)) > 900;
}
function chan(arr, f, fi) {        // value at fractional f, never interpolating across a cut at fi+1
  const [a, b, t] = sample(arr, f); if (cutAt(Math.floor(f) + 1)) return a; return lerp(a, b, t);
}

export function cameraState(f, ratio) {
  const fi = Math.floor(f), C = TL.plate.camera;
  return {sx: chan(C.shift_px.x, f, fi), sy: chan(C.shift_px.y, f, fi), roll: chan(C.roll_deg, f, fi),
          y0: chan(TL.formats[ratio].window_y0, f, fi)};
}

export function vialScreen(id, f) {   // screen intent of a vial (plate px), used to anchor type
  const fr = TL.vials[id], fi = Math.floor(f), a = fr[Math.max(0, Math.min(TL.frames - 1, fi))];
  const b = fr[Math.min(TL.frames - 1, fi + 1)], t = f - fi;
  if (cutAt(fi + 1)) return {x: a.screen[0], y: a.screen[1], h: a.screen[2], visible: a.visible};
  return {x: lerp(a.screen[0], b.screen[0], t), y: lerp(a.screen[1], b.screen[1], t), h: lerp(a.screen[2], b.screen[2], t), visible: a.visible};
}

export function render(f, ratio, jx = 0, jy = 0) {
  const F = TL.formats[ratio], cam = cameraState(f, ratio), fi = Math.floor(f);
  const wid = worldAt(f), W = TL.worlds[wid];
  backdrop.material.map = worldTex[wid]; scene.environment = envs[W.rig];
  scene.environmentIntensity = W.rig === 'dark-field' ? 1.0 : 0.85;
  key.intensity = W.rig === 'dark-field' ? 1.7 : 1.6; fill.intensity = W.rig === 'dark-field' ? 0.25 : 0.5;
  camera.setViewOffset(PLATE.w, PLATE.h, cam.sx + jx, cam.y0 + cam.sy + jy, F.w, F.h);
  camera.rotation.set(0, 0, THREE.MathUtils.degToRad(cam.roll));
  camera.updateMatrixWorld();
  for (const id of ['sema', 'tirz']) {
    const fr = TL.vials[id], a = fr[Math.max(0, Math.min(TL.frames - 1, fi))], b = fr[Math.min(TL.frames - 1, fi + 1)];
    const t = cutAt(fi + 1) ? 0 : f - fi, v = vials[id];
    v.visible = a.visible;
    v.position.set(lerp(a.pos[0], b.pos[0], t), lerp(a.pos[1], b.pos[1], t), lerp(a.pos[2], b.pos[2], t));
    const d2r = THREE.MathUtils.degToRad;
    v.rotation.order = 'XZY';
    v.rotation.set(d2r(lerp(a.rot_deg[0], b.rot_deg[0], t)), d2r(lerp(a.rot_deg[1], b.rot_deg[1], t)), d2r(lerp(a.rot_deg[2], b.rot_deg[2], t)));
    const fill = lerp(a.fill, b.fill, t), h = 2.82 * fill, {liquid, meniscus, liquidMat} = v.userData;
    liquid.scale.y = h; liquid.position.y = 0.13 + h / 2; meniscus.position.y = 0.13 + h;
    liquidMat.color.set(W.rig === 'dark-field' ? 0x2f4a72 : 0xd2dff0);
    v.userData.glass.material.userData.edge.value = W.rig === 'dark-field' ? 1.0 : 0.15;
  }
  // the travelling sweep light: a tall soft strip passing in front of the target vial(s)
  sweepLight.intensity = 0;
  const sw = TL.light_sweeps.find(s => f >= s.f0 && f <= s.f1);
  if (sw) {
    const p = (f - sw.f0) / (sw.f1 - sw.f0), e = p * p * (3 - 2 * p);
    const tg = sw.targets.map(id => vials[id].position);
    const c = tg.reduce((a, q) => a.add(q.clone()), new THREE.Vector3()).multiplyScalar(1 / tg.length);
    const span = sw.targets.length > 1 ? Math.abs(tg[0].x - tg[1].x) / 2 + 3 : 2.2;
    sweepLight.position.set(c.x + lerp(-span, span, e), c.y + 1, c.z + 9);
    sweepLight.lookAt(c.x + lerp(-span, span, e) * 0.2, c.y, c.z);
    sweepLight.intensity = 22 * Math.sin(Math.PI * p);
  }
  renderer.render(scene, camera);
  return renderer.domElement;
}
