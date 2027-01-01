import * as THREE from 'three';
import { placeholder } from './placeholders.js';

export const DUR = 9, MAX_CARDS = 24;
// ---------- helpers ----------
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const prog = (t, a, b) => clamp((t - a) / (b - a));
const lerp = (a, b, k) => a + (b - a) * k;
const inOut = k => k * k * k * (k * (k * 6 - 15) + 10);
const outExpo = k => k >= 1 ? 1 : 1 - 2 ** (-10 * k);
const outBack = k => 1 + 2.4 * (k - 1) ** 3 + 1.4 * (k - 1) ** 2;
const canvas2d = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return [c, c.getContext('2d')]; };


/** Builds the whole animation. Used by render.js (command line) and app.js (web page).
 *  cfg      year, topText, nextYear, nextTopText, accent, lamp, cards, credit (optional small line in the corner at the end)
 *  sources  one array of frames (images or canvases) per photo; empty = illustrated stand-ins
 *  bg       optional photo backdrop: { meta, clean, layers: [image] }; otherwise a 3D room
 *  bestFirst hang the first photos where they are seen best, instead of scattering them in order
 *  renderer pass the previous scene's renderer to reuse its canvas */
export async function createScene({ cfg, sources = [], bg = null, width: W = 1080, font: FONT, renderer, bestFirst = false }) {
const H = Math.round(W * 16 / 9), BG = bg && bg.meta;
let seed = 20261; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
await Promise.all([900, 700, 500].map(w => document.fonts.load(`${w} 80px ${FONT}`, `0123456789月 ${cfg.year}${cfg.topText}${cfg.nextYear}${cfg.nextTopText}${cfg.credit || ''}`))).catch(() => {});

// ---------- renderer ----------
renderer ||= new THREE.WebGLRenderer({ preserveDrawingBuffer: true, antialias: false });
renderer.setPixelRatio(1); renderer.setSize(W, H, false); renderer.autoClear = false;
renderer.outputColorSpace = THREE.LinearSRGBColorSpace; // the final shader encodes sRGB itself
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap;
const scene = new THREE.Scene(); scene.background = new THREE.Color('#050608');
const FOV = BG ? 2 * Math.atan(BG.size[1] / 2 / BG.focal) * 180 / Math.PI : 50, TAN = Math.tan(FOV * Math.PI / 360);
const cam = new THREE.PerspectiveCamera(FOV, W / H, .05, 40);

const accent = new THREE.Color(cfg.accent);

// ---------- room ----------
const std = (color, roughness = .8, metalness = 0) => new THREE.MeshStandardMaterial({ color, roughness, metalness });
const box = (w, h, d, m, x, y, z, parent = scene) => { const o = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); o.position.set(x, y, z); o.castShadow = o.receiveShadow = true; parent.add(o); return o; };
if (!BG) {
box(12, 5, .1, std('#6b7076', .95), 0, 2.5, -.05);
box(.1, 5, 9, std('#5a5e64', .95), 2.5, 2.5, 4.4);
const [fc, fg] = canvas2d(1024, 1024);
for (let r = 0; r < 12; r++) for (let x = -(r % 3) * 120; x < 1024; x += 380) { const l = 20 + rnd() * 9; fg.fillStyle = `hsl(24 42% ${l}%)`; fg.fillRect(x, r * 85.4, 378, 84); fg.fillStyle = 'rgba(0,0,0,.12)'; for (let k = 0; k < 5; k++) fg.fillRect(x, r * 85.4 + rnd() * 84, 378, 1.5); }
const floorTex = new THREE.CanvasTexture(fc); floorTex.colorSpace = THREE.SRGBColorSpace; floorTex.wrapS = floorTex.wrapT = THREE.RepeatWrapping; floorTex.repeat.set(4, 3); floorTex.anisotropy = 8;
const floor = new THREE.Mesh(new THREE.PlaneGeometry(12, 9), new THREE.MeshStandardMaterial({ map: floorTex, roughness: .55 }));
floor.rotation.x = -Math.PI / 2; floor.position.z = 4.4; floor.receiveShadow = true; scene.add(floor);
box(2.6, .02, 1.7, std('#8d877c', 1), 0, .01, 1.5);
const slat = std('#6a4229', .7); // wooden slats either side of the monitor
const slats = new THREE.InstancedMesh(new THREE.BoxGeometry(.045, 4.6, .05), slat, 90); let si = 0;
for (let x = -3.6; x < -.62 && si < 60; x += .075) slats.setMatrixAt(si++, new THREE.Matrix4().makeTranslation(x, 2.3, .03));
for (let x = 1.0; x < 2.4 && si < 90; x += .075) slats.setMatrixAt(si++, new THREE.Matrix4().makeTranslation(x, 2.3, .03));
slats.count = si; slats.castShadow = slats.receiveShadow = true; scene.add(slats);
const wood = std('#7a4a2a', .5), black = std('#14151a', .5), white = std('#d8d6d0', .7);
box(2.3, .05, .75, wood, 0, .74, .5); box(.05, .72, .65, black, -1.05, .36, .5); box(.05, .72, .65, black, 1.05, .36, .5);
box(1.2, .06, .22, wood, 0, .84, .24);
for (let k = 0; k < 3; k++) { box(.46, .2, .5, white, .74, .14 + k * .21, .5); box(.12, .015, .02, black, .74, .19 + k * .21, .76); }
box(.44, .02, .15, white, -.05, .775, .7); box(.07, .025, .11, black, .32, .778, .7);
const plant = new THREE.Group(); plant.position.set(-.98, .765, .42); scene.add(plant);
const pot = new THREE.Mesh(new THREE.CylinderGeometry(.075, .055, .13, 24), white); pot.position.y = .065; pot.castShadow = true; plant.add(pot);
for (let k = 0; k < 15; k++) { const leaf = new THREE.Mesh(new THREE.SphereGeometry(.07, 10, 8), std('#3f7a4c', .8)); leaf.scale.set(.35, 1.4, .12); const a = k * 2.4; leaf.position.set(Math.cos(a) * .055, .2 + rnd() * .1, Math.sin(a) * .055); leaf.rotation.set(Math.sin(a) * .7, a, -Math.cos(a) * .7); plant.add(leaf); }
// table lamp
const lampCol = new THREE.Color(cfg.lamp);
const stem = new THREE.Mesh(new THREE.CylinderGeometry(.012, .012, .28, 12), black); stem.position.set(.98, .9, .36); scene.add(stem);
const shade = new THREE.Mesh(new THREE.CylinderGeometry(.07, .12, .15, 32), new THREE.MeshBasicMaterial({ color: lampCol.clone().multiplyScalar(1.7) })); shade.position.set(.98, 1.09, .36); scene.add(shade);
const pl = (c, i, d, x, y, z) => { const l = new THREE.PointLight(c, i, d, 2); l.position.set(x, y, z); scene.add(l); return l; };
pl(lampCol, 1.5, 5, .98, 1.12, .55); pl(accent, 4.2, 5, -.45, 1.45, .17); pl(accent, 2.8, 5, .45, 1.6, .17); pl('#ffb070', 7, 8, -1.9, 2.9, 2.6);
const key = new THREE.SpotLight('#ffe2c4', 60, 12, .62, .9, 2); key.position.set(1.4, 4.4, 4); key.target.position.set(-.1, .7, .4); key.castShadow = true; key.shadow.mapSize.set(1024, 1024); key.shadow.bias = -.0008; key.shadow.autoUpdate = false; key.shadow.needsUpdate = true; /* nothing that casts a shadow moves */ scene.add(key, key.target);
scene.add(new THREE.HemisphereLight('#8fa6c0', '#3a2a20', .75));

}

