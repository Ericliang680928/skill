(() => {
  const root = document.documentElement, body = document.body, deck = document.getElementById('deck');
  const frames = [...deck.querySelectorAll(':scope > .s')].map((s, i) => {
    const f = document.createElement('div');
    f.className = 'f';
    s.before(f); f.append(s);
    if (!s.matches('.cover,.section,.closing,.full')) s.dataset.n = i + 1;
    s.setAttribute('role', 'group');
    s.setAttribute('aria-label', `第 ${i + 1} 頁`);
    return f;
  });
  const N = frames.length;
  const steps = i => [...frames[i].querySelectorAll('[data-step]')];
  let cur = 0, typed = '', pw = null, started = 0;

  const ui = document.createElement('nav');
  ui.className = 'ui';
  ui.setAttribute('aria-label', '簡報控制');
  ui.innerHTML = `<button data-a="prev" aria-label="上一頁">←</button><output></output><button data-a="next" aria-label="下一頁">→</button>
    <button data-a="overview">總覽</button><button data-a="presenter">講者</button><button data-a="full">全螢幕</button><button data-a="print">PDF</button><button data-a="help" aria-label="快捷鍵說明">?</button>`;
  const help = document.createElement('dialog');
  help.className = 'help';
  help.innerHTML = [['下一頁', '→ 空白鍵 PageDown'], ['上一頁', '← PageUp'], ['第一頁／最後一頁', 'Home／End'], ['跳到某頁', '數字＋Enter'],
    ['總覽', 'O'], ['講者視窗（備忘稿、計時）', 'S'], ['全螢幕', 'F'], ['黑畫面', 'B'], ['列印／存成 PDF', 'P'], ['觸控', '左右滑動']]
    .map(([a, b]) => `<div><span>${a}</span><b>${b}</b></div>`).join('');
  body.append(ui, help);
  help.onclick = () => help.close();

  function fit() {
    root.style.setProperty('--k', Math.min(innerWidth / 1920, innerHeight / 1080));
    if (body.classList.contains('overview')) root.style.setProperty('--t', frames[0].clientWidth / 1920);
  }
  function show(i, all) {
    cur = Math.max(0, Math.min(N - 1, i));
    frames.forEach((f, j) => f.classList.toggle('on', j === cur));
    steps(cur).forEach(e => e.classList.toggle('shown', !!all));
    ui.querySelector('output').textContent = `${cur + 1} / ${N}`;
    try { history.replaceState(null, '', '#' + (cur + 1)); } catch { /* 部分內嵌環境不允許改網址 */ }
    body.classList.remove('black');
    syncPresenter();
  }
  function next() {
    const e = steps(cur).find(e => !e.classList.contains('shown'));
    if (e) { e.classList.add('shown'); syncPresenter(); } else if (cur < N - 1) show(cur + 1);
  }
  function prev() {
    const e = steps(cur).filter(e => e.classList.contains('shown')).pop();
    if (e) { e.classList.remove('shown'); syncPresenter(); } else if (cur > 0) show(cur - 1, true);
  }
  function overview(on = !body.classList.contains('overview')) {
    body.classList.toggle('overview', on);
    fit();
    if (on) frames[cur].scrollIntoView({ block: 'center' });
  }
  function fullscreen() {
    if (document.fullscreenElement) document.exitFullscreen();
    else root.requestFullscreen?.().catch(() => {});
  }

  // 講者視窗由主視窗直接寫入，file:// 開啟也能用
  function presenter() {
    if (pw && !pw.closed) return pw.focus();
    pw = open('', '', 'width=1200,height=760');
    if (!pw) return alert('瀏覽器擋下了講者視窗，請允許彈出式視窗後再按一次 S。');
    started = Date.now();
    const d = pw.document;
    d.documentElement.lang = 'zh-Hant-TW';
    d.documentElement.dataset.theme = root.dataset.theme;
    d.title = '講者視窗';
    document.querySelectorAll('style').forEach(s => d.head.append(d.importNode(s, true)));
    const st = d.createElement('style');
    st.textContent = `body{background:#16181d;color:#fff;overflow:auto;padding:20px;display:grid;grid-template-columns:3fr 2fr;gap:20px;align-content:start;font-family:system-ui,"PingFang TC","Microsoft JhengHei",sans-serif}
      .v{position:relative;aspect-ratio:16/9;overflow:hidden;background:#000}.v .s{left:0;top:0;transform-origin:0 0;transform:scale(var(--z))}
      .v [data-step]:not(.shown){opacity:.3}#nt{white-space:pre-line;font-size:24px;line-height:1.7}#ck{font-size:44px;font-variant-numeric:tabular-nums}p{font-size:16px;color:#b9c0cc}`;
    d.head.append(st);
    d.body.innerHTML = '<div><p id="pg"></p><div class="v" id="a"></div></div><div><p>下一頁</p><div class="v" id="b"></div><div id="ck"></div></div><div id="nt" style="grid-column:1/-1"></div>';
    pw.addEventListener('keydown', onKey);
    pw.addEventListener('resize', syncPresenter);
    const t = setInterval(() => { if (!pw || pw.closed) return clearInterval(t); tick(); }, 1000);
    syncPresenter();
  }
  function tick() {
    const s = Math.floor((Date.now() - started) / 1000), p = n => String(n).padStart(2, '0');
    pw.document.getElementById('ck').textContent = `${p(Math.floor(s / 60))}:${p(s % 60)}`;
  }
  function syncPresenter() {
    if (!pw || pw.closed) return;
    const d = pw.document, put = (id, i) => {
      const box = d.getElementById(id);
      box.replaceChildren(...(frames[i] ? [d.importNode(frames[i].firstElementChild, true)] : []));
      box.style.setProperty('--z', box.clientWidth / 1920);
    };
    put('a', cur); put('b', cur + 1);
    d.getElementById('pg').textContent = `第 ${cur + 1} 頁，共 ${N} 頁`;
    const lines = (frames[cur].querySelector('.notes')?.textContent || '（這頁沒有備忘稿）').trim().split('\n').map(x => x.trim());
    d.getElementById('nt').textContent = lines.join('\n');
    tick();
  }

  const act = { prev, next, overview: () => overview(), presenter, full: fullscreen, print: () => print(), help: () => help.open ? help.close() : help.showModal() };
  function onKey(e) {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (help.open && e.key !== '?') return;
    const k = e.key;
    // 焦點在按鈕或連結上時，空白鍵與 Enter 留給該元件
    if ((k === ' ' || k === 'Enter') && e.target.closest?.('button,a')) return;
    if (/^\d$/.test(k)) { typed += k; return; }
    const map = {
      ArrowRight: next, ArrowDown: next, PageDown: next, ' ': e.shiftKey ? prev : next, ArrowLeft: prev, ArrowUp: prev, PageUp: prev,
      Home: () => show(0), End: () => show(N - 1),
      Enter: () => { if (typed) show(typed - 1); else if (!body.classList.contains('overview')) next(); overview(false); },
      Escape: () => overview(false), o: act.overview, s: presenter, f: fullscreen, p: act.print, b: () => body.classList.toggle('black'), '?': act.help,
    };
    const fn = map[k] || map[k.toLowerCase()];
    if (fn) { e.preventDefault(); fn(); }
    typed = '';
  }
  addEventListener('keydown', onKey);
  ui.onclick = e => { const b = e.target.closest('button'); if (b) { act[b.dataset.a](); if (e.detail) b.blur(); } };
  deck.addEventListener('click', e => {
    if (!body.classList.contains('overview')) return;
    const i = frames.indexOf(e.target.closest('.f'));
    if (i >= 0) { overview(false); show(i); }
  });

  let t0 = null;
  addEventListener('touchstart', e => { t0 = e.touches.length === 1 ? e.touches[0] : null; }, { passive: true });
  addEventListener('touchend', e => {
    if (!t0 || help.open || body.classList.contains('overview') || (visualViewport?.scale ?? 1) > 1.05) return;
    const dx = e.changedTouches[0].clientX - t0.clientX, dy = e.changedTouches[0].clientY - t0.clientY;
    if (Math.abs(dx) > 45 && Math.abs(dx) > Math.abs(dy) * 1.5) dx < 0 ? next() : prev();
    t0 = null;
  });

  let nap;
  const wake = () => { body.classList.add('awake'); clearTimeout(nap); nap = setTimeout(() => body.classList.remove('awake'), 2500); };
  let at = '';
  // 換頁時瀏覽器會補送座標不變的 pointermove，忽略它，工具列才不會自己跳出來
  addEventListener('pointermove', e => { const p = e.screenX + ',' + e.screenY; if (at && p !== at) wake(); at = p; });
  addEventListener('pointerdown', wake);
  addEventListener('resize', fit);
  addEventListener('hashchange', () => { const n = parseInt(location.hash.slice(1), 10); if (n && n - 1 !== cur) show(n - 1); });

  fit();
  show((parseInt(location.hash.slice(1), 10) || 1) - 1);
})();
