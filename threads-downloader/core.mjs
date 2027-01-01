// 貼文網址 → 媒體清單。沒有任何外部套件。
const POST_HOSTS = new Set(['threads.net', 'www.threads.net', 'threads.com', 'www.threads.com']);
const CDN_SUFFIXES = ['.cdninstagram.com', '.fbcdn.net'];
const TIMEOUT_MS = 20_000;

export class UserError extends Error {
  constructor(message, status = 400) { super(message); this.status = status; }
}

/** 接受網址、夾雜文字的分享內容或單獨的貼文代碼,回傳 { code, user } 或 { share }。 */
export function parsePostUrl(input) {
  const text = String(input ?? '').trim();
  if (/^[\w-]{5,32}$/.test(text)) return { user: null, code: text };
  const raw = text.match(/(?:https?:\/\/)?(?:www\.)?threads\.(?:net|com)\/[^\s<>"']+/i)?.[0];
  if (!raw) throw new UserError('請貼上 Threads 貼文網址或代碼');
  let url;
  try { url = new URL(/^https?:/i.test(raw) ? raw : `https://${raw}`); } catch { throw new UserError('網址格式不正確'); }
  if (!POST_HOSTS.has(url.hostname)) throw new UserError('只支援 threads.net / threads.com');
  const share = url.pathname.match(/^\/share\/([\w-]+)/);
  if (share) return { share: share[1] };
  const m = url.pathname.match(/^\/(?:@([\w.]+)\/post|t)\/([\w-]+)/);
  if (!m) throw new UserError('這不是單篇貼文的網址(應為 /@帳號/post/代碼)');
  return { user: m[1] ?? null, code: m[2] };
}

/** 只允許 Meta 的 CDN,避免下載代理被拿去連其他主機。 */
export function assertCdnUrl(value) {
  let url;
  try { url = new URL(value); } catch { throw new UserError('媒體網址不正確'); }
  const ok = url.protocol === 'https:' && !url.port && !url.username &&
    CDN_SUFFIXES.some((s) => url.hostname.endsWith(s));
  if (!ok) throw new UserError('不允許的媒體來源', 403);
  return url;
}

const largest = (list) => [...(list ?? [])].filter((c) => c?.url)
  .sort((a, b) => (b.width ?? 0) * (b.height ?? 0) - (a.width ?? 0) * (a.height ?? 0))[0];

function mediaOf(node) {
  const image = largest(node.image_versions2?.candidates);
  const video = largest(node.video_versions);
  // 尺寸只報檔案本身的:original_width 是上傳時的尺寸,影片檔通常已被 Threads 縮小。
  const size = (f) => ({ width: f.width ?? null, height: f.height ?? null });
  if (video) return { type: 'video', url: video.url, thumb: image?.url ?? null, ...size(video) };
  if (image) return { type: 'image', url: image.url, thumb: image.url, ...size(image) };
  return null;
}

const mediaList = (post) =>
  (post.carousel_media?.length ? post.carousel_media : [post]).map(mediaOf).filter(Boolean);

/** 從頁面內嵌的 JSON 找出指定代碼的貼文;回覆、引用、推薦貼文都不會混進來。 */
export function extractPost(html, code) {
  const found = [];
  for (const [, text] of html.matchAll(/<script\b[^>]*type="application\/json"[^>]*>([\s\S]*?)<\/script>/g)) {
    if (!text.includes(code)) continue;
    let root;
    try { root = JSON.parse(text); } catch { continue; }
    const stack = [root];
    while (stack.length) {
      const node = stack.pop();
      if (!node || typeof node !== 'object') continue;
      if (node.code === code && node.user) found.push(node);
      stack.push(...Object.values(node));
    }
  }
  if (!found.length) return null;
  // 同一篇可能出現多次(有的只有摘要),取媒體最完整的那份。
  const post = found.sort((a, b) => mediaList(b).length - mediaList(a).length)[0];
  return {
    code,
    user: post.user.username ?? null,
    text: post.caption?.text ?? '',
    takenAt: post.taken_at ?? null,
    media: mediaList(post),
  };
}

async function getPage(path, redirect, fetchImpl) {
  let res;
  try {
    res = await fetchImpl(`https://www.threads.com${path}`, {
      redirect,
      signal: AbortSignal.timeout(TIMEOUT_MS),
      // 有這組導覽標頭,Threads 才會回傳已含貼文資料的 HTML。
      headers: {
        'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
        accept: 'text/html,application/xhtml+xml',
        'accept-language': 'zh-TW,zh;q=0.9,en;q=0.8',
        'sec-fetch-dest': 'document', 'sec-fetch-mode': 'navigate', 'sec-fetch-site': 'none',
      },
    });
  } catch { throw new UserError('連不上 Threads,請稍後再試', 502); }
  if (res.status === 404) throw new UserError('找不到這篇貼文', 404);
  if (res.status === 429) throw new UserError('Threads 暫時限制了請求次數,請稍後再試', 429);
  if (res.status >= 400) throw new UserError(`Threads 回應錯誤(${res.status})`, 502);
  return res;
}

export async function fetchPost(input, fetchImpl = fetch) {
  let target = parsePostUrl(input);
  if (target.share) {
    // App 的分享短連結只是轉址,從 Location 取得真正的貼文網址。
    const res = await getPage(`/share/${target.share}`, 'manual', fetchImpl);
    const location = res.headers.get('location');
    if (!location) throw new UserError('這個分享連結已失效', 404);
    target = parsePostUrl(new URL(location, 'https://www.threads.com').href);
    if (target.share) throw new UserError('無法解析這個分享連結', 404);
  }
  const { code, user } = target;
  const res = await getPage(user ? `/@${user}/post/${code}` : `/t/${code}`, 'follow', fetchImpl);
  const post = extractPost(await res.text(), code);
  if (!post) throw new UserError('讀不到貼文內容:可能是私人、已刪除、需要登入,或 Threads 改版了', 404);
  if (!post.media.length) throw new UserError('這篇貼文沒有圖片或影片', 404);
  return post;
}

/** 串流轉送 CDN 檔案;支援 Range,影片預覽才能拖曳。 */
export async function fetchMedia(value, range, fetchImpl = fetch) {
  const url = assertCdnUrl(value);
  let res;
  try { res = await fetchImpl(url, { redirect: 'error', headers: range ? { range } : {} }); }
  catch { throw new UserError('下載媒體失敗', 502); }
  if (!res.ok) throw new UserError('媒體連結已過期,請重新解析貼文', 502);
  if (!/^(image|video)\//.test(res.headers.get('content-type') ?? '')) throw new UserError('來源不是圖片或影片', 502);
  return res;
}