// ---------- monitor: an editing window with a 9:16 viewer and a timeline ----------
const MON = BG ? { x: 0, y: 1.5, z: .0, w: 2.55, h: 1.41 } : { x: 0, y: 1.42, z: .36, w: 1.5, h: .86 };
const KX = MON.w / 1.5, KY = MON.h / .86, VIEW = { h: .5 * KY, w: .5 * KY * 9 / 16, y: MON.y + .1686 * MON.h }, SCRZ = MON.z + .022;
if (!BG) { const black = std('#14151a', .5); box(MON.w + .03, MON.h + .03, .035, black, MON.x, MON.y, MON.z); box(.06, .25, .05, black, 0, .95, MON.z - .05); box(.34, .015, .2, black, 0, .875, .28); }
const [uc, ug] = canvas2d(1500, 860);
ug.fillStyle = '#1b1c21'; ug.fillRect(0, 0, 1500, 860); ug.fillStyle = '#111216'; ug.fillRect(420, 14, 660, 542); ug.fillRect(14, 590, 1472, 256);
ug.fillStyle = '#26272e'; for (let k = 0; k < 9; k++) { ug.fillRect(1110, 40 + k * 54, 360, 10); ug.fillRect(1110, 58 + k * 54, 220 + (k * 73) % 120, 6); }
for (let k = 0; k < 8; k++) ug.fillRect(30 + (k % 2) * 186, 40 + (k >> 1) * 124, 170, 104);
ug.fillStyle = '#17181d'; for (let k = 0; k < 3; k++) ug.fillRect(24, 604 + k * 80, 1452, 72);
const uiTex = new THREE.CanvasTexture(uc); uiTex.colorSpace = THREE.SRGBColorSpace; uiTex.anisotropy = 8;
const plane = (w, h, tex, x, y, z) => { const o = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ map: tex })); o.position.set(x, y, z); scene.add(o); return o; };
const ui = plane(MON.w, MON.h, uiTex, 0, MON.y, SCRZ - .002);
const [vc, vg] = canvas2d(1080, 1920);
const vTex = new THREE.CanvasTexture(vc); vTex.colorSpace = THREE.SRGBColorSpace; vTex.anisotropy = 8;
const viewer = plane(VIEW.w, VIEW.h, vTex, 0, VIEW.y, SCRZ);

