// The generator page: photos, text and colours in, mp4 out. Everything runs in the visitor's browser.
import { createScene, DUR, MAX_CARDS } from './scene.js';
import { beat, SR } from './beat.js';

const $ = id => document.getElementById(id), FPS = 30, FONT = '"Noto Sans TC","PingFang TC","Microsoft JhengHei",sans-serif';
const COLOURS = [['#35d0c8', '湖水綠'], ['#ff6b4a', '珊瑚紅'], ['#ffc83d', '鵝黃'], ['#5b8cff', '天藍'], ['#ff7eb6', '粉紅'], ['#9be15d', '嫩綠'], ['#e9e4da', '米白']];
const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const canvas = (w, h) => { const c = document.createElement('canvas'); c.width = Math.max(1, Math.round(w)); c.height = Math.max(1, Math.round(h)); return c; };
const say = (id, text) => { $(id).textContent = text || ''; $(id).hidden = !text; };

// ---------- settings (remembered on this device; photos are not) ----------
const now = new Date(), y0 = now.getFullYear() - (now.getMonth() < 6 ? 1 : 0); // in early January people still recap the year just gone
const S = { year: String(y0), topText: '謝謝', nextYear: String(y0 + 1), nextTopText: '你好', accent: '#35d0c8', bg: 'room', bgX: 50, music: 'beat', start: 0, size: 1080, muted: false };
try { Object.assign(S, JSON.parse(localStorage.getItem('year-recap') || '{}'), { start: 0 }); } catch { /* storage blocked: defaults */ }
if (!/^#[0-9a-f]{6}$/i.test(S.accent)) S.accent = '#35d0c8';
const keep = () => { try { localStorage.setItem('year-recap', JSON.stringify(S)); } catch { /* fine */ } };
const photos = []; // { full: canvas, crop: {ratio, zoom, x, y}, view: canvas, url }
let bgPhoto = null, ownAudio = null;

// ---------- images ----------
async function readImage(file, max) {
  const url = URL.createObjectURL(file);
  try {
    const im = new Image(); im.src = url; await im.decode();
    const k = Math.min(1, max / Math.max(im.naturalWidth, im.naturalHeight)), c = canvas(im.naturalWidth * k, im.naturalHeight * k), g = c.getContext('2d');
    g.imageSmoothingQuality = 'high'; g.fillStyle = '#fff'; g.fillRect(0, 0, c.width, c.height); g.drawImage(im, 0, 0, c.width, c.height); return c;
  } finally { URL.revokeObjectURL(url); }
}
function rect(full, { ratio, zoom, x, y }) { // crop rectangle in pixels of the full image; x, y = its centre, 0–1
  const W = full.width, H = full.height, r = ratio || W / H; let w = Math.min(W, H * r) / zoom, h = w / r;
  return { w, h, x: clamp(x * W - w / 2, 0, W - w), y: clamp(y * H - h / 2, 0, H - h) };
}
function applyCrop(p) {
  const r = rect(p.full, p.crop), k = Math.min(1, 1000 / Math.max(r.w, r.h)), c = canvas(r.w * k, r.h * k), g = c.getContext('2d');
  g.imageSmoothingQuality = 'high'; g.drawImage(p.full, r.x, r.y, r.w, r.h, 0, 0, c.width, c.height); p.view = c;
  const t = canvas(264, 264 * c.height / c.width); t.getContext('2d').drawImage(c, 0, 0, t.width, t.height); p.url = t.toDataURL('image/jpeg', .8);
}
const autoCrop = c => { const a = c.width / c.height; return { ratio: a > 1.6 ? 1.6 : a < .72 ? .72 : 0, zoom: 1, x: .5, y: .5 }; }; // cards are never wider or taller than this
async function addFiles(files) {
  const room = MAX_CARDS - photos.length, all = [...files], list = all.slice(0, room), bad = []; say('fileErr');
  $('drop').firstElementChild.nextElementSibling.textContent = '讀取照片中';
  for (const f of list) try { const full = await readImage(f, 2000), p = { full, crop: autoCrop(full) }; applyCrop(p); photos.push(p); $('count').textContent = `${photos.length}／${MAX_CARDS}`; } catch { bad.push(f.name); }
  $('drop').firstElementChild.nextElementSibling.textContent = '選擇照片';
  const msg = []; if (bad.length) msg.push(`打不開：${bad.join('、')}。請先轉成 JPG 或 PNG${bad.some(n => /hei[cf]$/i.test(n)) ? '，或直接用 iPhone 開這個網頁選照片' : ''}。`);
  if (all.length > room) msg.push(`最多 ${MAX_CARDS} 張，後面 ${all.length - room} 張沒有加入。`);
  say('fileErr', msg.join('')); renderList(); rebuild();
}

// ---------- photo list ----------
const ICON = { left: '<svg viewBox="0 0 24 24"><path d="M15 5l-7 7 7 7"/></svg>', right: '<svg viewBox="0 0 24 24"><path d="M9 5l7 7-7 7"/></svg>', del: '<svg viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18"/></svg>' };
let dragging = -1;
function move(a, b) { if (b < 0 || b >= photos.length || a === b) return; photos.splice(b, 0, photos.splice(a, 1)[0]); renderList(); rebuild(); }
function renderList() {
  $('list').replaceChildren(...photos.map((p, i) => {
    const li = document.createElement('li'); li.draggable = true;
    li.innerHTML = `<img alt="第 ${i + 1} 張照片" src="${p.url}"><b>${i + 1}</b><div class="ops"><button type="button" data-a="left" aria-label="第 ${i + 1} 張往前移" ${i ? '' : 'disabled'}>${ICON.left}</button><button type="button" data-a="crop" aria-label="裁切第 ${i + 1} 張">裁切</button><button type="button" data-a="right" aria-label="第 ${i + 1} 張往後移" ${i < photos.length - 1 ? '' : 'disabled'}>${ICON.right}</button><button type="button" data-a="del" aria-label="移除第 ${i + 1} 張">${ICON.del}</button></div>`;
    li.onclick = e => { const a = e.target.closest('button')?.dataset.a; if (!a) return;
      if (a === 'crop') return openCrop(p);
      if (a === 'del') { photos.splice(i, 1); renderList(); rebuild(); ($('list').children[Math.min(i, photos.length - 1)]?.querySelector('[data-a=del]') || $('files')).focus(); return; }
      const to = i + (a === 'left' ? -1 : 1); move(i, to); const q = $('list').children[to]; (q.querySelector(`[data-a=${a}]:enabled`) || q.querySelector('[data-a=crop]')).focus(); };
    li.ondragstart = e => { dragging = i; li.classList.add('drag'); e.dataTransfer.effectAllowed = 'move'; e.dataTransfer.setData('text/plain', String(i)); };
    li.ondragend = () => { dragging = -1; li.classList.remove('drag'); };
    li.ondragover = e => { if (dragging >= 0) { e.preventDefault(); li.classList.add('to'); } };
    li.ondragleave = () => li.classList.remove('to');
    li.ondrop = e => { if (dragging >= 0) { e.preventDefault(); e.stopPropagation(); move(dragging, i); } };
    return li;
  }));
  $('count').textContent = `${photos.length}／${MAX_CARDS}`; $('clear').hidden = $('orderHint').hidden = !photos.length;
}

// ---------- crop dialog ----------
const RATIOS = [[0, '原本比例'], [.75, '直式'], [1, '方形'], [1.5, '橫式']];
let cur = null, c0 = null;
$('ratios').innerHTML = RATIOS.map(([r, n]) => `<label><input type="radio" name="ratio" id="ratio-${n}" value="${r}"><span>${n}</span></label>`).join('');
function openCrop(p) {
  cur = p; c0 = { ...p.crop }; $('zoom').value = c0.zoom;
  document.querySelectorAll('[name=ratio]').forEach(e => { e.checked = +e.value === c0.ratio; }); $('cropBox').showModal(); drawCrop();
}
function cropFit() { const el = $('crop'), d = Math.min(2, devicePixelRatio || 1), w = el.clientWidth * d, h = el.clientHeight * d; if (el.width !== Math.round(w) || el.height !== Math.round(h)) { el.width = w; el.height = h; } const k = Math.min(w / cur.full.width, h / cur.full.height); return { k, d, ox: (w - cur.full.width * k) / 2, oy: (h - cur.full.height * k) / 2 }; }
function drawCrop() {
  if (!cur) return; const { k, d, ox, oy } = cropFit(), el = $('crop'), g = el.getContext('2d'), r = rect(cur.full, c0);
  g.clearRect(0, 0, el.width, el.height); g.globalAlpha = .35; g.drawImage(cur.full, ox, oy, cur.full.width * k, cur.full.height * k); g.globalAlpha = 1;
  g.drawImage(cur.full, r.x, r.y, r.w, r.h, ox + r.x * k, oy + r.y * k, r.w * k, r.h * k); g.strokeStyle = S.accent; g.lineWidth = 3 * d; g.strokeRect(ox + r.x * k, oy + r.y * k, r.w * k, r.h * k);
}
const pan = (dx, dy) => { const r = rect(cur.full, c0), W = cur.full.width, H = cur.full.height; c0.x = clamp((r.x + r.w / 2 + dx) / W, r.w / 2 / W, 1 - r.w / 2 / W); c0.y = clamp((r.y + r.h / 2 + dy) / H, r.h / 2 / H, 1 - r.h / 2 / H); drawCrop(); };
$('crop').onpointerdown = e => { // tap outside the frame to move it there, then drag
  const el = $('crop'), { k, d, ox, oy } = cropFit(), b = el.getBoundingClientRect(), r = rect(cur.full, c0), px = ((e.clientX - b.left) * d - ox) / k, py = ((e.clientY - b.top) * d - oy) / k;
  if (px < r.x || px > r.x + r.w || py < r.y || py > r.y + r.h) pan(px - r.x - r.w / 2, py - r.y - r.h / 2);
  el.setPointerCapture(e.pointerId); let lx = e.clientX, ly = e.clientY;
  el.onpointermove = m => { pan((m.clientX - lx) * d / k, (m.clientY - ly) * d / k); lx = m.clientX; ly = m.clientY; };
  el.onpointerup = el.onpointercancel = () => { el.onpointermove = null; };
};
$('crop').tabIndex = 0; $('crop').setAttribute('aria-label', '裁切範圍，可用方向鍵移動');
$('crop').onkeydown = e => { const s = cur.full.width * .02, d = { ArrowLeft: [-s, 0], ArrowRight: [s, 0], ArrowUp: [0, -s], ArrowDown: [0, s] }[e.key]; if (d) { e.preventDefault(); pan(...d); } };
$('zoom').oninput = e => { c0.zoom = +e.target.value; drawCrop(); };
$('ratios').onchange = e => { c0.ratio = +e.target.value; drawCrop(); };
$('cropOk').onclick = () => { cur.crop = c0; applyCrop(cur); $('cropBox').close(); renderList(); rebuild(); };
$('cropNo').onclick = () => $('cropBox').close(); $('cropBox').onclose = () => { cur = null; };
addEventListener('resize', drawCrop);

// ---------- scene ----------
function backdrop() { // a plain photo on the far wall: the editing window appears at the chosen centre
  if (S.bg !== 'photo' || !bgPhoto) return null;
  const w = bgPhoto.width, h = bgPhoto.height, f = h * .964, D = 5.3, half = .29 * h, x = w > 2 * half ? half + (w - 2 * half) * S.bgX / 100 : w / 2, y = h / 2, sx = 1.275 / D * f, sy = .705 / D * f;
  return { clean: bgPhoto, layers: [], meta: { size: [w, h], focal: f, wallDepth: D, screen: [[x - sx, y - sy], [x + sx, y - sy], [x + sx, y + sy], [x - sx, y + sy]], ceiling: [[0, -h], [w, -h]], floor: 2 * h, startCentre: x, layers: [], plain: true } };
}
function build(width, renderer) {
  const n = photos.length, cards = n ? Math.max(n, 12) : MAX_CARDS; // a few photos are repeated so the wall is not empty
  return createScene({ cfg: { ...S, year: S.year || ' ', lamp: '#ff9d45', cards, credit: 'AI省工室' }, sources: photos.map(p => [p.view]), bestFirst: true, bg: backdrop(), width, font: FONT, renderer });
}
let preview = null, timer = 0, building = null, stale = false, t = 3.4, playing = false, exporting = false, started = 0;
function rebuild(wait = 250) { back(); clearTimeout(timer); timer = setTimeout(refresh, wait); }
async function refresh() {
  if (building || exporting) { stale = true; return; }
  building = (async () => {
    const old = preview, s = await build(540, old?.renderer); s.frame(3.2, FPS, 1); s.frame(7, FPS, 1); // compile and upload now, not in mid-play
    preview = s; if (old) old.dispose(); else { $('screen').prepend(s.canvas); $('note').hidden = true; } s.frame(t, FPS, 2); $('make').disabled = false;
  })();
  try { await building; } catch (e) { console.error(e); $('note').hidden = false; $('note').textContent = '這個瀏覽器無法顯示 3D 畫面。請用電腦或手機上最新版的 Chrome、Edge 或 Safari 開啟。'; }
  building = null; if (stale) { stale = false; refresh(); }
}

// ---------- sound ----------
let ctx = null, node = null, beatData = null;
const audioCtx = () => ctx ||= new (window.AudioContext || window.webkitAudioContext)();
function track() { // the 9 seconds that go with the video, or null
  if (S.music === 'none' || (S.music === 'own' && !ownAudio)) return null;
  const b = new AudioBuffer({ length: SR * DUR, numberOfChannels: 2, sampleRate: SR });
  if (S.music === 'beat') { beatData ||= beat(DUR); beatData.forEach((d, c) => b.copyToChannel(d, c)); return b; }
  const from = Math.floor(S.start * SR), fade = SR * .4;
  for (let c = 0; c < 2; c++) { const src = ownAudio.getChannelData(Math.min(c, ownAudio.numberOfChannels - 1)).subarray(from, from + SR * DUR), d = b.getChannelData(c), n = src.length; for (let i = 0; i < n; i++) d[i] = src[i] * Math.min(1, (n - i) / fade); }
  return b;
}
function stopSound() { try { node?.stop(); } catch { /* already over */ } node = null; }
function startSound() {
  stopSound(); if (S.muted || !playing) return; const b = track(); if (!b) return; const a = audioCtx(); a.resume();
  node = a.createBufferSource(); node.buffer = b; node.loop = true; node.connect(a.destination); node.start(0, t);
}

// ---------- preview player ----------
function setPlay(on) { playing = on; $('play').textContent = on ? '暫停' : '播放'; if (on) { started = performance.now() - t * 1000; startSound(); requestAnimationFrame(tick); } else stopSound(); }
function show() { $('seek').value = t; if (preview && !building) preview.frame(t, FPS, 2); }
function tick() { if (!playing) return; t = (performance.now() - started) / 1000 % DUR; show(); requestAnimationFrame(tick); }
$('play').onclick = () => setPlay(!playing);
$('seek').oninput = e => { const on = playing; if (on) setPlay(false); t = Math.min(DUR - .01, +e.target.value); show(); };
$('mute').onclick = () => { S.muted = !S.muted; muteText(); keep(); startSound(); };
const muteText = () => { $('mute').textContent = S.muted ? '開聲音' : '靜音'; $('mute').setAttribute('aria-pressed', S.muted); };
document.addEventListener('visibilitychange', () => { if (document.hidden && playing) setPlay(false); });

// ---------- form ----------
const paint = () => { const v = [1, 3, 5].map(i => parseInt(S.accent.slice(i, i + 2), 16) / 255), l = v[0] * .299 + v[1] * .587 + v[2] * .114, r = document.documentElement.style; r.setProperty('--accent', S.accent); r.setProperty('--on', l > .5 ? '#0d1516' : '#fff'); document.querySelectorAll('.bar button').forEach(b => { b.style.color = l > .5 ? '#fff' : '#0d1516'; }); };
const boxes = () => { $('bgBox').hidden = S.bg !== 'photo'; $('musicBox').hidden = S.music !== 'own'; };
$('swatches').innerHTML = COLOURS.map(([c, n], i) => `<label><input type="radio" name="sw" id="sw-${i}" value="${c}" aria-label="${n}"><span style="--c:${c}"></span></label>`).join('');
const swatch = () => document.querySelectorAll('[name=sw]').forEach(e => { e.checked = e.value === S.accent; });
for (const k of ['year', 'topText', 'nextYear', 'nextTopText']) { $(k).value = S[k]; $(k).oninput = e => {
  S[k] = e.target.value.trim();
  if (k === 'year' && /^\d+$/.test(S.year)) { S.nextYear = String(+S.year + 1); $('nextYear').value = S.nextYear; }
  keep(); rebuild(400); }; }
const colour = c => { S.accent = c; $('accent').value = c; swatch(); paint(); keep(); rebuild(200); };
$('accent').value = S.accent; swatch(); paint(); muteText(); boxes();
$('swatches').onchange = e => colour(e.target.value); $('accent').oninput = e => colour(e.target.value);
for (const k of ['bg', 'music', 'size']) document.querySelectorAll(`[name=${k}]`).forEach(e => { e.checked = e.value === String(S[k]); e.onchange = () => { S[k] = k === 'size' ? +e.value : e.value; keep(); boxes(); if (k === 'bg') rebuild(0); if (k === 'music') startSound(); }; });
$('bgX').value = S.bgX; $('bgX').oninput = e => { S.bgX = +e.target.value; keep(); rebuild(120); };
$('files').onchange = async e => { const f = [...e.target.files]; e.target.value = ''; await addFiles(f); };
$('clear').onclick = () => { photos.length = 0; renderList(); rebuild(); $('files').focus(); };
$('bgFile').onchange = async e => { const f = e.target.files[0]; if (!f) return; try { let im = await readImage(f, 2400); if (im.width / im.height < .6) { const c = canvas(im.width, im.width / .6); c.getContext('2d').drawImage(im, 0, (c.height - im.height) / 2); im = c; } bgPhoto = im; $('bgName').textContent = f.name; rebuild(0); } catch { $('bgName').textContent = '打不開這張，請換 JPG 或 PNG'; } };
$('musicFile').onchange = async e => { const f = e.target.files[0]; if (!f) return; $('musicName').textContent = '讀取中';
  try { ownAudio = await new OfflineAudioContext(2, 1, SR).decodeAudioData(await f.arrayBuffer()); S.start = 0; $('start').value = 0; $('startText').textContent = '0'; $('start').max = Math.max(0, Math.floor(ownAudio.duration - DUR)); $('musicName').textContent = f.name; startSound(); } catch { ownAudio = null; $('musicName').textContent = '打不開這個檔案，請換 MP3 或 M4A'; } };
$('start').oninput = e => { S.start = +e.target.value; $('startText').textContent = S.start; }; $('start').onchange = () => startSound();
addEventListener('dragover', e => { if (e.dataTransfer.types.includes('Files')) { e.preventDefault(); $('drop').classList.add('over'); } });
addEventListener('dragleave', () => $('drop').classList.remove('over'));
addEventListener('drop', e => { $('drop').classList.remove('over'); if (e.dataTransfer.files.length && !exporting) { e.preventDefault(); addFiles([...e.dataTransfer.files].filter(f => f.type.startsWith('image/') || /hei[cf]$/i.test(f.name))); } });

// ---------- export ----------
let cancelled = false, result = null;
const breathe = () => new Promise(r => { const c = new MessageChannel(); c.port1.onmessage = () => { c.port1.close(); r(); }; c.port2.postMessage(0); }); // unlike setTimeout, not slowed in background tabs
const lock = on => document.querySelectorAll('.panel section:not(:last-of-type) :is(input,button)').forEach(e => { if (on) { e.dataset.was = e.disabled ? 1 : ''; e.disabled = true; } else { e.disabled = !!e.dataset.was; } });
async function makeVideo() {
  if (building) await building.catch(() => {});
  setPlay(false); clearTimeout(timer); exporting = true; cancelled = false; say('makeErr'); lock(true);
  $('make').hidden = true; $('busy').hidden = false; $('bar').style.visibility = 'hidden'; $('prog').value = 0; $('status').textContent = '準備中'; $('busy').scrollIntoView({ block: 'nearest' });
  let s = null, out = null, wake = null;
  try {
    if (!window.VideoEncoder) throw new Error('NOENC');
    wake = await navigator.wakeLock?.request('screen').catch(() => null);
    const M = await import('./lib/encode.js'), W = S.size, H = Math.round(W * 16 / 9), rate = W === 1080 ? 14e6 : 7e6;
    let codec = null; for (const c of ['avc', 'vp9', 'av1']) if (await M.canEncodeVideo(c, { width: W, height: H, bitrate: rate })) { codec = c; break; }
    if (!codec) throw new Error('NOENC');
    const sound = track(); if (sound && !await M.canEncodeAudio('aac', { numberOfChannels: 2, sampleRate: SR, bitrate: 192e3 })) (await import('./lib/aac.js')).registerAacEncoder();
    s = await build(W); preview.canvas.style.visibility = 'hidden'; $('screen').append(s.canvas);
    out = new M.Output({ format: new M.Mp4OutputFormat({ fastStart: 'in-memory' }), target: new M.BufferTarget() });
    const video = new M.CanvasSource(s.canvas, { codec, bitrate: rate, keyFrameInterval: 2 }), audio = sound && new M.AudioBufferSource({ codec: 'aac', bitrate: 192e3 });
    out.addVideoTrack(video, { frameRate: FPS }); if (audio) out.addAudioTrack(audio);
    await out.start(); if (audio) { await audio.add(sound); audio.close(); }
    const total = DUR * FPS, t0 = performance.now();
    for (let i = 0; i < total; i++) {
      if (cancelled) throw new Error('CANCEL');
      s.frame(i / FPS, FPS); await video.add(i / FPS, 1 / FPS); await breathe();
      const k = (i + 1) / total, left = (performance.now() - t0) / 1000 / k * (1 - k); $('prog').value = k;
      if (i % 5 === 4) $('status').textContent = `${Math.round(k * 100)}%${i > 60 ? `，大約還要 ${left < 90 ? Math.ceil(left) + ' 秒' : Math.ceil(left / 60) + ' 分鐘'}` : ''}`;
    }
    $('status').textContent = '整理檔案中'; await out.finalize();
    finish(new Blob([out.target.buffer], { type: 'video/mp4' }), codec);
  } catch (e) {
    if (out && out.state !== 'finalized') out.cancel().catch(() => {});
    $('make').hidden = false;
    if (e.message === 'NOENC') say('makeErr', '這個瀏覽器不支援製作影片。請更新，或改用最新版的 Chrome、Edge 或 Safari。');
    else if (e.message !== 'CANCEL') { console.error(e); say('makeErr', S.size === 1080 ? '影片沒有做完，可能是記憶體不足。請改選 720×1280 再試一次。' : '影片沒有做完。請關掉其他分頁後再試一次。'); }
  }
  if (s) { s.canvas.remove(); s.dispose(); s.renderer.dispose(); s.renderer.forceContextLoss(); }
  if (preview) preview.canvas.style.visibility = result ? 'hidden' : ''; wake?.release().catch(() => {});
  exporting = false; lock(false); $('busy').hidden = true; if (!result) $('bar').style.visibility = ''; if (stale) { stale = false; refresh(); }
}
function finish(blob, codec) {
  const file = new File([blob], `year-recap-${S.year.replace(/\W/g, '') || 'video'}.mp4`, { type: 'video/mp4' }), v = document.createElement('video');
  result = { file, url: URL.createObjectURL(blob), v }; Object.assign(v, { src: result.url, controls: true, loop: true, playsInline: true }); $('screen').append(v);
  $('doneText').textContent = `影片做好了，${(blob.size / 1048576).toFixed(1)} MB，可以在上面的畫面播放。${codec === 'avc' ? '' : '這個瀏覽器做出的格式較新，部分 App 可能打不開。'}`;
  $('share').hidden = !navigator.canShare?.({ files: [file] }); $('done').hidden = false;
}
$('make').onclick = makeVideo; $('cancel').onclick = () => { cancelled = true; $('status').textContent = '取消中'; };
$('save').onclick = () => { const a = document.createElement('a'); a.href = result.url; a.download = result.file.name; document.body.append(a); a.click(); a.remove(); };
$('share').onclick = () => navigator.share({ files: [result.file] }).catch(() => {});
function back() { if (!result) return; result.v.remove(); URL.revokeObjectURL(result.url); result = null; $('done').hidden = true; $('make').hidden = false; $('bar').style.visibility = ''; if (preview) preview.canvas.style.visibility = ''; }
$('back').onclick = back;
document.querySelector('.panel').addEventListener('input', e => { if (!e.target.closest('dialog')) back(); }); // an edit returns to the live preview
addEventListener('beforeunload', e => { if (exporting || (photos.length && !result)) e.preventDefault(); });
if (!window.VideoEncoder) say('makeErr', '這個瀏覽器可以預覽，但不能製作影片。請改用最新版的 Chrome、Edge 或 Safari。');
refresh();
