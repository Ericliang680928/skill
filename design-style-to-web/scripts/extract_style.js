#!/usr/bin/env node
// Measure a page's real design values. Usage: node extract_style.js URL [-o DIR]
// Needs Playwright: npm i playwright && npx playwright install chromium
const fs = require('fs');
const path = require('path');

const args = process.argv.slice(2);
const oi = args.indexOf('-o');
const out = oi >= 0 ? args.splice(oi, 2)[1] : 'style-ref';
const url = args[0];
if (!url || !out) {
  console.error('Usage: node extract_style.js URL [-o DIR]');
  process.exit(2);
}
let chromium;
try {
  ({ chromium } = require('playwright'));
} catch {
  console.error('Playwright not found. Run: npm i playwright && npx playwright install chromium');
  process.exit(1);
}

// Runs inside the page.
function measure() {
  const tally = () => new Map();
  const add = (m, k, n = 1) => m.set(k, (m.get(k) || 0) + n);
  const top = (m, n) => [...m].sort((a, b) => b[1] - a[1]).slice(0, n)
    .map(([value, weight]) => ({ value, weight: Math.round(weight) }));
  const cv = document.createElement('canvas');
  cv.width = cv.height = 1;
  const ctx = cv.getContext('2d', { willReadFrequently: true });
  const cache = {};
  // Canvas normalises every CSS colour syntax (oklch, lab, ...) to sRGB.
  const hex = c => {
    if (c in cache) return cache[c];
    ctx.clearRect(0, 0, 1, 1);
    ctx.fillStyle = c;
    ctx.fillRect(0, 0, 1, 1);
    const [r, g, b, a] = ctx.getImageData(0, 0, 1, 1).data;
    const h = '#' + [r, g, b].map(v => v.toString(16).padStart(2, '0')).join('');
    return (cache[c] = a === 0 ? null : a === 255 ? h : `${h} @${Math.round(a / 2.55)}%`);
  };
  const m = {};
  for (const k of ['background', 'text', 'border', 'gradient', 'font', 'type', 'gap', 'padding',
    'sectionPadding', 'radius', 'shadow', 'maxWidth', 'grid', 'imageRatio', 'transition', 'animation']) m[k] = tally();
  const buttons = tally();
  const vw = innerWidth;

  for (const el of document.querySelectorAll('body, body *')) {
    const s = getComputedStyle(el);
    const r = el.getBoundingClientRect();
    if (s.display === 'none' || s.visibility === 'hidden' || r.width < 2 || r.height < 2) continue;
    const bg = hex(s.backgroundColor);
    if (bg) add(m.background, bg, r.width * r.height / 1000);
    if (s.backgroundImage.includes('gradient')) add(m.gradient, s.backgroundImage.slice(0, 200));
    if (parseFloat(s.borderTopWidth) > 0 && s.borderTopStyle !== 'none') {
      add(m.border, `${s.borderTopWidth} ${s.borderTopStyle} ${hex(s.borderTopColor)}`);
    }
    const chars = [...el.childNodes].filter(n => n.nodeType === 3)
      .reduce((n, t) => n + t.textContent.trim().length, 0);
    if (chars) {
      add(m.text, hex(s.color), chars);
      add(m.font, s.fontFamily, chars);
      add(m.type, `${s.fontSize} / weight ${s.fontWeight} / line ${s.lineHeight} / tracking ${s.letterSpacing}`, chars);
    }
    if (/flex|grid/.test(s.display) && parseFloat(s.gap)) add(m.gap, s.gap);
    if (s.display.includes('grid') && el.children.length > 1) add(m.grid, s.gridTemplateColumns.slice(0, 160));
    if (s.padding !== '0px') add(m.padding, s.padding);
    if (r.width >= vw * 0.9 && r.height > 200 && (parseFloat(s.paddingTop) || parseFloat(s.paddingBottom))) {
      add(m.sectionPadding, `${s.paddingTop} / ${s.paddingBottom}`);
    }
    if (parseFloat(s.borderTopLeftRadius)) add(m.radius, s.borderRadius);
    if (s.boxShadow !== 'none') add(m.shadow, s.boxShadow);
    if (/px$/.test(s.maxWidth)) add(m.maxWidth, s.maxWidth);
    if (/^(IMG|VIDEO|PICTURE)$/.test(el.tagName) && r.width > 80) add(m.imageRatio, (r.width / r.height).toFixed(2));
    if (s.transitionDuration.split(',').some(d => parseFloat(d))) add(m.transition, s.transition.slice(0, 200));
    if (s.animationName !== 'none') add(m.animation, s.animation.slice(0, 200));
    if (el.matches('button, [role=button], a[class*=btn i], a[class*=button i]') && el.innerText?.trim()) {
      add(buttons, `bg ${bg} / text ${hex(s.color)} / radius ${s.borderRadius} / padding ${s.padding} / ${s.fontSize} ${s.fontWeight}`);
    }
  }

  const breakpoints = tally(), hover = [], keyframes = [], variables = {};
  let unreadable = 0;
  const walk = rules => {
    for (const rule of rules) {
      if (rule instanceof CSSMediaRule && /width/.test(rule.conditionText)) add(breakpoints, rule.conditionText);
      if (rule instanceof CSSKeyframesRule && keyframes.length < 20) keyframes.push(rule.cssText.slice(0, 400));
      if (rule instanceof CSSStyleRule) {
        if (rule.selectorText.includes(':hover') && hover.length < 40) hover.push(rule.cssText.slice(0, 300));
        if (/:root|^html$/.test(rule.selectorText)) {
          for (const p of rule.style) {
            if (p.startsWith('--') && Object.keys(variables).length < 150) variables[p] = rule.style.getPropertyValue(p).trim();
          }
        }
      }
      if (rule.cssRules?.length) walk(rule.cssRules);
    }
  };
  for (const sheet of document.styleSheets) {
    try { walk(sheet.cssRules); } catch { unreadable++; } // cross-origin sheet
  }

  return {
    title: document.title,
    textLength: document.body.innerText.trim().length,
    ...Object.fromEntries(Object.entries(m).map(([k, v]) => [k, top(v, 15)])),
    buttons: top(buttons, 10),
    breakpoints: top(breakpoints, 15),
    hover, keyframes, variables,
    unreadableStylesheets: unreadable,
  };
}

