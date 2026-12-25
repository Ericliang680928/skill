#!/usr/bin/env node
// 用瀏覽器逐頁檢查成品，並可輸出截圖與 PDF。需要 Playwright。
// 用法：node check.mjs 簡報.html [--shots 資料夾] [--pdf 簡報.pdf]
import { createRequire } from 'node:module';
import { mkdirSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const args = process.argv.slice(2);
const opt = n => { const i = args.indexOf(n); return i < 0 ? null : args[i + 1]; };
const file = args[0];
if (!file || file.startsWith('--')) { console.error('用法：node check.mjs 簡報.html [--shots 資料夾] [--pdf 簡報.pdf]'); process.exit(2); }

let chromium;
for (const from of [import.meta.url, pathToFileURL(join(process.cwd(), 'x.js'))]) {
  try { ({ chromium } = createRequire(from)('playwright')); break; } catch { /* 試下一個位置 */ }
}
if (!chromium) { console.error('找不到 Playwright。請執行 npm i playwright && npx playwright install chromium，或改用人工逐頁檢查。'); process.exit(2); }

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
const errors = [];
page.on('pageerror', e => errors.push('程式錯誤：' + e.message));
page.on('request', r => { if (/^https?:/.test(r.url())) errors.push('連到外部網址：' + r.url()); });
await page.goto(pathToFileURL(resolve(file)).href);
await page.addStyleTag({ content: '.ui{display:none!important}' });
await page.evaluate(() => document.fonts.ready);

const total = await page.locator('.f').count();
const shots = opt('--shots');
if (shots) mkdirSync(shots, { recursive: true });
for (let i = 1; i <= total; i++) {
  await page.evaluate(n => { location.hash = n; }, i);
  await page.waitForFunction(n => document.querySelectorAll('.f')[n - 1].classList.contains('on'), i);
  const found = await page.evaluate(() => {
    const s = document.querySelector('.f.on .s'), out = [];
    s.querySelectorAll('[data-step]').forEach(e => { e.style.transition = 'none'; e.classList.add('shown'); });
    const name = t => '「' + t.trim().replace(/\s+/g, ' ').slice(0, 14) + '」';
    const w = document.createTreeWalker(s, NodeFilter.SHOW_TEXT), boxes = [];
    while (w.nextNode()) {
      const t = w.currentNode, el = t.parentElement;
      if (!t.data.trim() || el.closest('.notes,style,script')) continue;
      const r = document.createRange(); r.selectNodeContents(t);
      const b = r.getBoundingClientRect(), size = parseFloat(getComputedStyle(el).fontSize);
      const edge = el.closest('figcaption') ? 0 : 30; // 圖說本來就貼著圖片邊緣
      if (b.left < edge || b.top < edge || b.right > 1920 - edge || b.bottom > 1080 - edge) out.push('文字超出安全範圍 ' + name(t.data));
      if (size < 25) out.push(`字太小（${size}px）` + name(t.data));
      // 字框比實際筆畫高，上下各縮 0.2em 再比對重疊
      boxes.push([{ left: b.left, right: b.right, top: b.top + size * .2, bottom: b.bottom - size * .2 }, t.data, el]);
    }
    for (let a = 0; a < boxes.length; a++) for (let c = a + 1; c < boxes.length; c++) {
      const [p, pt, pe] = boxes[a], [q, qt, qe] = boxes[c];
      if (pe.contains(qe) || qe.contains(pe) || pe.parentElement === qe.parentElement && getComputedStyle(qe).display === 'inline') continue;
      const ox = Math.min(p.right, q.right) - Math.max(p.left, q.left), oy = Math.min(p.bottom, q.bottom) - Math.max(p.top, q.top);
      if (ox > 6 && oy > 14) out.push('文字重疊 ' + name(pt) + name(qt));
    }
    s.querySelectorAll('img').forEach(m => { if (!m.naturalWidth) out.push('圖片載入失敗'); if (!m.hasAttribute('alt')) out.push('圖片缺少 alt'); });
    return out;
  });
  found.forEach(m => errors.push(`第 ${i} 頁：${m}`));
  if (shots) await page.screenshot({ path: join(shots, String(i).padStart(2, '0') + '.png') });
}
const pdf = opt('--pdf');
if (pdf) { await page.pdf({ path: pdf, preferCSSPageSize: true, printBackground: true }); console.log('📄 ' + pdf); }
await browser.close();
if (errors.length) { console.log(errors.join('\n')); process.exit(1); }
console.log(`✅ ${total} 頁檢查通過`);
