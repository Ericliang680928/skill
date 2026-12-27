/* Drop-in visual editor. Install with scripts/add_editor.js; do not paste by hand.
 * The untouched page source is embedded as JSON (#pe-source). Every edit is applied to the live
 * page AND to that source, and export serialises the source, so state left behind by GSAP,
 * ECharts etc. never leaks into the exported file. */
(() => {
  'use strict';
  const ID = 'data-pe-id', ANIM = 'data-pe-anim', ORIG = 'data-pe-orig';
  const root = document.documentElement;
  const viewOnly = root.hasAttribute('data-pe-view');
  const reduce = matchMedia('(prefers-reduced-motion: reduce)');
  let model, host, ui, box, editing = false, sel = null, textEl = null, drag = null;
  let undo = [], redo = [], saved = 0, nextId = 0;

  const live = id => [...document.querySelectorAll(`[${ID}="${id}"]`)];
  const src = id => model.querySelector(`[${ID}="${id}"]`);
  const both = id => [...live(id), src(id)].filter(Boolean);
  const idOf = el => el.getAttribute(ID);
  const emit = (name, detail) => document.dispatchEvent(new CustomEvent(name, { detail }));

  /* ---------- entrance animations added through the editor ---------- */
  const FRAMES = {
    fade: { opacity: 0 },
    up: { opacity: 0, translate: '0 48px' },
    left: { opacity: 0, translate: '64px 0' },
    zoom: { opacity: 0, scale: '.86' },
  };
  let running = new Map(), io;
  function armAnimations() {
    stopAnimations();
    if (reduce.matches) return;
    io = new IntersectionObserver(entries => entries.forEach(e => {
      if (!e.isIntersecting) return;
      io.unobserve(e.target);
      running.get(e.target)?.play();
    }), { threshold: 0.1 });
    document.querySelectorAll(`[${ANIM}]`).forEach(el => {
      const from = FRAMES[el.getAttribute(ANIM)];
      if (!from) return;
      const a = el.animate([from, {}], { duration: 800, easing: 'cubic-bezier(.2,.7,.2,1)', fill: 'backwards' });
      a.pause();
      a.onfinish = () => running.delete(el);
      running.set(el, a);
      io.observe(el);
    });
  }
  function stopAnimations() {
    io?.disconnect();
    running.forEach(a => a.cancel());
    running.clear();
  }

  /* ---------- history ---------- */
  function commit(label, fwd, back, key) {
    const last = undo.at(-1), now = Date.now();
    if (key && last?.key === key && now - last.t < 1200 && saved !== undo.length) {
      last.fwd = fwd; last.t = now;
    } else {
      undo.push({ label, fwd, back, key, t: now });
      if (saved > undo.length - 1) saved = -1;
    }
    redo = [];
    fwd();
    changed();
  }
  function step(dir) {
    endText();
    const from = dir < 0 ? undo : redo, to = dir < 0 ? redo : undo;
    const op = from.pop();
    if (!op) return;
    dir < 0 ? op.back() : op.fwd();
    op.key = null;
    to.push(op);
    if (sel && !live(sel).length) select(null);
    changed();
  }
  function changed() { emit('pe:change'); refresh(); }

  // Inline-style edit on one or more elements; remembers previous inline values for undo.
  function setStyles(ids, styles, label, key) {
    const targets = ids.flatMap(both);
    const before = targets.map(el => Object.keys(styles).map(p => [p, el.style.getPropertyValue(p), el.style.getPropertyPriority(p)]));
    commit(label,
      () => targets.forEach(el => Object.entries(styles).forEach(([p, v]) => v === null ? el.style.removeProperty(p) : el.style.setProperty(p, v))),
      () => targets.forEach((el, i) => before[i].forEach(([p, v, prio]) => v ? el.style.setProperty(p, v, prio) : el.style.removeProperty(p))),
      key);
  }
  function setAttrs(targets, attrs, label) {
    const before = targets.map(el => Object.keys(attrs).map(a => [a, el.getAttribute(a)]));
    const put = (el, a, v) => v === null ? el.removeAttribute(a) : el.setAttribute(a, v);
    commit(label,
      () => targets.forEach(el => Object.entries(attrs).forEach(([a, v]) => put(el, a, v))),
      () => targets.forEach((el, i) => before[i].forEach(([a, v]) => put(el, a, v))));
  }

  /* ---------- selection ---------- */
  const inUI = e => e.composedPath().includes(host);
  const current = () => sel && (live(sel).find(el => el === picked) || live(sel)[0]);
  let picked = null;
  function select(el) {
    if (textEl && textEl !== el) endText();
    picked = el;
    sel = el ? idOf(el) : null;
    refresh();
  }
  // "Apply to all of the same kind": same tag and same author classes in the source.
  function kin() {
    if (!ui.getElementById('all').checked) return [sel];
    const me = src(sel);
    return [...model.querySelectorAll(me.tagName)]
      .filter(e => e.className === me.className && e.hasAttribute(ID)).map(idOf);
  }
  const pages = () => {
    const marked = [...model.querySelectorAll('[data-page]')];
    return marked.length ? marked : [...model.querySelectorAll('body section')];
  };
  const pageOf = id => pages().find(p => p.contains(src(id)));

  /* ---------- text ---------- */
  const INLINE = /^(A|B|BR|CODE|EM|I|MARK|S|SMALL|SPAN|STRONG|SUB|SUP|TIME|U|WBR)$/;
  const isText = el => {
    const m = src(idOf(el));
    return m && !m.closest('svg') && [...m.childNodes].some(n => n.nodeType === 3 && n.data.trim())
      && [...m.querySelectorAll('*')].every(c => INLINE.test(c.tagName));
  };
  function startText(el, e) {
    if (textEl === el) return;
    endText();
    const m = src(idOf(el));
    if (el.innerHTML !== m.innerHTML) el.innerHTML = m.innerHTML; // drop SplitText / count-up state
    textEl = el;
    el.contentEditable = 'true';
    el.spellcheck = false;
    el.focus({ preventScroll: true });
    const r = e && document.caretRangeFromPoint?.(e.clientX, e.clientY);
    if (r && el.contains(r.startContainer)) { getSelection().removeAllRanges(); getSelection().addRange(r); }
    refresh();
  }
  function endText() {
    if (!textEl) return;
    const el = textEl, id = idOf(el), m = src(id);
    textEl = null;
    el.removeAttribute('contenteditable');
    el.removeAttribute('spellcheck');
    el.blur();
    const before = m.innerHTML, after = el.innerHTML;
    if (before === after) return;
    const put = html => both(id).forEach(t => { t.innerHTML = html; });
    commit('修改文字', () => put(after), () => put(before));
  }

  /* ---------- position ---------- */
  // Normal-flow elements move with left/top, which never collides with animated transforms.
  const POS = ['position', 'left', 'top', 'translate'];
  const flow = el => /static|relative/.test(getComputedStyle(el).position);
  function getPos(el) {
    const s = getComputedStyle(el);
    if (flow(el)) return [parseFloat(s.position === 'static' ? 0 : s.left) || 0, parseFloat(s.position === 'static' ? 0 : s.top) || 0];
    const t = s.translate === 'none' ? [] : s.translate.split(' ');
    return [parseFloat(t[0]) || 0, parseFloat(t[1]) || 0];
  }
  const posStyles = (el, x, y) => flow(el)
    ? { position: 'relative', left: `${Math.round(x)}px`, top: `${Math.round(y)}px` }
    : { translate: `${Math.round(x)}px ${Math.round(y)}px` };
  function rememberOrigin(id) {
    const m = src(id);
    if (!m.hasAttribute(ORIG)) m.setAttribute(ORIG, JSON.stringify(POS.map(p => m.style.getPropertyValue(p))));
  }
  function move(x, y, key) {
    rememberOrigin(sel);
    setStyles([sel], posStyles(current(), x, y), '移動位置', key);
  }
  function resetPos() {
    const o = src(sel).getAttribute(ORIG);
    if (!o) return;
    const v = JSON.parse(o);
    setStyles([sel], Object.fromEntries(POS.map((p, i) => [p, v[i] || null])), '重設位置');
  }

  /* ---------- images, pages, components ---------- */
  const hasBg = el => getComputedStyle(el).backgroundImage.includes('url(');
  function imageTarget() {
    const el = current();
    if (!el) return null;
    if (el.tagName === 'IMG' || hasBg(el)) return el;
    return el.querySelector(`img[${ID}]`);
  }
  async function readImage(file) {
    const url = await new Promise((ok, no) => {
      const r = new FileReader();
      r.onload = () => ok(r.result); r.onerror = () => no(r.error);
      r.readAsDataURL(file);
    });
    if (/svg|gif/.test(file.type)) return url;
    const img = new Image();
    img.src = url;
    await img.decode();
    const k = 2000 / Math.max(img.naturalWidth, img.naturalHeight);
    if (k >= 1) return url;
    const c = document.createElement('canvas');
    c.width = img.naturalWidth * k; c.height = img.naturalHeight * k;
    c.getContext('2d').drawImage(img, 0, 0, c.width, c.height);
    return c.toDataURL('image/webp', 0.9);
  }
  async function replaceImage(file) {
    const el = imageTarget();
    if (!el || !file) return;
    const id = idOf(el);
    let url;
    try { url = await readImage(file); } catch { return toast('這個檔案無法當成圖片讀取'); }
    if (el.tagName !== 'IMG') return setStyles([id], { 'background-image': `url("${url}")` }, '替換背景圖');
    // <picture> sources would win over the new src, so neutralise them in the same step.
    const imgs = both(id), sources = imgs.flatMap(i => i.parentElement.tagName === 'PICTURE' ? [...i.parentElement.querySelectorAll('source')] : []);
    const old = imgs.map(i => [i.getAttribute('src'), i.getAttribute('srcset')]), oldS = sources.map(s => s.getAttribute('srcset'));
    commit('替換圖片',
      () => { imgs.forEach(i => { i.removeAttribute('srcset'); i.setAttribute('src', url); }); sources.forEach(s => s.removeAttribute('srcset')); },
      () => {
        imgs.forEach((i, n) => { i.setAttribute('src', old[n][0] ?? ''); if (old[n][1] !== null) i.setAttribute('srcset', old[n][1]); });
        sources.forEach((s, n) => oldS[n] !== null && s.setAttribute('srcset', oldS[n]));
      });
  }
  function duplicatePage() {
    const p = sel && pageOf(sel);
    if (!p) return toast('先點選頁面裡的任一元素');
    const map = new Map();
    const relabel = n => [n, ...n.querySelectorAll('*')].forEach(e => {
      const id = e.getAttribute(ID);
      if (id) { if (!map.has(id)) map.set(id, String(nextId++)); e.setAttribute(ID, map.get(id)); }
      e.removeAttribute('id'); // ids must stay unique
    });
    const pairs = both(idOf(p)).map(orig => { const copy = orig.cloneNode(true); relabel(copy); return [orig, copy]; });
    commit('複製頁面', () => pairs.forEach(([o, c]) => o.after(c)), () => pairs.forEach(([, c]) => c.remove()));
    const copy = pairs[0][1];
    emit('pe:page-added', { page: copy });
    copy.scrollIntoView({ behavior: 'smooth' });
    select(copy);
  }
  function removeSelected() {
    if (!sel) return;
    const m = src(sel);
    if (pages().includes(m) && pages().length === 1) return toast('至少要保留一頁');
    if (m.querySelector('[data-page]')) return toast('這個元素包含整份頁面，無法刪除');
    const spots = both(sel).map(el => ({ el, parent: el.parentNode, next: el.nextSibling }));
    select(null);
    commit('刪除元件', () => spots.forEach(s => s.el.remove()), () => spots.forEach(s => s.parent.insertBefore(s.el, s.next)));
  }

  /* ---------- export ---------- */
  function build(readOnly) {
    endText();
    const doc = model.cloneNode(true);
    const code = document.getElementById('pe-script').textContent;
    const plain = '<!DOCTYPE html>\n' + doc.documentElement.outerHTML;
    if (readOnly) {
      doc.documentElement.setAttribute('data-pe-view', '');
      doc.querySelectorAll(`[${ID}],[${ORIG}]`).forEach(e => { e.removeAttribute(ID); e.removeAttribute(ORIG); });
    }
    const add = (id, type, text) => {
      const s = doc.createElement('script');
      s.id = id; if (type) s.type = type;
      s.textContent = text;
      return s;
    };
    const nodes = [add('pe-script', '', code)];
    if (!readOnly) nodes.unshift(add('pe-source', 'application/json', JSON.stringify(plain).replace(/</g, '\\u003c')));
    const charset = doc.head.querySelector('meta[charset]');
    charset ? charset.after(...nodes) : doc.head.prepend(...nodes);
    return '<!DOCTYPE html>\n' + doc.documentElement.outerHTML;
  }
  function download(readOnly) {
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([build(readOnly)], { type: 'text/html' }));
    const name = (document.title || 'page').replace(/[\\/:*?"<>|]+/g, '-').trim();
    a.download = `${name}${readOnly ? '-展示版' : ''}.html`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 10000);
    if (!readOnly) { saved = undo.length; refresh(); }
  }

  /* ---------- mode ---------- */
  function setMode(on) {
    if (!on) { endText(); select(null); }
    editing = on;
    root.toggleAttribute('data-pe-editing', on);
    host.toggleAttribute('data-editing', on);
    ui.getElementById('panel').inert = !on;
    on ? stopAnimations() : armAnimations();
    emit('pe:mode', { editing: on });
    if (on) requestAnimationFrame(track);
    refresh();
  }
  function track() {
    if (!editing) return;
    const el = current(), r = el?.getBoundingClientRect();
    box.hidden = !r || !r.width;
    if (r) Object.assign(box.style, { left: `${r.left}px`, top: `${r.top}px`, width: `${r.width}px`, height: `${r.height}px` });
    requestAnimationFrame(track);
  }

  /* ---------- UI ---------- */
  const HTML = `<style>
:host{all:initial}*{box-sizing:border-box}[hidden]{display:none!important}
#box{position:fixed;z-index:2147483645;border:2px solid #1677d2;border-radius:3px;pointer-events:none}
#grip{position:absolute;left:-13px;top:-13px;width:24px;height:24px;border-radius:50%;background:#1677d2;border:3px solid #fff;cursor:move;pointer-events:auto;touch-action:none}
button,input,select{font:14px/1.3 system-ui,"PingFang TC","Microsoft JhengHei",sans-serif;color:#f2f2f4}
#edit{position:fixed;right:20px;bottom:20px;z-index:2147483646;padding:10px 18px;border:1px solid #fff5;border-radius:8px;background:#26272b;cursor:pointer;opacity:0;pointer-events:none;transition:opacity .2s}
:host([data-awake]:not([data-editing])) #edit,#edit:focus-visible{opacity:1;pointer-events:auto}
:host([data-editing]) #edit{display:none}
#panel{position:fixed;z-index:2147483646;right:12px;top:12px;bottom:12px;width:300px;max-width:calc(100vw - 24px);overflow:auto;background:#26272b;color:#f2f2f4;border-radius:14px;padding:16px;font:13px/1.5 system-ui,"PingFang TC","Microsoft JhengHei",sans-serif;box-shadow:0 12px 40px #0006;visibility:hidden}
:host([data-editing]) #panel{visibility:visible}
#panel.left{right:auto;left:12px}
header{display:flex;gap:8px;align-items:center;margin-bottom:14px}header div{flex:1;min-width:0}header b{font-size:16px;display:block}
#what{color:#b9bac2;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
fieldset{border:0;border-top:1px solid #45464d;margin:0;padding:12px 0;display:grid;grid-template-columns:1fr 1fr;gap:10px;min-width:0}
fieldset:disabled{opacity:.45}legend{font-weight:600;padding:0 8px 0 0}.w{grid-column:1/-1}
label{display:grid;gap:4px;color:#c9cad1;min-width:0}label.c{display:flex;align-items:center;gap:8px}
button,select,input:not([type=checkbox]){width:100%;min-height:36px;border:1px solid #55565e;border-radius:7px;background:#37383e;padding:6px 10px}
input[type=color]{padding:4px}button{cursor:pointer}button:hover:not(:disabled){background:#484a52}button:disabled{opacity:.45;cursor:default}
header button{width:auto}#play{background:#1677d2;border-color:#1677d2}#del{color:#ffb4b4}
:focus-visible{outline:2px solid #7cc0ff;outline-offset:2px}
ol{margin:0;padding:0 0 0 20px;max-height:120px;overflow:auto;color:#c9cad1}ol .r{opacity:.45}p{margin:0;color:#b9bac2}
#toast{position:fixed;z-index:2147483647;left:50%;bottom:28px;transform:translateX(-50%);background:#26272b;color:#fff;font:14px system-ui,sans-serif;padding:10px 16px;border-radius:8px}
</style>
<div id="box" hidden><div id="grip" title="拖曳移動"></div></div>
<button id="edit" title="快捷鍵 E">編輯</button>
<div id="panel" role="region" aria-label="頁面編輯">
<header><div><b>頁面編輯</b><span id="what"></span></div><button id="side" title="把面板移到另一側" aria-label="把面板移到另一側">⇄</button><button id="play">播放</button></header>
<fieldset id="style"><legend>文字與樣式</legend>
<label class="c w"><input type="checkbox" id="all">套用到所有同類元素</label>
<label class="w">字體<select id="font"><option value="">沿用當前字體</option>
<option value='system-ui, "PingFang TC", "Microsoft JhengHei", "Noto Sans TC", sans-serif'>黑體</option>
<option value='"Songti TC", "PMingLiU", "Noto Serif TC", serif'>明體</option>
<option value='"Kaiti TC", "DFKai-SB", "BiauKai", serif'>楷體</option>
<option value='ui-monospace, Menlo, Consolas, monospace'>等寬</option></select></label>
<label>字號<input type="number" id="size" min="8" max="400"></label><label>文字顏色<input type="color" id="color"></label>
<label>背景顏色<input type="color" id="bg"></label><label>&nbsp;<button id="nobg">清除背景</button></label>
<label class="w">動畫<select id="anim"><option value="">沿用原有動畫</option><option value="fade">淡入</option><option value="up">由下而上</option><option value="left">由右滑入</option><option value="zoom">放大</option></select></label></fieldset>
<fieldset id="pos"><legend>位置</legend><label>X 位移<input type="number" id="x"></label><label>Y 位移<input type="number" id="y"></label><button id="reset" class="w">重設位置</button></fieldset>
<fieldset id="comp"><legend>素材與元件</legend><button id="img">上傳替換圖片</button><button id="dup">複製頁面</button><button id="up">選取上一層</button><button id="del">刪除元件</button></fieldset>
<input type="file" id="file" accept="image/*" hidden>
<fieldset><legend>歷史記錄</legend><button id="undo">復原</button><button id="redo">重做</button><ol class="w" id="log"></ol></fieldset>
<fieldset><legend>匯出 HTML</legend><button id="exp">可再編輯版</button><button id="view">純展示版</button><p class="w">修改只存在這個分頁，關閉前請先匯出。按住 Alt 可操作頁面本身的按鈕。</p></fieldset>
</div><div id="toast" role="status" hidden></div>`;

  const hex = c => {
    const v = c.match(/[\d.]+/g);
    if (c.startsWith('rgb') && v) return '#' + v.slice(0, 3).map(n => Math.round(n).toString(16).padStart(2, '0')).join('');
    const x = Object.assign(document.createElement('canvas'), { width: 1, height: 1 }).getContext('2d');
    x.fillStyle = c; x.fillRect(0, 0, 1, 1);
    return '#' + [...x.getImageData(0, 0, 1, 1).data].slice(0, 3).map(n => n.toString(16).padStart(2, '0')).join('');
  };
  function toast(msg) {
    const t = ui.getElementById('toast');
    t.textContent = msg; t.hidden = false;
    clearTimeout(toast.t); toast.t = setTimeout(() => { t.hidden = true; }, 2600);
  }
  function refresh() {
    if (!ui) return;
    const $ = id => ui.getElementById(id), el = current();
    const put = (id, v) => { if (ui.activeElement !== $(id) || !$(id).matches('[type=number]')) $(id).value = v; };
    ['style', 'pos', 'comp'].forEach(f => { $(f).disabled = !el; });
    $('what').textContent = el ? `${el.tagName.toLowerCase()}${textEl ? ' · 編輯文字中' : ''} · ${el.textContent.trim().slice(0, 16)}` : '點選頁面上的元素';
    $('undo').disabled = !undo.length; $('redo').disabled = !redo.length;
    $('log').replaceChildren(...[...undo.map(o => [o, '']), ...[...redo].reverse().map(o => [o, 'r'])].map(([o, c]) => {
      const li = document.createElement('li'); li.textContent = o.label; li.className = c; return li;
    }));
    if (!el) return;
    const s = getComputedStyle(el), [x, y] = getPos(el);
    put('font', [...$('font').options].some(o => o.value === src(sel).dataset.peFont) ? src(sel).dataset.peFont : '');
    put('size', Math.round(parseFloat(s.fontSize)));
    put('color', hex(s.color)); put('bg', hex(s.backgroundColor));
    put('anim', el.getAttribute(ANIM) || ''); put('x', Math.round(x)); put('y', Math.round(y));
    $('img').disabled = !imageTarget();
    $('reset').disabled = !src(sel).hasAttribute(ORIG);
  }
  function mountUI() {
    host = document.createElement('div');
    host.id = 'pe-host';
    ui = host.attachShadow({ mode: 'open' });
    ui.innerHTML = HTML;
    root.append(host);
    box = ui.getElementById('box');
    const $ = id => ui.getElementById(id), on = (id, ev, fn) => $(id).addEventListener(ev, fn);
    on('edit', 'click', () => setMode(true)); on('play', 'click', () => setMode(false));
    on('side', 'click', () => $('panel').classList.toggle('left'));
    on('size', 'input', e => +e.target.value >= 8 && setStyles(kin(), { 'font-size': `${e.target.value}px` }, '修改字號', `size${sel}`));
    on('color', 'input', e => setStyles(kin(), { color: e.target.value }, '修改文字顏色', `color${sel}`));
    on('bg', 'input', e => setStyles(kin(), { 'background-color': e.target.value }, '修改背景', `bg${sel}`));
    on('nobg', 'click', () => setStyles(kin(), { 'background-color': 'transparent' }, '清除背景'));
    on('font', 'change', e => {
      const v = e.target.value;
      kin().forEach(id => { if (v) src(id).dataset.peFont = v; else delete src(id).dataset.peFont; });
      setStyles(kin(), { 'font-family': v || null }, '修改字體');
    });
    on('anim', 'change', e => {
      const v = e.target.value || null, el = current();
      setAttrs(kin().flatMap(both), { [ANIM]: v }, '修改動畫');
      if (v && !reduce.matches) el.animate([FRAMES[v], {}], { duration: 800, easing: 'cubic-bezier(.2,.7,.2,1)' });
    });
    for (const a of ['x', 'y']) on(a, 'input', () => move(+$('x').value || 0, +$('y').value || 0, `pos${sel}`));
    on('reset', 'click', resetPos);
    on('img', 'click', () => $('file').click());
    on('file', 'change', e => { replaceImage(e.target.files[0]); e.target.value = ''; });
    on('dup', 'click', duplicatePage); on('del', 'click', removeSelected);
    on('up', 'click', () => { const p = current().parentElement?.closest(`[${ID}]`); if (p) select(p); });
    on('undo', 'click', () => step(-1)); on('redo', 'click', () => step(1));
    on('exp', 'click', () => download(false)); on('view', 'click', () => download(true));
    on('grip', 'pointerdown', e => beginDrag(e, true));
    let idle;
    const wake = () => { host.setAttribute('data-awake', ''); clearTimeout(idle); idle = setTimeout(() => host.removeAttribute('data-awake'), 2500); };
    addEventListener('pointermove', wake, { passive: true });
    addEventListener('pointerdown', wake, { passive: true });
  }

  /* ---------- pointer & keyboard: registered first so page handlers stay quiet while editing ---------- */
  function beginDrag(e, grip) {
    const el = current();
    if (!el || e.button) return;
    if (grip) { endText(); e.preventDefault(); }
    const r = el.getBoundingClientRect(), [x, y] = getPos(el);
    drag = { el, x, y, sx: e.clientX, sy: e.clientY, k: el.offsetWidth ? r.width / el.offsetWidth || 1 : 1, moved: false, grip, key: `drag${sel}-${Date.now()}` };
  }
  const swallow = e => editing && !e.altKey && !inUI(e);
  const quiet = ['mousedown', 'mouseup', 'touchstart', 'touchmove', 'touchend', 'dblclick'];
  function bindInput() {
    addEventListener('pointerdown', e => {
      if (!swallow(e)) return;
      e.stopImmediatePropagation();
      if (textEl?.contains(e.target)) return;
      const el = e.target.closest?.(`[${ID}]`);
      select(el && el !== document.body ? el : null);
      if (el && e.pointerType !== 'touch') beginDrag(e, false); // on touch, a swipe scrolls; move with the handle
      else if (el) drag = { el, tap: true, sx: e.clientX, sy: e.clientY };
    }, true);
    addEventListener('pointermove', e => {
      if (!drag) return;
      e.stopImmediatePropagation();
      const dx = e.clientX - drag.sx, dy = e.clientY - drag.sy;
      if (!drag.moved && Math.hypot(dx, dy) < 5) return;
      drag.moved = true;
      if (drag.tap) return;
      getSelection().removeAllRanges();
      move(drag.x + dx / drag.k, drag.y + dy / drag.k, drag.key);
      undo.at(-1).t = Date.now() + 1e6; // keep one drag as one history step
    }, true);
    addEventListener('pointerup', e => {
      const d = drag;
      drag = null;
      if (!d) { if (swallow(e)) e.stopImmediatePropagation(); return; }
      e.stopImmediatePropagation();
      if (d.moved && !d.tap) undo.at(-1).key = null;
      else if (!d.moved && !d.grip && isText(d.el)) startText(d.el, e);
    }, true);
    addEventListener('pointercancel', () => { drag = null; }, true);
    quiet.forEach(t => addEventListener(t, e => swallow(e) && e.stopImmediatePropagation(), { capture: true, passive: true }));
    addEventListener('click', e => { if (swallow(e)) { e.preventDefault(); e.stopImmediatePropagation(); } }, true);
    addEventListener('dragstart', e => { if (swallow(e)) e.preventDefault(); }, true);
    addEventListener('paste', e => {
      if (!textEl) return;
      e.preventDefault();
      document.execCommand('insertText', false, e.clipboardData.getData('text/plain'));
    }, true);
    addEventListener('keydown', e => {
      if (!host) return;
      const typing = e.composedPath()[0].matches?.('input,select,textarea,[contenteditable]');
      if (!editing) {
        if (e.key.toLowerCase() === 'e' && !typing && !e.ctrlKey && !e.metaKey && !e.altKey) { e.preventDefault(); setMode(true); }
        return;
      }
      if (textEl) {
        e.stopImmediatePropagation();
        if (e.isComposing) return; // Chinese IME uses Enter / Esc itself
        if (e.key === 'Escape') { e.preventDefault(); endText(); refresh(); }
        if (e.key === 'Enter') { e.preventDefault(); document.execCommand('insertLineBreak'); }
        return;
      }
      const mod = e.ctrlKey || e.metaKey, k = e.key.toLowerCase();
      if (mod && (k === 'z' || k === 'y')) { e.preventDefault(); e.stopImmediatePropagation(); return step(k === 'y' || e.shiftKey ? 1 : -1); }
      if (inUI(e)) { e.stopImmediatePropagation(); return; }
      if (!sel) return;
      const n = e.shiftKey ? 10 : 1, d = { ArrowLeft: [-n, 0], ArrowRight: [n, 0], ArrowUp: [0, -n], ArrowDown: [0, n] }[e.key];
      if (d) { const [x, y] = getPos(current()); move(x + d[0], y + d[1], `pos${sel}`); }
      else if (k === 'delete' || k === 'backspace') removeSelected();
      else if (k === 'escape') select(null);
      else return;
      e.preventDefault(); e.stopImmediatePropagation();
    }, true);
    addEventListener('beforeunload', e => { if (saved !== undo.length || textEl) e.preventDefault(); });
  }

  if (!viewOnly) bindInput();
  const ready = () => {
    if (!viewOnly) {
      model = new DOMParser().parseFromString(JSON.parse(document.getElementById('pe-source').textContent), 'text/html');
      nextId = Math.max(0, ...[...model.querySelectorAll(`[${ID}]`)].map(e => +idOf(e))) + 1;
      mountUI();
      refresh();
    }
    armAnimations();
  };
  document.readyState === 'loading' ? addEventListener('DOMContentLoaded', ready) : ready();
})();