(async () => {
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch();
  const result = { url, measuredAt: new Date().toISOString() };
  try {
    for (const [name, width, height] of [['desktop', 1440, 900], ['mobile', 390, 844]]) {
      const page = await browser.newPage({ viewport: { width, height } });
      const res = await page.goto(url, { waitUntil: 'load', timeout: 60000 });
      if (res && !res.ok()) throw new Error(`HTTP ${res.status()} from ${url}`);
      await page.waitForLoadState('networkidle', { timeout: 8000 }).catch(() => {});
      await page.screenshot({ path: path.join(out, `${name}-top.png`) });
      // Scroll through so lazy images and reveal animations fire.
      for (let i = 0; i < 40; i++) {
        const done = await page.evaluate(() => {
          scrollBy({ top: innerHeight * 0.8, behavior: 'instant' });
          return scrollY + innerHeight >= document.documentElement.scrollHeight - 2;
        });
        await page.waitForTimeout(200);
        if (i % 3 === 1 && i < 18) await page.screenshot({ path: path.join(out, `${name}-scroll${(i + 2) / 3}.png`) });
        if (done) break;
      }
      result[name] = await page.evaluate(measure);
      if (result[name].textLength < 100) console.warn(`WARNING: ${name} has almost no text; page may be blocked or an empty shell. Check the screenshots.`);
      if (result[name].unreadableStylesheets) console.warn(`NOTE: ${name}: ${result[name].unreadableStylesheets} cross-origin stylesheet(s) unreadable; hover/breakpoint/variable lists are partial.`);
      await page.close();
    }
    fs.writeFileSync(path.join(out, 'style.json'), JSON.stringify(result, null, 2));
    console.log(`Wrote ${path.join(out, 'style.json')} and screenshots`);
  } finally {
    await browser.close();
  }
})().catch(e => { console.error(`ERROR: ${e.message}`); process.exit(1); });
