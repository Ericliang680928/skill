// Synthesised 120 bpm bed whose hits line up with the cuts in scene.js (browser version of beat.py).
export const SR = 44100;
export function beat(DUR = 9) {
  const n = SR * DUR, L = new Float32Array(n), R = new Float32Array(n);
  let seed = 7; const noise = len => Float32Array.from({ length: len }, () => { // roughly gaussian
    let s = 0; for (let k = 0; k < 6; k++) s += (seed = (seed * 16807) % 2147483647) / 2147483647; return (s - 3) * 1.41; });
  const make = (d, f) => Float32Array.from({ length: Math.floor(d * SR) }, (_, i) => f(i / SR, i));
  const box = (x, k) => { const o = new Float32Array(x.length); let s = 0; const h = k >> 1; for (let i = 0; i < x.length + h; i++) { if (i < x.length) s += x[i]; if (i >= k) s -= x[i - k]; if (i >= h) o[i - h] = s / k; } return o; };
  const low = (x, k) => box(box(x, k), k);
  const add = (t, s, g = 1, pan = 0) => { const i0 = Math.floor(t * SR), l = g * (1 - Math.max(pan, 0)), r = g * (1 + Math.min(pan, 0)); for (let i = 0; i < s.length && i0 + i < n; i++) { L[i0 + i] += s[i] * l; R[i0 + i] += s[i] * r; } };
  const sin = x => Math.sin(2 * Math.PI * x), exp = Math.exp, hz = m => 440 * 2 ** ((m - 69) / 12);
  const kick = make(.38, t => sin(46 * t + 5.2 * (1 - exp(-t * 26))) * exp(-t * 9)), boom = make(1.5, t => sin(38 * t + 6 * (1 - exp(-t * 14))) * exp(-t * 3));
  const hat = (d = .05) => { const x = noise(Math.floor(d * SR)), y = low(x, 5); return x.map((v, i) => (v - y[i]) * exp(-i / SR * 90)); };
  const clap = () => { const x = noise(Math.floor(.2 * SR)), a = low(x, 3), b = low(x, 24); return a.map((v, i) => (v - b[i]) * exp(-i / SR * 24)); };
  const whoosh = d => { const x = noise(Math.floor(d * SR)), a = low(x, 40), b = low(x, 8); return x.map((v, i) => { const m = i / x.length; return (a[i] * (1 - m) * 3 + (v - b[i]) * m * .5) * m ** 2.2 * Math.min(1, (1 - m) * 60); }); };
  const pluck = f => make(.7, t => [1, 2, 3].reduce((s, k) => s + sin(f * k * t) * exp(-t * (5 + 3 * k)) / k, 0) * Math.min(1, t * 300));
  const pad = (notes, d) => make(d, t => { let s = 0; for (const f of notes) for (const q of [.9975, 1.0025]) s += sin(f * q * t) + .3 * sin(2 * f * q * t); return s * Math.min(1, t / .25) * Math.min(1, (d - t) / .25) / notes.length; });
  const CH = [[57, 60, 64, 67], [53, 57, 60, 64], [60, 64, 67, 71], [55, 59, 62, 67]];
  for (let i = 0; i < 5; i++) { const c = CH[i % 4], d = i < 4 ? 2.2 : 1; add(i * 2, pad(c.map(hz), d), .1); if (i) { const f = hz(c[0] - 24); add(i * 2, make(d, t => sin(f * t) * exp(-t * .9)), .2); } }
  for (let b = 1.5; b < 5; b += .5) add(b, kick, .75);
  for (let k = 0, b = 1.5; b < 6; b += .125, k++) add(b, hat(), k % 2 ? .1 : .17, k % 2 ? .3 : -.3);
  for (const b of [2, 3, 4, 5]) add(b, clap(), .5);
  for (let k = 0, b = 1.5; b < 8.5; b += .25, k++) add(b, pluck(hz(CH[Math.floor(b / 2) % 4][[0, 2, 1, 3][k % 4]] + 12)), .11, k % 2 ? .5 : -.5);
  add(.15, whoosh(.85), .55); add(1, boom, .8); add(1, clap(), .5);
  for (let k = 0; k < 24; k++) add(5.42 + k / 24 * .6, hat(.03), .3, Math.sin(k * 2.4) * .7); // clips snapping into the timeline
  add(4.9, whoosh(1.1), .3); add(6.2, whoosh(1.2), .6); add(7.4, boom, .75); add(7.4, clap(), .35);
  let peak = 0; for (const c of [L, R]) for (let i = 0; i < n; i++) { c[i] = Math.tanh(c[i] * 1.1); peak = Math.max(peak, Math.abs(c[i])); }
  const f = .25 * SR; for (const c of [L, R]) for (let i = 0; i < n; i++) c[i] *= .89 / peak * Math.min(1, (n - i) / f);
  return [L, R];
}
