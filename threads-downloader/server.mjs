import http from 'node:http';
import { readFile } from 'node:fs/promises';
import { Readable } from 'node:stream';
import { pipeline } from 'node:stream/promises';
import { fileURLToPath } from 'node:url';
import { MIN_PASSWORD } from './auth.mjs';
import { handle } from './handler.mjs';

const INDEX = new URL('./public/index.html', import.meta.url);
const page = async () => new Response(await readFile(INDEX), { headers: { 'content-type': 'text/html; charset=utf-8' } });

export function createServer({ fetchImpl = fetch, password = null } = {}) {
  return http.createServer(async (req, res) => {
    try {
      const hasBody = !['GET', 'HEAD'].includes(req.method);
      const request = new Request(new URL(req.url, 'http://localhost'), {
        method: req.method, headers: new Headers(Object.entries(req.headers).map(([k, v]) => [k, String(v)])),
        ...(hasBody && { body: Readable.toWeb(req), duplex: 'half' }),
      });
      const out = await handle(request, { password, page, fetchImpl });
      res.writeHead(out.status, Object.fromEntries(out.headers));
      if (out.body) await pipeline(Readable.fromWeb(out.body), res); else res.end();
    } catch { res.destroy(); } // 多半是使用者中途關掉預覽或下載
  });
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const port = Number(process.env.PORT) || 3000;
  const host = process.env.HOST || '127.0.0.1';
  const password = process.env.APP_PASSWORD || null;
  if (password ? password.length < MIN_PASSWORD : host !== '127.0.0.1') {
    console.error(`對外開放時必須設定 APP_PASSWORD,且至少 ${MIN_PASSWORD} 個字元`);
    process.exit(1);
  }
  createServer({ password }).listen(port, host, () => console.log(`Threads 下載器:http://${host}:${port}`));
}
