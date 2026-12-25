#!/usr/bin/env python3
"""把 slides.html（只有內容）打包成可離線播放的單檔 HTML 簡報。只用 Python 標準函式庫。

用法：python3 build.py slides.html -o 簡報.html [--theme sky] [--fonts embed|system]
"""
import argparse
import base64
import html
import mimetypes
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
THEMES = ["sky", "terrazzo", "ironwork", "nightmarket", "tea", "ticket"]
HEAD_FONT = {"ironwork": ("Noto Serif TC", "900"), "tea": ("LXGW WenKai TC", "700")}
LAYOUTS = {"cover", "section", "agenda", "statement", "points", "two", "figure", "full", "stats", "bars",
           "steps", "timeline", "table", "quote", "people", "closing"}
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"

# 只收繁體文章不會用到的簡體字；「后里台干划据」等兩邊都有的字不列入
SIMPLIFIED = set("们这为个国来时说对发会过还进动现实问间关开学长见经业东车马鸟鱼门书买卖听读写应该让认识谁请谢语话课"
                 "电脑网络页级线条纸红绿蓝银钱铁钟错报纪约结给统继续总够岁龙头颜题额饭馆饮营养医药护术权观规视觉"
                 "计设备讲论评证词试译诉调谈负责费资质赛赢输转轮软较边达迁运远连选递逻释针锁键阅队阳阴阶际陆险随"
                 "难双显响顶项顺须预领频风飞验体价优伤众传华单卫历压厂厅参变叶号吗员围图团场坏块声处备够夺奖妇孙宝"
                 "审宽宾导将尔层属岛币师带帮广庆库庙异弃张弹归录忆态怀战户执扩扫担损换敌断无旧显晓暂机杀杂权极构")
TERMS = {"視頻": "影片", "信息": "資訊／訊息", "網絡": "網路", "軟件": "軟體", "硬件": "硬體", "屏幕": "螢幕", "鼠標": "滑鼠",
         "默認": "預設", "打印": "列印", "短信": "簡訊", "互聯網": "網際網路／網路", "幻燈片": "投影片", "文檔": "文件",
         "鏈接": "連結", "激光": "雷射", "反饋": "回饋", "創建": "建立", "移動端": "行動裝置", "人工智能": "人工智慧",
         "服務器": "伺服器", "數據庫": "資料庫", "二維碼": "QR Code", "點擊": "點選", "立馬": "馬上", "早上好": "早安",
         "賦能": "（換成具體說法）", "抓手": "（換成具體說法）", "閉環": "（換成具體說法）"}


def warn(msg):
    print("⚠️  " + msg, file=sys.stderr)


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def data_uri(raw, mime):
    return f"data:{mime};base64,{base64.b64encode(raw).decode()}"


def inline_assets(src, base):
    """把本機圖片（src、CSS url()）換成 data URI；遠端資源直接報錯，避免成品離線時破圖。"""
    def load(ref):
        ref = html.unescape(ref)
        if ref.startswith(("data:", "#")):
            return None
        if re.match(r"(https?:)?//", ref):
            sys.exit(f"錯誤：引用了遠端資源 {ref}\n請先下載到 slides.html 旁邊再引用，並確認有使用權。")
        path = base / urllib.parse.unquote(ref)
        if not path.is_file():
            sys.exit(f"錯誤：找不到檔案 {path}")
        raw = path.read_bytes()
        if len(raw) > 1_500_000:
            warn(f"{path.name} 有 {len(raw) / 1e6:.1f} MB，建議先縮到寬 1920px 以內的 JPG／WebP")
        return data_uri(raw, mimetypes.guess_type(path.name)[0] or "application/octet-stream")

    def attr(m):
        uri = load(m[3])
        return f"{m[1]}{m[2]}{uri}{m[2]}" if uri else m[0]

    def css(m):
        uri = load(m[2])
        return f'url({m[1]}{uri}{m[1]})' if uri else m[0]

    src = re.sub(r"""(<(?:img|video|audio|source)\b[^>]*?\s(?:src|poster)=)(["'])(.*?)\2""", attr, src, flags=re.I | re.S)
    return re.sub(r"""url\((["']?)(?!data:|#)([^"')]+)\1\)""", css, src)


