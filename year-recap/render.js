// Page driven by render.mjs: loads config, photos and backdrop from the local server and exposes grab(t, fps).
import { createScene, DUR } from './scene.js';
const json = async u => { const r = await fetch(u); return r.ok ? r.json() : null; };
const loadImg = src => new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => no(new Error('cannot load ' + src)); i.src = src; });
const cfg = await json('/config.json'), media = await json('/media.json'); // media: [{ frames: [url...] }]
const dir = `/backgrounds/${cfg.background}/`, meta = cfg.background && await json(dir + 'bg.json');
const bg = meta && { meta, clean: await loadImg(dir + 'clean.jpg'), layers: await Promise.all(meta.layers.map(l => loadImg(dir + l.file))) };
const sources = await Promise.all(media.map(m => Promise.all(m.frames.map(loadImg))));
const s = await createScene({ cfg, sources, bg, width: +(new URLSearchParams(location.search).get('w') || 1080), font: '"Noto Sans TC Variable"' });
document.body.append(s.canvas);
window.grab = (t, fps) => { s.frame(t, fps); return s.canvas.toDataURL('image/jpeg', .96).slice(23); };
window.DUR = DUR; window.ready = true;
