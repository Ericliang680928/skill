#!/usr/bin/env node
// Consistency check before delivery. Usage: node check_page.js page.html [--shots DIR]
// ERROR = must fix (exit 1). WARN = look at it and decide.
const fs = require('fs'), path = require('path'), { pathToFileURL } = require('url');
const args = process.argv.slice(2);
const si = args.indexOf('--shots');
const shots = si >= 0 ? args.splice(si, 2)[1] : null;
if (!args[0]) { console.error('Usage: node check_page.js page.html [--shots DIR]'); process.exit(2); }
let chromium;
try { ({ chromium } = require('playwright')); } catch {
  console.error('Playwright not found. Run: npm i playwright && npx playwright install chromium'); process.exit(1);
}

function inspect() {
  const out = [], say = (level, area, msg) => out.push({ level, area, msg });
  const cx = Object.assign(document.createElement('canvas'), { width: 1, height: 1 }).getContext('2d', { willReadFrequently: true });
  const rgba = c => { cx.clearRect(0, 0, 1, 1); cx.fillStyle = c; cx.fillRect(0, 0, 1, 1); return [...cx.getImageData(0, 0, 1, 1).data]; };
  const key = c => rgba(c).slice(0, 3).join();
  const hex = c => '#' + rgba(c).slice(0, 3).map(v => v.toString(16).padStart(2, '0')).join('');
  const name = el => el.tagName.toLowerCase() + (typeof el.className === 'string' && el.className ? '.' + el.className.trim().split(/\s+/)[0] : '');

  // Design tokens from :root
  const vars = new Set();
  const walk = rs => { for (const r of rs) { if (r.selectorText?.includes(':root')) for (const p of r.style) if (p.startsWith('--')) vars.add(p); if (r.cssRules) walk(r.cssRules); } };
  for (const s of document.styleSheets) try { walk(s.cssRules); } catch { /* cross-origin */ }
  const colors = new Set(), space = new Set([0]), sizes = new Set(), fonts = new Set();
  const probe = document.body.appendChild(document.createElement('i'));
  probe.style.position = 'absolute';
  for (const v of vars) {
    const raw = getComputedStyle(document.documentElement).getPropertyValue(v).trim();
    if (CSS.supports('color', raw)) colors.add(key(raw));
    else if (/^--(space|gap)/.test(v)) { probe.style.width = `var(${v})`; space.add(Math.round(parseFloat(getComputedStyle(probe).width))); }
    else if (/^--(fs|font-size|text)/.test(v)) { probe.style.fontSize = `var(${v})`; sizes.add(Math.round(parseFloat(getComputedStyle(probe).fontSize))); }
    else if (/^--font/.test(v)) { probe.style.fontFamily = raw; fonts.add(getComputedStyle(probe).fontFamily); }
  }
  probe.remove();
  if (!colors.size) say('WARN', '顏色', ':root 沒有顏色變數，無法比對是否統一');
  if (space.size < 2) say('WARN', '間距', ':root 沒有 --space-* 變數，無法比對是否統一');

  const seen = { font: new Map(), size: new Map(), color: new Map(), space: new Map(), low: new Map() };
  const hit = (m, k, el) => { if (!m.has(k)) m.set(k, new Set()); m.get(k).add(name(el)); };
  for (const el of document.querySelectorAll('body, body *')) {
    if (el.closest('svg') || el.closest('.chart')) continue;
    const s = getComputedStyle(el), r = el.getBoundingClientRect();
    if (s.visibility === 'hidden' || r.width < 2 || r.height < 2) continue;
    const text = [...el.childNodes].some(n => n.nodeType === 3 && n.data.trim());
    if (text) {
      hit(seen.font, s.fontFamily, el); hit(seen.size, Math.round(parseFloat(s.fontSize)), el); hit(seen.color, s.color, el);
      let bg = null, unknown = false;
      for (let p = el; p; p = p.parentElement) {
        const ps = getComputedStyle(p);
        if (ps.backgroundImage !== 'none') { unknown = true; break; }
        const c = rgba(ps.backgroundColor);
        if (c[3] === 255) { bg = c; break; }
        if (c[3]) { unknown = true; break; }
      }
      const fg = rgba(s.color);
      if (!unknown && fg[3] === 255) {
        const L = c => { const [a, b, d] = c.map(v => (v /= 255) <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4); return .2126 * a + .7152 * b + .0722 * d; };
        const [a, b] = [L(fg), L(bg || [255, 255, 255])].sort((m, n) => n - m), ratio = (a + .05) / (b + .05), px = parseFloat(s.fontSize);
        if (ratio < (px >= 24 || (px >= 18.66 && s.fontWeight >= 700) ? 3 : 4.5)) hit(seen.low, `${hex(s.color)} 對比 ${ratio.toFixed(1)}:1`, el);
      }
    }
    if (rgba(s.backgroundColor)[3]) hit(seen.color, s.backgroundColor, el);
    if (parseFloat(s.borderTopWidth) && s.borderTopStyle !== 'none') hit(seen.color, s.borderTopColor, el);
    const gaps = [s.paddingTop, s.paddingBottom, s.paddingLeft, s.paddingRight, s.rowGap, s.columnGap, s.marginTop, s.marginBottom];
    for (const v of gaps) if (/px$/.test(v) && parseFloat(v) > 2) hit(seen.space, Math.round(parseFloat(v)), el);
  }
  const list = s => [...s].slice(0, 4).join('、');
  if (seen.font.size > 3) say('ERROR', '字體', `用了 ${seen.font.size} 組字體，應在 3 組以內`);
  if (fonts.size) for (const [f, e] of seen.font) if (!fonts.has(f)) say('WARN', '字體', `不在變數中：${f.slice(0, 60)}（${list(e)}）`);
  if (seen.size.size > 8) say('WARN', '字號', `共 ${seen.size.size} 種字號：${[...seen.size.keys()].sort((a, b) => a - b).join('/')}`);
  if (sizes.size) for (const [v, e] of seen.size) if (!sizes.has(v) && ![16].includes(v)) say('WARN', '字號', `${v}px 不在變數中（${list(e)}）`);
  for (const [v, e] of seen.size) if (v < 12) say('ERROR', '字號', `${v}px 太小（${list(e)}）`);
  const off = new Map();
  for (const [c, e] of seen.color) if (colors.size && !colors.has(key(c))) off.set(hex(c), new Set([...(off.get(hex(c)) || []), ...e]));
  for (const [c, e] of off) say('WARN', '顏色', `${c} 不在變數中（${list(e)}）`);
  for (const [c, e] of seen.low) say('ERROR', '對比', `${c}（${list(e)}）`);
  if (space.size > 1) for (const [v, e] of seen.space) if (![...space].some(t => Math.abs(t - v) <= 1)) say('WARN', '間距', `${v}px 不在級距中（${list(e)}）`);

  // Charts drawn with ECharts
  const strs = o => typeof o === 'string' ? [o] : o && typeof o === 'object' ? Object.values(o).flatMap(strs) : [];
  document.querySelectorAll('[_echarts_instance_]').forEach((el, i) => {
    const c = window.echarts?.getInstanceByDom(el);
    if (!c) return;
    const o = c.getOption();
    const used = [...strs(o.color), ...(o.series || []).flatMap(s => [...strs(s.itemStyle?.color), ...strs(s.lineStyle?.color)])];
    const bad = [...new Set(used.filter(v => CSS.supports('color', v) && colors.size && !colors.has(key(v))))];
    if (bad.length) say('WARN', '圖表', `第 ${i + 1} 張圖的顏色不在變數中：${bad.slice(0, 5).join(' ')}`);
    probe.style.fontFamily = o.textStyle?.fontFamily || '';
    if (fonts.size && !fonts.has(probe.style.fontFamily)) say('WARN', '圖表', `第 ${i + 1} 張圖的字體與頁面不同`);
  });

  // Rhythm
  const pages = [...document.querySelectorAll('[data-page]')];
  pages.forEach((p, i) => {
    if (i > 1 && p.dataset.page && p.dataset.page === pages[i - 1].dataset.page && p.dataset.page === pages[i - 2].dataset.page) say('WARN', '節奏', `第 ${i - 1}–${i + 1} 頁連續三頁都是 ${p.dataset.page} 版型`);
    if (p.getBoundingClientRect().height > innerHeight * 1.5 && innerWidth > 900) say('WARN', '節奏', `第 ${i + 1} 頁超過 1.5 個畫面高，考慮拆頁`);
    const chars = p.innerText.replace(/\s/g, '').length;
    if (chars > 350) say('WARN', '節奏', `第 ${i + 1} 頁約 ${chars} 字，投影展示偏多`);
  });
  if (document.documentElement.scrollWidth > innerWidth + 1) say('ERROR', '版面', `出現橫向捲動（內容寬 ${document.documentElement.scrollWidth}px）`);
  const holes = document.body.innerText.match(/〈[^〉]*〉/g);
  if (holes) say('ERROR', '內容', `還有 ${holes.length} 個佔位未填，例如 ${holes[0]}`);
  document.querySelectorAll('img').forEach(i => {
    if (!i.hasAttribute('alt')) say('WARN', '圖片', `缺少 alt：${(i.getAttribute('src') || '').slice(0, 40)}`);
    if (i.complete && !i.naturalWidth && i.getAttribute('src') && !i.src.startsWith('data:image/svg')) say('ERROR', '圖片', `載入失敗：${i.getAttribute('src').slice(0, 60)}`);
  });
  return out;
}

