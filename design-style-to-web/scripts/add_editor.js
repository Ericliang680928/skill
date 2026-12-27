#!/usr/bin/env node
// Add the visual editor to a finished page. Usage: node add_editor.js page.html [-o out.html]
// Run again on an already editable page to upgrade its editor (its edits are kept).
const fs = require('fs');
const path = require('path');
const args = process.argv.slice(2);
const oi = args.indexOf('-o');
const outArg = oi >= 0 ? args.splice(oi, 2)[1] : null;
const file = args[0];
if (!file || (oi >= 0 && !outArg)) { console.error('Usage: node add_editor.js page.html [-o out.html]'); process.exit(2); }
const out = outArg || file.replace(/\.html?$/i, '') + '-editable.html';
let chromium;
try { ({ chromium } = require('playwright')); } catch {
  console.error('Playwright not found. Run: npm i playwright && npx playwright install chromium'); process.exit(1);
}
(async () => {
  const html = fs.readFileSync(file, 'utf8');
  const code = fs.readFileSync(path.join(__dirname, '../assets/editor.js'), 'utf8');
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage();
    // DOMParser never runs the page's scripts, so this reads the true source.
    const res = await page.evaluate(([html, code]) => {
      const parse = h => new DOMParser().parseFromString(h, 'text/html');
      let doc = parse(html);
      if (doc.documentElement.hasAttribute('data-pe-view')) return { error: 'this is a view-only export; use the editable file' };
      const old = doc.getElementById('pe-source');
      if (old) doc = parse(JSON.parse(old.textContent));
      let n = Math.max(-1, ...[...doc.querySelectorAll('[data-pe-id]')].map(e => +e.getAttribute('data-pe-id')));
      for (const el of doc.body.querySelectorAll('*')) {
        if (el.matches('script,style,template,noscript,noscript *,source,br,wbr,option') || el.parentElement.closest('svg')) continue;
        if (!el.hasAttribute('data-pe-id')) el.setAttribute('data-pe-id', ++n);
      }
      const pages = doc.querySelectorAll('[data-page]').length || doc.querySelectorAll('body section').length;
      const ser = () => '<!DOCTYPE html>\n' + doc.documentElement.outerHTML;
      const source = JSON.stringify(ser()).replace(/</g, '\\u003c');
      const mk = (id, type, text) => { const s = doc.createElement('script'); s.id = id; if (type) s.type = type; s.textContent = text; return s; };
      const nodes = [mk('pe-source', 'application/json', source), mk('pe-script', '', code)];
      const cs = doc.head.querySelector('meta[charset]');
      cs ? cs.after(...nodes) : doc.head.prepend(...nodes);
      return { html: ser(), pages };
    }, [html, code]);
    if (res.error) throw new Error(res.error);
    if (!res.pages) console.warn('WARNING: no [data-page] or <section> found; "複製頁面" will not work.');
    fs.writeFileSync(out, res.html);
    console.log(`Wrote ${out} (${res.pages} pages)`);
  } finally { await browser.close(); }
})().catch(e => { console.error(`ERROR: ${e.message}`); process.exit(1); });
