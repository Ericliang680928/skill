// 本機伺服器與 Netlify 共用的請求處理(標準 Request → Response)。
import { isLoggedIn, login, loginPage } from './auth.mjs';
import { fetchMedia, fetchPost, UserError } from './core.mjs';

const EXT = { 'image/jpeg': 'jpg', 'image/png': 'png', 'image/webp': 'webp', 'image/heic': 'heic', 'image/gif': 'gif', 'video/mp4': 'mp4' };
const json = (status, body) => Response.json(body, { status, headers: { 'cache-control': 'no-store' } });

/** password 為 null 時不需登入(只給本機用);page() 回傳首頁的 Response。 */
export async function handle(req, { password, page, fetchImpl = fetch }) {
  try {
    const { pathname, searchParams: q } = new URL(req.url);
    if (password !== null) {
      if (req.method === 'POST' && pathname === '/login') return await login(req, password);
      if (!(await isLoggedIn(req, password))) {
        return pathname.startsWith('/api/') ? json(401, { error: '請先登入' }) : loginPage();
      }
    }
    if (req.method !== 'GET') return json(405, { error: '不支援的方法' });
    if (pathname === '/') {
      const res = await page();
      const headers = new Headers(res.headers);
      headers.set('cache-control', 'no-store');
      headers.set('x-robots-tag', 'noindex');
      return new Response(res.body, { status: res.status, headers });
    }
    if (pathname === '/login') return new Response(null, { status: 303, headers: { location: '/' } });
    if (pathname === '/api/post') return json(200, await fetchPost(q.get('url'), fetchImpl));
    if (pathname === '/api/media') return await media(req, q, fetchImpl);
    return json(404, { error: '找不到頁面' });
  } catch (e) {
    if (e instanceof UserError) return json(e.status, { error: e.message });
    console.error(e);
    return json(500, { error: '伺服器發生錯誤' });
  }
}

async function media(req, q, fetchImpl) {
  const up = await fetchMedia(q.get('url'), req.headers.get('range'), fetchImpl);
  const type = up.headers.get('content-type').split(';')[0];
  const headers = {
    'content-type': type, 'cache-control': 'private, max-age=3600',
    'x-content-type-options': 'nosniff', 'content-security-policy': "default-src 'none'; sandbox",
  };
  for (const h of ['content-length', 'content-range', 'accept-ranges']) {
    if (up.headers.has(h)) headers[h] = up.headers.get(h);
  }
  if (q.has('name')) {
    const name = q.get('name').replace(/[^\w.-]/g, '_').slice(0, 100) || 'threads';
    headers['content-disposition'] = `attachment; filename="${name}.${EXT[type] ?? 'bin'}"`;
  }
  return new Response(up.body, { status: up.status, headers });
}