// ---------- photo backdrop ----------
// The photo is projected from its original camera position onto a wall, ceiling and floor; people are cut-out
// planes standing closer. From the start pose it matches the photo exactly, and moving the camera gives real parallax.
const shared = { dim: { value: 0 }, show: { value: 0 } }; let cam0 = null; const layers = [];
if (BG) {
  const [pw, ph] = BG.size, f = BG.focal, D = BG.wallDepth, sc = BG.screen, mx = sc.reduce((a, p) => a + p[0], 0) / 4, my = sc.reduce((a, p) => a + p[1], 0) / 4;
  cam0 = new THREE.Vector3((pw / 2 - mx) / f * D, MON.y - (ph / 2 - my) / f * D, D);
  const at = (px, py, d = D) => new THREE.Vector3(cam0.x + (px - pw / 2) / f * d, cam0.y + (ph / 2 - py) / f * d, D - d);
  const texOf = im => { const t = new THREE.Texture(im); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; t.needsUpdate = true; return t; };
  const VS = 'varying vec3 wp; varying vec2 q; void main(){ vec4 w = modelMatrix * vec4(position, 1.); wp = w.xyz; q = uv; gl_Position = projectionMatrix * viewMatrix * w; }';
  const head = `varying vec3 wp; varying vec2 q; uniform sampler2D map; uniform vec3 cam0, accent; uniform vec2 size, scr; uniform float f, dim, show, blur, fade, lit;
    vec2 puv(){ float d = cam0.z - wp.z; return vec2((wp.x - cam0.x) / d * f / size.x + .5, (wp.y - cam0.y) / d * f / size.y + .5); }
    vec3 night(vec3 c){ float l = dot(c, vec3(.3, .6, .1)); return mix(c, mix(vec3(l), c, .8) * vec3(.13, .155, .2) * (1. - .45 * smoothstep(.6, 1., l)), dim); }`;
  const clean = texOf(bg.clean);
  const mat = (fs, map, extra = {}, u = {}) => new THREE.ShaderMaterial({ vertexShader: VS, fragmentShader: head + fs, side: THREE.DoubleSide, depthWrite: false, depthTest: false, ...extra,
    uniforms: { map: { value: map }, cam0: { value: cam0 }, accent: { value: accent }, size: { value: new THREE.Vector2(pw, ph) }, scr: { value: new THREE.Vector2(MON.w, MON.h) }, f: { value: f }, blur: { value: 0 }, fade: { value: 1 }, lit: { value: 0 }, ...shared, ...u } });
  const quadGeo = (a, b, c, d, n = 1) => { const g = new THREE.PlaneGeometry(1, 1, n, n), p = g.attributes.position, v = g.attributes.uv; // a b = top left/right, c d = bottom right/left
    for (let i = 0; i < p.count; i++) { const x = v.getX(i), y = 1 - v.getY(i), t = a.clone().lerp(b, x).lerp(d.clone().lerp(c, x), y); p.setXYZ(i, t.x, t.y, t.z); } return g; };
  // light spilling from the projection onto the room once the lights go down
  const surf = mat(`void main(){ vec3 c = texture2D(map, puv()).rgb; vec2 e = max(abs(wp.xy - vec2(0., ${MON.y.toFixed(3)})) - scr * .5, 0.); float g = exp(-length(vec3(e, wp.z * .8)) * 1.7);
    gl_FragColor = vec4(night(c) + c * accent * g * dim * .3, 1.); }`, clean);
  const add = (g, m, order) => { const o = new THREE.Mesh(g, m); o.frustumCulled = false; o.renderOrder = order; scene.add(o); return o; };
  const [[ax, ay], [bx, by]] = BG.ceiling, slope = (by - ay) / (bx - ax), cl = at(-600, ay + slope * (-600 - ax)), cr = at(pw + 600, ay + slope * (pw + 600 - ax)), fl = at(-600, BG.floor), fr = at(pw + 600, BG.floor);
  const near = v => v.clone().setZ(D + 1);
  add(quadGeo(cl, cr, fr, fl, 8), surf, 0); add(quadGeo(near(cl), near(cr), cr, cl, 8), surf, 0); add(quadGeo(fl, fr, near(fr), near(fl), 8), surf, 0);
  const slide = BG.plain // a plain photo has no projection screen, so nothing may stand out until the editing window fades in
    ? mat('void main(){ vec3 c = texture2D(map, puv()).rgb; gl_FragColor = vec4((night(c) + c * accent * dim * .3) * (1. - show), 1.); }', clean)
    : mat('void main(){ gl_FragColor = vec4(texture2D(map, puv()).rgb * mix(1., .5, dim) * (1. - show) , 1.); }', clean);
  add(quadGeo(...sc.map(p => at(...p)), 16), slide, 1);
  // the editing window, projected on the same wall: blacks are lifted a little as on a real projector
  ui.material = mat('void main(){ gl_FragColor = vec4(texture2D(map, q).rgb * .95 + .012, show); }', uiTex, { transparent: true }); ui.geometry = quadGeo(...sc.map(p => at(...p)), 16); ui.position.set(0, 0, 0); ui.renderOrder = 2;
  viewer.material.transparent = true; viewer.material.depthTest = false; viewer.renderOrder = 3;
  for (const [li, l] of BG.layers.entries()) {
    const m = mat(`void main(){ vec2 u = puv(); vec4 c = vec4(0.);
      for (int i = 0; i < 12; i++) { float k = sqrt((float(i) + .5) / 12.) * blur, a = float(i) * 2.39996; vec4 s = texture2D(map, u + vec2(cos(a), sin(a) * size.x / size.y) * k); c += vec4(s.rgb * s.a, s.a) / 12.; }
      vec3 n = mix(night(c.rgb), c.rgb, lit * dim) + c.rgb * accent * dim * .035; gl_FragColor = vec4(n, c.a) * fade; }`, texOf(bg.layers[li]), { transparent: true, premultipliedAlpha: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor });
    m.uniforms.lit.value = l.lit || 0;
    const o = add(quadGeo(at(0, 0, l.depth), at(pw, 0, l.depth), at(pw, ph, l.depth), at(0, ph, l.depth)), m, 5); layers.push({ o, m, z: D - l.depth, blur: l.blur });
  }
}

