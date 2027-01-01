import http from 'node:http';
import { readFile } from 'node:fs/promises';
import { Readable } from 'node:stream';
import { pipeline } from 'node:stream/promises';
import { fileURLToPath } from 'node:url';
import { fetchMedia, fetchPost, UserError } from './core.mjs';

const INDEX = new URL('./public/index.html', import.meta.url);
const EXT = { 'image/jpeg': 'jpg', 'image/png': 'png', 'image/webp': 'webp', 'image/heic': 'heic', 'image/gif': 'gif', 'video/mp4': 'mp4' };

export function createServer(fetchImpl = fetch) {
  return http.createServer(async (req, res) => {
    const json = (status, body) => {
      res.writeHead(status, { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store' });
      res.end(JSON.stringify(body));
    };
    try {
      const { pathname, searchParams: q } = new URL(req.url, 'http://localhost');
      if (req.method !== 'GET') return json(405, { error: '不支援的方法' });
      if (pathname === '/') {
        res.writeHead(200, { 'content-type': 'text/html; charset=utf-8' });
        return res.end(await readFile(INDEX));
      }
      if (pathname === '/api/post') return json(200, await fetchPost(q.get('url'), fetchImpl));
      if (pathname === '/api/media') {
        const up = await fetchMedia(q.get('url'), req.headers.range, fetchImpl);
        const type = up.headers.get('content-type').split(';')[0];
        const headers = { 'content-type': type, 'x-content-type-options': 'nosniff', 'content-security-policy': "default-src 'none'; sandbox" };
        for (const h of ['content-length', 'content-range', 'accept-ranges']) {
          if (up.headers.has(h)) headers[h] = up.headers.get(h);
        }
        if (q.has('name')) {
          const name = q.get('name').replace(/[^\w.-]/g, '_').slice(0, 100) || 'threads';
          headers['content-disposition'] = `attachment; filename="${name}.${EXT[type] ?? 'bin'}"`;
        }
        res.writeHead(up.status, headers);
        return await pipeline(Readable.fromWeb(up.body), res);
      }
      json(404, { error: '找不到頁面' });
    } catch (e) {
      if (res.headersSent) return res.destroy(); // 傳到一半中斷(例如使用者關掉預覽)
      if (!(e instanceof UserError)) console.error(e);
      json(e instanceof UserError ? e.status : 500, { error: e instanceof UserError ? e.message : '伺服器發生錯誤' });
    }
  });
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const port = Number(process.env.PORT) || 3000;
  const host = process.env.HOST || '127.0.0.1';
  createServer().listen(port, host, () => console.log(`Threads 下載器:http://${host}:${port}`));
}
