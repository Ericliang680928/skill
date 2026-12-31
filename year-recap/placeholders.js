// Illustrated stand-ins used for every card that has no photo yet.
const PAL = [
  ['#f7b267', '#f25c54', '#6d2e46'], ['#8ecae6', '#219ebc', '#023047'],
  ['#ffd6a5', '#e07a5f', '#3d405b'], ['#b7e4c7', '#40916c', '#1b4332'],
  ['#cdb4db', '#7b5ea7', '#2d1e4f'], ['#ffe066', '#f08a24', '#7a2e0e'],
];
export function placeholder(i, n) {
  const W = 640, H = i % 3 === 1 ? 800 : 480;
  const c = document.createElement('canvas'); c.width = W; c.height = H;
  const g = c.getContext('2d'), [a, b, d] = PAL[(i * 5 + (i / 6 | 0)) % PAL.length];
  let s = i * 97 + 13; const r = () => (s = (s * 16807) % 2147483647) / 2147483647;
  const sky = g.createLinearGradient(0, 0, 0, H); sky.addColorStop(0, b); sky.addColorStop(.75, a);
  g.fillStyle = sky; g.fillRect(0, 0, W, H);
  const kind = i % 4;
  g.fillStyle = 'rgba(255,255,255,.85)'; g.beginPath(); g.arc(W * (.25 + r() * .5), H * .32, 38 + r() * 26, 0, 7); g.fill();
  if (kind === 0) for (let k = 0; k < 3; k++) { // mountains
    g.fillStyle = k === 2 ? d : b; g.globalAlpha = .55 + k * .22; g.beginPath(); g.moveTo(0, H);
    for (let x = 0; x <= W; x += 80) g.lineTo(x, H * (.42 + k * .15) + (x / 80 % 2 ? -1 : 1) * (22 + r() * 50));
    g.lineTo(W, H); g.fill();
  } else if (kind === 1) for (let x = -10; x < W;) { // skyline
    const w = 46 + r() * 60, h = H * (.2 + r() * .38); g.fillStyle = d; g.fillRect(x, H - h, w, h);
    g.fillStyle = a; for (let y = H - h + 14; y < H - 12; y += 24) for (let q = x + 9; q < x + w - 12; q += 18) if (r() > .45) g.fillRect(q, y, 8, 11);
    x += w + 5;
  } else if (kind === 2) for (let k = 0; k < 5; k++) { // sea
    g.fillStyle = k % 2 ? d : b; g.globalAlpha = .5 + k * .12; g.beginPath(); g.moveTo(0, H);
    for (let x = 0; x <= W; x += 8) g.lineTo(x, H * (.52 + k * .1) + Math.sin(x / 46 + k * 1.7) * 11); g.lineTo(W, H); g.fill();
  } else { // people round a table
    g.fillStyle = d; g.fillRect(0, H * .8, W, H * .2);
    for (let k = 0; k < 4; k++) { const x = W * (.17 + k * .22), y = H * (.55 + r() * .05); g.fillStyle = k % 2 ? d : b;
      g.beginPath(); g.arc(x, y, 34, 0, 7); g.fill(); g.beginPath(); g.ellipse(x, y + 112, 58, 78, 0, 0, 7); g.fill(); }
  }
  g.globalAlpha = 1; g.fillStyle = '#fff'; g.textBaseline = 'top'; g.font = '900 76px "Noto Sans TC Variable"';
  g.shadowColor = 'rgba(0,0,0,.45)'; g.shadowBlur = 14; g.fillText(`${Math.floor(i * 12 / n) + 1}月`, 30, 22);
  return c;
}