// ---------- camera path ----------
const endDist = VIEW.h / 2 / TAN, ASP = W / H;
let shift = 0; // horizontal lens shift, so the vertical crop can start off-centre without tilting the photo
function camera(t) {
  const a = inOut(prog(t, 0, 5.1)), b = inOut(prog(t, 6.15, 7.75)), c0 = cam0 || { x: .38, y: 1.72, z: 5.1 };
  const pan = BG ? inOut(prog(t, 2.9, 5.15)) : a;
  const z = lerp(c0.z, BG ? 4.55 : 3.45, a), x = lerp(c0.x, 0, pan), y = lerp(c0.y, 1.5, a), ty = BG ? y : lerp(1.62, 1.5, a);
  const d = Math.exp(lerp(Math.log(z - SCRZ), Math.log(endDist), b)), sway = 1 - b;
  const kick = t >= 1 ? Math.exp(-(t - 1) * 9) * .05 : 0;
  const drift = Math.sin(t * .9) * .025 * sway * prog(t, 0, 1);
  cam.position.set(x * sway + drift, lerp(y, VIEW.y, b), SCRZ + d + (BG ? -kick : kick));
  if (BG) { shift = (BG.startCentre - BG.size[0] / 2) / (BG.size[1] / 2 * ASP) * (1 - pan); cam.rotation.set(0, 0, 0); cam.updateProjectionMatrix(); cam.projectionMatrix.elements[8] = shift; cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert(); }
  else cam.lookAt(0, lerp(ty, VIEW.y, b), 0);
  cam.updateMatrixWorld();
  for (const l of layers) { const ld = cam.position.z - l.z; l.o.visible = ld > .12; l.o.renderOrder = 10 - ld; l.m.uniforms.fade.value = prog(ld, .15, .7); l.m.uniforms.blur.value = l.blur * lerp(.0012, .0042, a); }
  if (BG) { shared.dim.value = inOut(prog(t, .8, 1.15)); shared.show.value = viewer.material.opacity = inOut(prog(t, 4.85, 5.2)); }
}
function place([u, v, z, share]) { camera(3.2); const d = cam.position.z - z; return [cam.position.x + (u + shift) * ASP * TAN * d, cam.position.y + v * TAN * d, z, share * 2 * ASP * TAN * d]; }

// ---------- cards ----------
const cardVS = `uniform vec2 size; uniform float pad; varying vec2 p;
void main(){ p = position.xy * (size + 2.*pad); gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 0., 1.); }`;
const cardFS = `uniform sampler2D map; uniform vec2 size, crop; uniform float blur, bar, fade, lodK; uniform vec3 accent; varying vec2 p;
float sd(vec2 q, vec2 b, float r){ vec2 d = abs(q) - b + r; return length(max(d, 0.)) + min(max(d.x, d.y), 0.) - r; }
vec3 pic(vec2 q, float lod){ vec2 uv = clamp(q / size + .5, .002, .998);
  vec3 c = textureLod(map, (uv - .5) * crop + .5, lod).rgb;
  float by = -size.y * .5 + size.y * .045;
  if (q.y < by && uv.x < bar) c = accent * 1.25; else if (q.y < by) c *= .45; return c; }
void main(){ float r = blur + 1e-5, aa = fwidth(p.x) * .75, lod = max(0., log2(r * lodK / 3.));
  vec3 c = vec3(0.); float a = 0.;
  if (blur < aa) { a = 1. - smoothstep(-aa, aa, sd(p, size * .5, .018)); c = textureGrad(map, (clamp(p / size + .5, .002, .998) - .5) * crop + .5, dFdx(p / size * crop), dFdy(p / size * crop)).rgb;
    float by = -size.y * .5 + size.y * .045; if (p.y < by) c = p.x / size.x + .5 < bar ? accent * 1.25 : c * .45; c *= a; }
  else for (int i = 0; i < 40; i++) { float k = (float(i) + .5) / 40.; vec2 q = p + r * sqrt(k) * vec2(cos(float(i) * 2.39996), sin(float(i) * 2.39996));
    float w = 1. - smoothstep(-r * .2 - aa, r * .2 + aa, sd(q, size * .5, .018)); c += pic(q, lod) * w / 40.; a += w / 40.; }
  gl_FragColor = vec4(c * fade, a * fade); }`;