(async () => {
  const browser = await chromium.launch();
  let errors = 0;
  const seen = new Set();
  const report = (v, { level, area, msg }) => {
    const id = level + area + msg;
    if (seen.has(id)) return;
    seen.add(id);
    if (level === 'ERROR') errors++;
    console.log(`${level.padEnd(5)} [${v}] ${area}：${msg}`);
  };
  try {
    for (const [v, width, height] of [['桌機', 1440, 900], ['手機', 390, 844]]) {
      const page = await browser.newPage({ viewport: { width, height } });
      page.on('pageerror', e => report(v, { level: 'ERROR', area: '程式', msg: e.message }));
      page.on('requestfailed', r => report(v, { level: 'ERROR', area: '載入', msg: `${r.url().slice(0, 100)} ${r.failure()?.errorText}` }));
      page.on('response', r => r.status() >= 400 && report(v, { level: 'ERROR', area: '載入', msg: `${r.url().slice(0, 100)} HTTP ${r.status()}` }));
      await page.goto(/^https?:/.test(args[0]) ? args[0] : pathToFileURL(path.resolve(args[0])).href, { waitUntil: 'load' });
      const steps = await page.evaluate(() => Math.min(40, Math.ceil(document.documentElement.scrollHeight / innerHeight)));
      if (shots) fs.mkdirSync(shots, { recursive: true });
      for (let i = 0; i < steps; i++) {
        await page.evaluate(i => scrollTo({ top: i * innerHeight, behavior: 'instant' }), i);
        await page.waitForTimeout(shots ? 1100 : 250);
        if (shots) await page.screenshot({ path: path.join(shots, `${width}-${String(i + 1).padStart(2, '0')}.png`) });
      }
      (await page.evaluate(inspect)).forEach(r => report(v, r));
      await page.close();
    }
  } finally { await browser.close(); }
  console.log(errors ? `\n${errors} 個 ERROR 需要修正` : `\n沒有 ERROR${seen.size ? '，請逐條判斷 WARN' : '，檢查通過'}`);
  process.exitCode = errors ? 1 : 0;
})().catch(e => { console.error(`ERROR: ${e.message}`); process.exit(1); });
