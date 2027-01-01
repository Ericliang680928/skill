// 單一共用密碼登入。cookie 以密碼簽章,所以換密碼會讓所有裝置登出。
const COOKIE = 'session';
const DAYS = 30;
export const MIN_PASSWORD = 12;
const enc = new TextEncoder();
const hex = (buf) => [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, '0')).join('');
const key = (secret) => crypto.subtle.importKey('raw', enc.encode(secret), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
const sign = async (secret, text) => hex(await crypto.subtle.sign('HMAC', await key(secret), enc.encode(text)));

// 先各自雜湊再比對,回應時間不會洩漏猜對了幾個字元。
async function same(a, b) {
  const salt = crypto.randomUUID();
  return (await sign(salt, a)) === (await sign(salt, b));
}

export async function isLoggedIn(req, password) {
  const token = (req.headers.get('cookie') ?? '').match(new RegExp(`(?:^|;\\s*)${COOKIE}=(\\d+)\\.([0-9a-f]{64})(?:;|$)`));
  return !!token && Number(token[1]) > Date.now() && same(token[2], await sign(password, `session:${token[1]}`));
}

export async function login(req, password) {
  const form = await req.formData().catch(() => null);
  if (!(await same(String(form?.get('password') ?? ''), password))) return loginPage('密碼不正確');
  const expires = Date.now() + DAYS * 86_400_000;
  const secure = new URL(req.url).protocol === 'https:' ? '; Secure' : '';
  return new Response(null, { status: 303, headers: {
    location: '/', 'cache-control': 'no-store',
    'set-cookie': `${COOKIE}=${expires}.${await sign(password, `session:${expires}`)}; Path=/; HttpOnly; SameSite=Lax; Max-Age=${DAYS * 86_400}${secure}`,
  } });
}

export const loginPage = (error = '') => new Response(`<!doctype html>
<html lang="zh-Hant"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>登入</title>
<style>
:root{color-scheme:light dark;--bg:#f6f5f1;--fg:#1c1d1a;--card:#fff;--line:#d9d8d0;--accent:#1f5c45;--on:#fff;--err:#a3291c}
@media(prefers-color-scheme:dark){:root{--bg:#161815;--fg:#eceae2;--card:#20231f;--line:#383c35;--accent:#8fd0b1;--on:#10261c;--err:#ff9d8f}}
*{box-sizing:border-box}body{margin:0;min-height:100svh;display:grid;place-items:center;padding:16px;background:var(--bg);color:var(--fg);font:16px/1.6 system-ui,"Noto Sans TC","PingFang TC",sans-serif}
form{width:min(340px,100%);display:grid;gap:12px}label{font-weight:600}p{margin:0;color:var(--err)}
input,button{font:inherit;padding:12px 14px;border-radius:8px;width:100%}input{border:1px solid var(--line);background:var(--card);color:inherit}
button{border:0;background:var(--accent);color:var(--on);font-weight:600;cursor:pointer}:focus-visible{outline:3px solid var(--accent);outline-offset:2px}
</style>
<form method="post" action="/login"><label for="p">請輸入密碼</label>
<input id="p" name="password" type="password" autocomplete="current-password" required autofocus>
${error && `<p role="alert">${error}</p>`}<button>登入</button></form></html>`,
{ status: 401, headers: { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'no-store', 'x-robots-tag': 'noindex' } });