// x, y, z, width — hand-placed so the middle stays clear for the title
const LAYOUT = [
  [-.5, 2.13, .5, .4], [.03, 2.2, .62, .36], [.55, 2.1, .5, .4], [-.26, 2.52, .6, .4], [.3, 2.56, .5, .42], [-.68, 2.62, .8, .36], [.72, 2.55, .75, .34], [0, 2.86, .55, .4],
  [-.42, .52, 1.15, .36], [.05, .4, 1.3, .3], [.46, .55, 1.1, .36], [-.42, 1.98, 1.6, .24], [.4, 2.12, 1.7, .24], [-.02, 2.02, 1.9, .2], [-.44, 1.0, 1.65, .22], [.45, .96, 1.7, .22],
  [.02, .82, 2.0, .2], [-.3, 1.94, 2.35, .16], [.3, 1.06, 2.4, .16], [-.36, 1.5, 2.7, .2], [.38, 1.75, 2.9, .22], [-.32, 2.05, 3.3, .22], [.33, 1.02, 3.45, .22], [-.34, .98, 3.7, .2],
];
// With a photo: [screen x, screen y, z, width as a share of the frame], placed for the camera pose at 3.2 s
const LAYOUT_BG = [
  [-.62, .44, .5, .27], [-.02, .5, .6, .25], [.6, .43, .5, .27], [-.3, .72, .8, .27], [.32, .74, .7, .27], [-.8, .7, 1.1, .24], [.86, .68, 1.0, .24], [.02, .93, .9, .25],
  [-.3, -.37, .6, .22], [.2, -.34, .9, .2], [.64, -.36, .8, .24], [-.55, .95, 1.5, .25], [.6, .96, 1.6, .25], [-.42, .28, 1.5, .16], [.38, .27, 1.6, .16], [.94, .24, 1.4, .2],
  [-.86, .25, 1.7, .18], [.17, .61, 1.9, .15], [.92, -.1, 2.1, .18], [.9, -.44, 1.9, .2], [-.93, .5, 2.6, .2], [.72, -.74, 3.35, .32], [-.2, -1, 3.4, .26], [.84, .52, 3.3, .26],
];
const N = Math.min(LAYOUT.length, Math.max(cfg.cards, 1)), STEP = N % 7 ? 7 : 5, monitorPt = new THREE.Vector3(0, VIEW.y, SCRZ + .02);
if (!sources.length) sources = Array.from({ length: N }, (_, i) => [placeholder(i, N, FONT)]);
// How well each place on the wall of cards is seen: on-screen area that no nearer card covers, less when out of focus.
function placesByVisibility() {
  const at = Array.from({ length: N }, (_, s) => { const [x, y, z, w] = BG ? place(LAYOUT_BG[s]) : LAYOUT[s]; return { s, x, y, z, w, h: w / 1.33, score: 0 }; }), v = new THREE.Vector3();
  for (const t of [2, 2.8, 3.6, 4.4]) {
    camera(t); const fd = cam.position.z - (BG ? .6 : .85);
    const seen = at.map(c => { const d = cam.position.z - c.z; v.set(c.x, c.y, c.z).project(cam); return { c, d, x: v.x * ASP, y: v.y, w: c.w / (2 * TAN * d), h: c.h / (2 * TAN * d) }; }); // w, h are half sizes in clip units
    for (const a of seen) { let n = 0;
      for (let i = 0; i < 64; i++) { const x = a.x + ((i % 8) / 3.5 - 1) * a.w, y = a.y + ((i >> 3) / 3.5 - 1) * a.h;
        if (Math.abs(x) < ASP && Math.abs(y) < 1 && !seen.some(b => b.d < a.d && Math.abs(x - b.x) < b.w && Math.abs(y - b.y) < b.h)) n++; }
      a.c.score += a.w * a.h * (n / 64) ** 2 / (1 + 6 * Math.abs(a.d / fd - 1) ** 1.15 * .25 / a.c.w) ** 2; }
  }
  return at.sort((a, b) => b.score - a.score).map(c => c.s);
}
const best = bestFirst ? placesByVisibility() : null, cards = [];
for (let i = 0; i < N; i++) {
  // step through the cards in an order that scatters neighbouring months across the depth
  const slot = (i * STEP) % N, [x, y, z, w0] = BG ? place(LAYOUT_BG[slot]) : LAYOUT[slot], frames = sources[(best ? best.indexOf(slot) : i) % sources.length], f = frames[0];
  const ar0 = f.width / f.height, ar = clamp(ar0, .72, 1.6), w = w0 * Math.sqrt(ar / 1.33), h = w / ar;
  const tex = new THREE.Texture(f); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 8; tex.needsUpdate = true;
  const m = new THREE.ShaderMaterial({ vertexShader: cardVS, fragmentShader: cardFS, transparent: true, depthWrite: false, depthTest: !BG, premultipliedAlpha: true, side: THREE.DoubleSide,
    blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
    uniforms: { map: { value: tex }, size: { value: new THREE.Vector2(w, h) }, crop: { value: new THREE.Vector2(ar0 > ar ? ar / ar0 : 1, ar0 < ar ? ar0 / ar : 1) }, pad: { value: .02 }, blur: { value: 0 }, bar: { value: 0 }, fade: { value: 1 }, lodK: { value: f.width / w }, accent: { value: accent } } });
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), m); mesh.frustumCulled = false; scene.add(mesh);
  const col = i % 8, row = i / 8 | 0;
  cards.push({ ar0, mesh, m, tex, frames, cur: 0, w, h, home: new THREE.Vector3(x, y, z), in: 1 + rnd() * .35, out: 5 + (i / N) * .55 + rnd() * .12, ph: rnd() * 6.28, spin: rnd() * 2 - 1,
    dock: new THREE.Vector3(-MON.w / 2 + (.115 + col * .181) * KX, MON.y - MON.h / 2 + (.22 - row * .08) * KY, SCRZ + .004 + i * .0002) });
}