def embed_fonts(chars, theme):
    """向 Google Fonts 索取只含用到字元的子集（排序去重後的字元，不含原文順序）並內嵌。"""
    jobs = [("Noto Sans TC", w) for w in (["400", "700"] if theme in HEAD_FONT else ["400", "700", "900"])]
    if theme in HEAD_FONT:
        jobs.append(HEAD_FONT[theme])
    chars = sorted(chars)
    out = []
    for family, weight in jobs:
        for i in range(0, len(chars), 300):
            part = chars[i:i + 300]
            q = urllib.parse.urlencode({"family": f"{family}:wght@{weight}", "text": "".join(part)})
            css = fetch("https://fonts.googleapis.com/css2?" + q).decode()
            urls = re.findall(r"url\((https://[^)]+)\)", css)
            if len(urls) != 1:
                raise RuntimeError(f"{family} 回傳 {len(urls)} 個字型檔，預期 1 個")
            rng = ",".join(f"U+{ord(c):X}" for c in part)
            out.append(f'@font-face{{font-family:"{family}";font-weight:{weight};font-display:block;'
                       f"src:url({data_uri(fetch(urls[0]), 'font/woff2')}) format('woff2');unicode-range:{rng}}}")
    return "\n".join(out)


def lint(text, src):
    bad = sorted(set(text) & SIMPLIFIED)
    if bad:
        warn("疑似簡體字：" + " ".join(bad))
    for t, fix in TERMS.items():
        if t in text:
            warn(f"用語「{t}」→ 台灣慣用「{fix}」")
    half = re.findall(r"[\u4e00-\u9fff][,;:?!][^\n]{0,6}", text)
    if half:
        warn("中文後面用了半形標點：" + "、".join(half[:5]))
    for i, cls in enumerate(re.findall(r"""<section\b[^>]*class=["']([^"']*)""", src), 1):
        if "s" not in cls.split() or not LAYOUTS & set(cls.split()):
            warn(f"第 {i} 頁 class=\"{cls}\" 需要 s 加一個版型名稱")


def main():
    ap = argparse.ArgumentParser(description="打包繁體中文單檔 HTML 簡報")
    ap.add_argument("source", type=Path)
    ap.add_argument("-o", "--out", type=Path, required=True)
    ap.add_argument("--theme", choices=THEMES, help="覆寫 slides.html 內的 theme")
    ap.add_argument("--fonts", choices=["embed", "system"], default="embed")
    a = ap.parse_args()

    if a.out.resolve() == a.source.resolve():
        sys.exit("錯誤：輸出檔不能和來源檔相同")
    src = a.source.read_text(encoding="utf-8-sig")
    meta = dict(re.findall(r"^\s*(title|theme):\s*(.+?)\s*$", (re.match(r"\s*<!--(.*?)-->", src, re.S) or ["", ""])[1], re.M))
    theme = a.theme or meta.get("theme", "sky")
    if theme not in THEMES:
        sys.exit(f"錯誤：沒有主題 {theme}，可用：{'、'.join(THEMES)}")
    src = re.sub(r"<!--.*?-->", "", src, flags=re.S).strip()
    n = len(re.findall(r"<section\b", src))
    if not n:
        sys.exit("錯誤：slides.html 裡沒有任何 <section>")

    visible = re.sub(r"<(style|script)\b.*?</\1>", "", src, flags=re.S | re.I)
    text = html.unescape(re.sub(r"<[^>]+>", "", visible))
    lint(text, src)

    fonts = ""
    if a.fonts == "embed":
        chars = {c for c in text if c.isprintable()} | set(map(chr, range(32, 127)))
        try:
            fonts = embed_fonts(chars, theme)
        except Exception as e:  # 沒網路仍要能產出，改用系統字型
            warn(f"字型內嵌失敗（{e}），改用系統字型；不同電腦的字型可能不同")

    title = html.escape(meta.get("title", a.source.stem))
    css = (ASSETS / "themes.css").read_text("utf-8") + (ASSETS / "base.css").read_text("utf-8")
    js = (ASSETS / "deck.js").read_text("utf-8")
    page = f"""<!DOCTYPE html>
<html lang="zh-Hant-TW" data-theme="{theme}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<style>{fonts}
{css}</style>
</head>
<body>
<main id="deck">
{inline_assets(src, a.source.resolve().parent)}
</main>
<script>{js}</script>
</body>
</html>
"""
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(page, encoding="utf-8")
    print(f"✅ {a.out}（{n} 頁，主題 {theme}，{a.out.stat().st_size / 1e6:.2f} MB，字型：{'已內嵌' if fonts else '系統字型'}）")


if __name__ == "__main__":
    main()
