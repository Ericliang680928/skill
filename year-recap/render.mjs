// node render.mjs [--photos DIR] [--out FILE] [--width 1080] [--fps 30] [--music FILE] [--stills 0,1.2,3]
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import os from 'node:os';
import { spawn, execFileSync } from 'node:child_process'; import { once } from 'node:events';
import { createRequire } from 'node:module'; import { fileURLToPath } from 'node:url';
const { chromium } = createRequire(import.meta.url)('playwright');
const root = path.dirname(fileURLToPath(import.meta.url));
const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i > 0 ? process.argv[i + 1] : d; };
const photos = path.resolve(arg('photos', path.join(root, 'photos'))), out = path.resolve(arg('out', path.join(root, 'out/recap.mp4')));
const width = +arg('width', 1080), fps = +arg('fps', 30), music = arg('music'), stills = arg('stills'), jobs = +arg('jobs', Math.max(1, Math.min(4, os.cpus().length)));
fs.mkdirSync(path.dirname(out), { recursive: true });
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'recap-'));
process.on('exit', () => fs.rmSync(tmp, { recursive: true, force: true }));

// Photos become one resized jpg; clips become up to 6 s of 15 fps frames.
const files = fs.existsSync(photos) ? fs.readdirSync(photos).filter(f => /\.(jpe?g|png|webp|mp4|mov|m4v)$/i.test(f)).sort((a, b) => a.localeCompare(b, 'en', { numeric: true })).slice(0, 24) : [];
const media = files.map((f, i) => {
  const clip = /\.(mp4|mov|m4v)$/i.test(f), scale = "scale='min(900,iw)':-2";
  execFileSync('ffmpeg', ['-v', 'error', '-i', path.join(photos, f), ...(clip ? ['-t', '6', '-vf', 'fps=15,scale=480:-2'] : ['-vf', scale, '-frames:v', '1']), '-q:v', '3', path.join(tmp, `${i}_%04d.jpg`)]);
  return { frames: fs.readdirSync(tmp).filter(n => n.startsWith(i + '_')).sort().map(n => '/media/' + n) };
});
console.log(files.length ? `${files.length} photos/clips` : 'no photos found, using placeholders');

const types = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.css': 'text/css', '.woff2': 'font/woff2', '.jpg': 'image/jpeg', '.png': 'image/png' };
const server = http.createServer((req, res) => {
  const p = decodeURIComponent(new URL(req.url, 'http://x').pathname);
  if (p === '/media.json') return res.setHeader('content-type', types['.json']), res.end(JSON.stringify(media));
  const base = p.startsWith('/media/') ? tmp : root, file = path.join(base, p.startsWith('/media/') ? p.slice(7) : p === '/' ? 'index.html' : p);
  if (!file.startsWith(base + path.sep) || !fs.existsSync(file)) return res.writeHead(404).end();
  res.setHeader('content-type', types[path.extname(file)] || 'application/octet-stream'); fs.createReadStream(file).pipe(res);
}).listen(0, '127.0.0.1'); await once(server, 'listening');

// One browser per job: pages of a single browser share one software-GL process and would not run in parallel.
const browsers = [], launch = async () => { const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }); browsers.push(b); return b; };
const open = async () => {
  const page = await (await launch()).newPage(); page.on('pageerror', e => { console.error(e); process.exit(1); });
  page.on('console', m => ['error', 'warning'].includes(m.type()) && !/ReadPixels|favicon|404/.test(m.text()) && console.error(m.text()));
  await page.goto(`http://127.0.0.1:${server.address().port}/?w=${width}`); await page.waitForFunction('window.ready', null, { timeout: 180000 }); return page;
};
if (stills) {
  const page = await open();
  for (const t of stills.split(',')) fs.writeFileSync(path.join(path.dirname(out), `still_${t}.jpg`), Buffer.from(await page.evaluate(([t, f]) => grab(t, f), [+t, fps]), 'base64'));
} else {
  const pages = await Promise.all(Array.from({ length: jobs }, open)), total = Math.round(await pages[0].evaluate('DUR') * fps);
  const track = music ? path.resolve(music) : path.join(tmp, 'beat.wav');
  if (!music) execFileSync('python3', [path.join(root, 'beat.py'), track]);
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-c:v', 'mjpeg', '-framerate', String(fps), '-i', '-', '-i', track, '-map', '0:v', '-map', '1:a', '-t', String(total / fps),
    '-vf', 'scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:v', 'libx264', '-crf', '18', '-preset', 'medium', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out], { stdio: ['pipe', 'inherit', 'inherit'] });
  const done = new Map(); let next = 0, write = 0; const t0 = Date.now();
  await Promise.all(pages.map(async page => {
    while (next < total) {
      const n = next++; done.set(n, Buffer.from(await page.evaluate(([t, f]) => grab(t, f), [n / fps, fps]), 'base64'));
      while (done.has(write)) { const b = done.get(write); done.delete(write); write++; if (!ff.stdin.write(b)) await once(ff.stdin, 'drain'); if (write % 30 === 0) console.log(`${write}/${total}  ${((Date.now() - t0) / 1000).toFixed(0)}s`); }
    }
  }));
  ff.stdin.end(); const [code] = await once(ff, 'close'); if (code) process.exit(code); console.log(out);
}
await Promise.all(browsers.map(b => b.close())); server.close();