const P = new THREE.Vector3(), Q = new THREE.Vector3();
function poseCards(t) {
  for (const c of cards) {
    const k = prog(t, c.in, c.in + .75), o = prog(t, c.out, c.out + .55), e = outExpo(k), oe = o * o * (3 - 2 * o) * lerp(o, 1, .35);
    c.mesh.visible = k > 0; if (!k) continue;
    P.copy(c.home); P.y += Math.sin(t * 1.3 + c.ph) * .018; P.x += Math.cos(t * 1.0 + c.ph) * .012;
    Q.copy(monitorPt).lerp(P, e);
    const arc = Math.sin(oe * Math.PI); Q.lerp(c.dock, oe); Q.x += arc * c.spin * .28; Q.y += arc * .16;
    c.mesh.position.copy(Q);
    const s = lerp(Math.max(.02, outBack(k)), 1, oe), cw = lerp(c.w, .174 * KX, oe), ch = lerp(c.h, .07 * KY, oe), ar = cw / ch; // land as a timeline clip
    c.mesh.scale.setScalar(s);
    c.mesh.rotation.set(arc * c.spin * 1.4, (-Q.x * .16 + Math.sin(t * .8 + c.ph) * .05) * (1 - oe) + arc * 1.8 * c.spin + (1 - e) * c.spin * 1.5, arc * c.spin * .7);
    const u = c.m.uniforms; u.size.value.set(cw, ch); u.crop.value.set(Math.min(1, ar / c.ar0), Math.min(1, c.ar0 / ar));
    const d = Math.max(.05, cam.position.z - Q.z), fd = cam.position.z - (BG ? .6 : .85);
    const blur = Math.min(.045, .042 * Math.abs(d / fd - 1) ** 1.15) * (1 - oe); // circle of confusion, in card units
    u.blur.value = blur / Math.max(s, .2); u.pad.value = u.blur.value * 1.25 + .006;
    u.bar.value = ((t * .22 + c.ph) % 1) * (1 - oe) + oe; u.fade.value = prog(d, .3, .75) * prog(k, 0, .12) + 0;
    if (c.frames.length > 1) { const f = Math.floor(t * 15) % c.frames.length; if (f !== c.cur) { c.cur = f; c.tex.image = c.frames[f]; c.tex.needsUpdate = true; } }
    c.mesh.renderOrder = 10 - d;
  }
}

