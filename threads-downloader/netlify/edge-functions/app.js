import { MIN_PASSWORD } from '../../auth.mjs';
import { handle } from '../../handler.mjs';

export default async (req, context) => {
  const password = Netlify.env.get('APP_PASSWORD') ?? '';
  // 沒設定密碼就整站關閉,不會意外公開。
  if (password.length < MIN_PASSWORD) {
    return new Response(`請在 Netlify 設定 APP_PASSWORD(至少 ${MIN_PASSWORD} 個字元)後重新部署`, { status: 503, headers: { 'content-type': 'text/plain; charset=utf-8' } });
  }
  return handle(req, { password, page: () => context.next() });
};

// 刻意攔截所有路徑:整站都要登入。
export const config = { path: '/*' };
