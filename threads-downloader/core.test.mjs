import test from 'node:test';
import assert from 'node:assert/strict';
import { assertCdnUrl, extractPost, fetchPost, parsePostUrl } from './core.mjs';
import { createServer } from './server.mjs';

const CDN = 'https://scontent-tpe1-1.cdninstagram.com/';
const img = (n, w = 1080) => ({ candidates: [{ url: `${CDN}${n}-s.jpg`, width: 320, height: 400 }, { url: `${CDN}${n}.jpg`, width: w, height: 1350 }] });
const post = (code, extra) => ({ code, user: { username: 'eric' }, caption: { text: '哈囉' }, ...extra });
const page = (...posts) => `<script type="application/json" data-sjs>${JSON.stringify({ a: [{ thread_items: posts.map((p) => ({ post: p })) }] })}</script>`;
const mixed = post('ABC_1-x', { carousel_media: [{ image_versions2: img('one') }, { image_versions2: img('two'), video_versions: [{ url: `${CDN}two.mp4` }] }] });
const html = page(mixed, post('REPLY', { image_versions2: img('reply') }));

test('網址格式', () => {
  for (const u of ['https://www.threads.net/@a.b_c/post/ABC_1-x?xmt=1', 'threads.com/@a.b_c/post/ABC_1-x/', 'ABC_1-x', '看這篇 https://www.threads.com/t/ABC_1-x 很讚'])
    assert.equal(parsePostUrl(u).code, 'ABC_1-x');
  for (const u of ['', 'https://example.com/@a/post/x', 'https://www.threads.com/@a']) assert.throws(() => parsePostUrl(u));
});
test('取最大圖、輪播混合影片,不混入回覆', () => {
  const r = extractPost(html, 'ABC_1-x');
  assert.deepEqual(r.media.map((m) => [m.type, m.url]), [['image', `${CDN}one.jpg`], ['video', `${CDN}two.mp4`]]);
  assert.equal(extractPost(html, 'NOPE'), null);
});
test('分享短連結:跟隨轉址,失效或轉往站外時拒絕', async () => {
  const via = (headers) => async (u) => String(u).includes('/share/') ? new Response(null, { status: 302, headers }) : new Response(html);
  const url = 'https://www.threads.com/share/BATZ';
  assert.equal((await fetchPost(url, via({ location: 'https://www.threads.com/@eric/post/ABC_1-x?x=1' }))).code, 'ABC_1-x');
  await assert.rejects(fetchPost(url, via({})), /失效/);
  await assert.rejects(fetchPost(url, via({ location: 'https://evil.com/' })));
});
test('純文字貼文回報沒有媒體', () =>
  assert.rejects(fetchPost('threads.com/t/T1', async () => new Response(page(post('T1')))), /沒有圖片或影片/));
test('代理只接受 Meta CDN', () => {
  assertCdnUrl(CDN + 'x.jpg');
  for (const u of ['http://a.fbcdn.net/x', 'https://fbcdn.net.evil.com/x', 'https://evilfbcdn.net/x', 'https://127.0.0.1/', 'https://a.fbcdn.net:8443/x', 'x'])
    assert.throws(() => assertCdnUrl(u));
});
test('伺服器:解析、下載、Range、拒絕', async (t) => {
  const fake = async (u, o) => String(u).includes('threads.com') ? new Response(html)
    : new Response('abc', { status: o.headers.range ? 206 : 200, headers: { 'content-type': 'image/jpeg', ...(o.headers.range && { 'content-range': 'bytes 0-2/9' }) } });
  const s = createServer(fake).listen(0, '127.0.0.1');
  t.after(() => s.close());
  await new Promise((r) => s.once('listening', r));
  const base = `http://127.0.0.1:${s.address().port}`;
  assert.equal((await (await fetch(`${base}/api/post?url=threads.com/t/ABC_1-x`)).json()).media.length, 2);
  const dl = await fetch(`${base}/api/media?name=a"b&url=${CDN}one.jpg`);
  assert.equal(dl.headers.get('content-disposition'), 'attachment; filename="a_b.jpg"');
  assert.equal(await dl.text(), 'abc');
  const part = await fetch(`${base}/api/media?url=${CDN}one.jpg`, { headers: { range: 'bytes=0-2' } });
  assert.equal(part.status, 206); await part.text();
  assert.equal((await fetch(`${base}/api/media?url=https://example.com/`)).status, 403);
});