// ---------- 2D title ----------
const [tc, tg] = canvas2d(W, H), tTex = new THREE.CanvasTexture(tc); tTex.colorSpace = THREE.NoColorSpace; tTex.generateMipmaps = false; tTex.minFilter = THREE.LinearFilter;
const [dc, dg] = canvas2d(W, W >> 1);
const pictureAt = (n) => { const f = sources[((n % sources.length) + sources.length) % sources.length]; return f[0]; };
function cover(g, im, x, y, w, h) { const s = Math.max(w / im.width, h / im.height), sw = w / s, sh = h / s; g.drawImage(im, (im.width - sw) / 2, (im.height - sh) / 2, sw, sh, x, y, w, h); }
const digits = [...cfg.year], SIZE = W * .285; tg.font = `900 ${SIZE}px ${FONT}`;
const adv = digits.map(d => tg.measureText(d).width * .97), total = adv.reduce((a, b) => a + b, 0);
function drawTitle(t) {
  tg.setTransform(1, 0, 0, 1, 0, 0); tg.clearRect(0, 0, W, H);
  const ck = cfg.credit ? prog(t, 6.9, 7.3) * (1 - prog(t, 8.3, 8.65)) : 0; // gone before the last frames blend into the first, so the loop stays clean
  if (ck) { tg.globalAlpha = ck; tg.font = `700 ${W * .034}px ${FONT}`; tg.textAlign = 'right'; tg.textBaseline = 'alphabetic'; tg.fillStyle = '#fff'; tg.shadowColor = 'rgba(0,0,0,.75)'; tg.shadowBlur = W * .012;
    tg.fillText(cfg.credit, W * .95, H * .97); tg.shadowBlur = 0; tg.shadowColor = 'transparent'; tg.globalAlpha = 1; }
  if (t < 1.45 || t > 6.2) return;
  const o = inOut(prog(t, 5.05, 5.75));
  P.set(0, VIEW.y + .1, SCRZ).project(cam);
  const cx = lerp(W / 2, (P.x + 1) / 2 * W, o), cy = lerp(H * .5, (1 - P.y) / 2 * H, o);
  const finalScale = VIEW.w * .86 / (2 * TAN * (cam.position.z - SCRZ)) * H / total;
  tg.translate(cx, cy); tg.scale(lerp(1, finalScale, o), lerp(1, finalScale, o)); tg.textBaseline = 'middle'; tg.textAlign = 'center';
  tg.lineJoin = 'round'; let x = -total / 2; tg.globalAlpha = 1 - prog(t, 5.95, 6.15);
  const alpha = tg.globalAlpha;
  digits.forEach((d, i) => {
    const k = prog(t, 1.5 + i * .07, 1.95 + i * .07), y = (1 - outExpo(k)) * SIZE * .8, mx = x + adv[i] / 2; x += adv[i]; if (!k) return;
    const fill = prog(t, 2 + i * .5, 2.18 + i * .5) * (1 - prog(t, 4.95, 5.05)); // digit turns into a window
    tg.font = `900 ${SIZE}px ${FONT}`; tg.globalAlpha = alpha * prog(k, 0, .3);
    tg.shadowColor = 'rgba(0,0,0,.5)'; tg.shadowBlur = W * .03; tg.fillStyle = '#fff'; tg.fillText(d, mx, y); tg.shadowBlur = 0; tg.shadowColor = 'transparent';
    if (fill > 0) {
      dg.globalCompositeOperation = 'source-over'; dg.clearRect(0, 0, dc.width, dc.height); dg.font = tg.font; dg.textAlign = 'center'; dg.textBaseline = 'middle';
      const hx = dc.width / 2, hy = dc.height / 2, hw = adv[i] * 1.1, hh = SIZE * 1.1; dg.fillStyle = '#fff'; dg.fillText(d, hx, hy);
      dg.globalCompositeOperation = 'source-in'; cover(dg, pictureAt(i * 5 + Math.floor(t / .25)), hx - hw / 2, hy - hh / 2, hw, hh);
      tg.save(); tg.beginPath(); tg.rect(mx - hw, -hh + 2 * hh * (1 - fill), hw * 2, hh * 2); tg.clip(); tg.drawImage(dc, mx - hx, y - hy); tg.restore();
      tg.lineWidth = W * .009; tg.strokeStyle = '#fff'; tg.strokeText(d, mx, y);
    }
  });
  const k = prog(t, 4, 4.4) * (1 - prog(t, 5, 5.15));
  if (k > 0) { tg.globalAlpha = k; tg.font = `900 ${SIZE * .36}px ${FONT}`; tg.fillStyle = '#fff'; tg.shadowColor = 'rgba(0,0,0,.6)'; tg.shadowBlur = W * .02; tg.fillText(cfg.topText, 0, -SIZE * .66 + (1 - outExpo(k)) * 40); tg.shadowBlur = 0; }
  tg.globalAlpha = 1;
}

// ---------- what the monitor's viewer shows ----------
let first = null;
function drawViewer(t) {
  const im = pictureAt(Math.floor(t / .25)); vg.globalAlpha = 1; cover(vg, im, 0, 0, 1080, 1920);
  if (first) { const k = prog(t, 6.05, 6.35); vg.globalAlpha = k; if (k) vg.drawImage(first, 0, 0, 1080, 1920);
    if (BG) { vg.globalAlpha = .5 * k * (1 - inOut(prog(t, 8.1, 8.7))); vg.fillStyle = '#05070c'; vg.fillRect(0, 0, 1080, 1920); } vg.globalAlpha = 1; }
  if (t > 5.9) {
    const k = outExpo(prog(t, 6.3, 6.8)), out = inOut(prog(t, 8.2, 8.7)); vg.textAlign = 'center'; vg.textBaseline = 'middle'; vg.fillStyle = '#fff'; vg.shadowColor = 'rgba(0,0,0,.55)'; vg.shadowBlur = 34;
    vg.globalAlpha = k * (1 - out); const s = lerp(1.25, 1, k), y = -out * 90;
    vg.font = `900 ${308 * s}px ${FONT}`; vg.fillText(cfg.nextYear, 540, 960 + y); vg.font = `900 ${111 * s}px ${FONT}`; vg.fillText(cfg.nextTopText, 540, 757 + y); vg.shadowBlur = 0; vg.globalAlpha = 1;
  }
  vTex.needsUpdate = true;
}

// ---------- post ----------
const RT = (w, h, o = {}) => new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, depthBuffer: false, ...o });
const sceneRT = RT(W, H, { samples: 4, depthBuffer: true }), accRT = RT(W, H), bw = W >> 2, bh = H >> 2, bA = RT(bw, bh), bB = RT(bw, bh);
const quadCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)), qs = new THREE.Scene(); quad.frustumCulled = false; qs.add(quad);
const pass = (fs, uniforms, extra = {}) => new THREE.ShaderMaterial({ vertexShader: 'varying vec2 v; void main(){ v = uv; gl_Position = vec4(position.xy, 0., 1.); }', fragmentShader: 'varying vec2 v;' + fs, uniforms, depthTest: false, depthWrite: false, ...extra });
const U = v => ({ value: v });
const addM = pass('uniform sampler2D a; uniform float k; void main(){ gl_FragColor = vec4(texture2D(a, v).rgb * k, 1.); }', { a: U(sceneRT.texture), k: U(1) }, { blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, transparent: true });
const briM = pass('uniform sampler2D a; void main(){ vec3 c = texture2D(a, v).rgb; float l = max(c.r, max(c.g, c.b)); gl_FragColor = vec4(c * smoothstep(.45, 1.1, l), 1.); }', { a: U(accRT.texture) });
const bluM = pass('uniform sampler2D a; uniform vec2 d; void main(){ vec3 c = vec3(0.); float s = 0.; for (int i = -12; i <= 12; i++) { float w = exp(-float(i * i) / 50.); c += texture2D(a, v + d * float(i)).rgb * w; s += w; } gl_FragColor = vec4(c / s, 1.); }', { a: U(null), d: U(new THREE.Vector2()) });
const finM = pass(`uniform sampler2D a, b, title, f0; uniform float t, mixF, clean, bloom;
vec3 enc(vec3 c){ return mix(c * 12.92, 1.055 * pow(max(c, 1e-5), vec3(1. / 2.4)) - .055, step(.0031308, c)); }
float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
void main(){ vec3 c = texture2D(a, v).rgb + texture2D(b, v).rgb * bloom * (1. - clean);
  vec3 o = max(c - .8, 0.); c = min(c, .8) + mix(.2 * (1. - exp(-o / .2)), min(o, .2), clean);
  vec2 q = v - .5; c *= mix(1. - .75 * dot(q, q), 1., clean); c = enc(c);
  vec4 T = texture2D(title, v); c = mix(c, T.rgb, T.a);
  c = mix(c, texture2D(f0, v).rgb, mixF); c += (h(v * 900. + t) - .5) * .018; gl_FragColor = vec4(c, 1.); }`,
  { a: U(accRT.texture), b: U(bA.texture), title: U(tTex), f0: U(null), t: U(0), mixF: U(0), clean: U(0), bloom: U(.38) });
tTex.premultiplyAlpha = false;
const run = (m, rt, clear = true) => { quad.material = m; renderer.setRenderTarget(rt); if (clear) renderer.clear(); renderer.render(qs, quadCam); };

function frame(t, fps = 30, sub) {
  const fast = (t > .95 && t < 1.8) || (t > 4.95 && t < 7.8), S = !fast ? 1 : sub || (t > 6.3 ? 8 : 12); // motion-blur samples
  camera(t); drawViewer(t); renderer.setRenderTarget(accRT); renderer.setClearColor(0, 1); renderer.clear();
  for (let i = 0; i < S; i++) { const tt = t + (i / S) * .6 / fps; camera(tt); poseCards(tt); renderer.setRenderTarget(sceneRT); renderer.clear(); renderer.render(scene, cam); addM.uniforms.k.value = 1 / S; run(addM, accRT, false); }
  camera(t); drawTitle(t); tTex.needsUpdate = true;
  run(briM, bA); for (const r of [1, 2.2]) { bluM.uniforms.a.value = bA.texture; bluM.uniforms.d.value.set(r / bw, 0); run(bluM, bB); bluM.uniforms.a.value = bB.texture; bluM.uniforms.d.value.set(0, r / bh); run(bluM, bA); }
  finM.uniforms.t.value = t % 1; if (BG) finM.uniforms.bloom.value = lerp(.06, .34, shared.dim.value); finM.uniforms.clean.value = inOut(prog(t, 6.6, 7.7)); finM.uniforms.mixF.value = prog(t, 8.7, 8.9); run(finM, null);
}
// Frame 0 is what the viewer shows at the end, so the video loops without a visible cut.
finM.uniforms.f0.value = tTex; frame(0);
const [f0c, f0g] = canvas2d(W, H); f0g.drawImage(renderer.domElement, 0, 0); first = f0c;
const f0Tex = new THREE.CanvasTexture(f0c); f0Tex.generateMipmaps = false; f0Tex.minFilter = THREE.LinearFilter; finM.uniforms.f0.value = f0Tex;

const textures = new Set([uiTex, vTex, tTex, f0Tex]);
function dispose() { // frees GPU memory but keeps the renderer, which the next scene may reuse
  const mats = new Set([addM, briM, bluM, finM]);
  scene.traverse(o => { o.geometry?.dispose(); if (o.material) mats.add(o.material); if (o.isInstancedMesh || o.isLight) o.dispose?.(); });
  for (const m of mats) { if (m.map) textures.add(m.map); for (const u of Object.values(m.uniforms || {})) if (u.value?.isTexture && !u.value.isRenderTargetTexture) textures.add(u.value); m.dispose(); }
  textures.forEach(x => x.dispose()); quad.geometry.dispose(); [sceneRT, accRT, bA, bB].forEach(x => x.dispose());
}
return { frame, dispose, renderer, canvas: renderer.domElement, width: W, height: H };
}
