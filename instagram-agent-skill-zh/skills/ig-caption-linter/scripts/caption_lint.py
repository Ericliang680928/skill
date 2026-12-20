#!/usr/bin/env python3
"""Instagram 中文文案檢查器(純 Python 標準庫,不需 API key、不連網)。

用法:
    python3 caption_lint.py caption.txt
    echo "文案..." | python3 caption_lint.py -
    python3 caption_lint.py caption.txt --json
    python3 caption_lint.py caption.txt --sponsored     # 這是業配/合作貼文

檢查項目:
  1. 第一行(鉤子)是否過長 —— 動態牆只會顯示前面一小段,其餘被「…更多」折疊
  2. 主題標籤數量
  3. 表情符號是否過量
  4. AI 腔 / 空話片語
  5. 驚嘆號與全形標點濫用
  6. 誇大、保證、療效等高風險用語
  7. 業配/合作字眼卻沒有揭露標示
  8. 是否有行動呼籲(CTA)
  9. 段落是否過長、缺少換行

退出碼:0 = 無「錯誤」級問題;1 = 有錯誤;2 = 用法錯誤。
這些門檻是經驗法則,不是 Instagram 官方規則。
"""
from __future__ import annotations

import argparse
import json
import re
import sys

# 動態牆折疊前大致可見的字數(經驗值,實際依裝置與字體而異)
HOOK_SOFT_LIMIT = 30
HOOK_HARD_LIMIT = 50
MAX_HASHTAGS = 5
MAX_EMOJI = 8
MAX_PARAGRAPH_CHARS = 120

# AI 腔 / 空話:出現就很像模板文案。humanizer skill 共用這份清單。
AI_PHRASES = [
    "在這個快節奏的時代", "在當今社會", "隨著科技的發展", "隨著時代的發展",
    "讓我們一起", "讓我們來", "不可否認", "值得一提的是", "值得注意的是",
    "總而言之", "綜上所述", "總的來說", "由此可見", "毫無疑問",
    "賦能", "打造專屬", "全方位", "一站式", "深度解析", "干貨滿滿", "乾貨滿滿",
    "你是否也", "你是否曾", "是不是也", "相信大家都", "相信你一定",
    "無論你是", "不管你是", "從今天起", "開啟你的", "邁向成功",
    "解鎖", "不容錯過", "千萬不要錯過", "必看", "收藏起來慢慢看",
    "這篇文章將", "本文將", "接下來我將", "希望對你有幫助", "希望這篇",
    "讓你輕鬆", "輕鬆掌握", "一次搞懂", "徹底改變", "顛覆你的認知",
]

# 高風險用語:涉及療效、保證、極限詞,台灣廣告相關法規(如醫療、食品、化粧品廣告)可能有疑慮。
RISK_PHRASES = [
    "保證", "100%", "百分之百", "絕對有效", "根治", "治癒", "療效", "治療",
    "消除皺紋", "瘦身保證", "包瘦", "零風險", "穩賺", "穩賠不賺", "最有效",
    "第一名", "全台第一", "史上最", "唯一", "神藥", "秒殺", "永久", "不復發",
]

SPONSOR_WORDS = ["業配", "合作", "贊助", "廣告", "邀約", "試用", "品牌方", "折扣碼", "優惠碼"]
DISCLOSURE_TAGS = ["#廣告", "#業配", "#贊助", "#合作", "#工商", "付費合作"]

CTA_PATTERNS = [
    "留言", "私訊", "分享", "傳給", "轉給", "轉傳", "收藏", "存起來", "追蹤", "按讚", "點擊", "連結",
    "告訴我", "你覺得", "你會選", "回覆", "@", "tag", "標記", "dm", "DM",
    "訂閱", "報名", "預約", "加入", "下載", "試試",
]

EMOJI_RE = re.compile(
    "[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F000-\U0001F2FF\U00002B00-\U00002BFF\U0000FE0F]"
)
HASHTAG_RE = re.compile(r"(?<![\w&])#[\w\u4e00-\u9fff]+")


def _split_hook(text: str) -> str:
    for line in text.splitlines():
        if line.strip():
            return line.strip()
    return ""


def lint(text: str, sponsored: bool = False) -> list[dict]:
    issues: list[dict] = []

    def add(level: str, code: str, msg: str, fix: str = "") -> None:
        issues.append({"level": level, "code": code, "message": msg, "fix": fix})

    text = text.strip("\n")
    if not text.strip():
        add("error", "EMPTY", "文案是空的。")
        return issues

    # 1. 鉤子長度
    hook = _split_hook(text)
    hook_len = len(hook)
    if hook_len > HOOK_HARD_LIMIT:
        add("error", "HOOK_TOO_LONG",
            f"第一行有 {hook_len} 字,超過 {HOOK_HARD_LIMIT} 字,重點多半會被折疊在「…更多」之後。",
            f"把第一行壓到 {HOOK_SOFT_LIMIT} 字內,先講結果或衝突。")
    elif hook_len > HOOK_SOFT_LIMIT:
        add("warn", "HOOK_LONG",
            f"第一行有 {hook_len} 字,建議 {HOOK_SOFT_LIMIT} 字內。",
            "刪掉鋪陳,把最吸引人的那句放到最前面。")
    if hook and not re.search(r"[0-9一二三四五六七八九十?？!！]|[為什麼怎麼如何別不沒]", hook):
        add("info", "HOOK_FLAT",
            "第一行沒有數字、疑問、否定或具體細節,可能比較平。",
            "試試加入數字、反直覺的說法或明確的受眾。")

    # 2. 主題標籤
    tags = HASHTAG_RE.findall(text)
    uniq = list(dict.fromkeys(tags))
    if len(tags) != len(uniq):
        add("warn", "HASHTAG_DUP", "有重複的主題標籤。", "刪掉重複的。")
    if len(uniq) > MAX_HASHTAGS:
        add("warn", "HASHTAG_MANY",
            f"主題標籤 {len(uniq)} 個,超過建議的 {MAX_HASHTAGS} 個。",
            "只留最精準、與內容直接相關的幾個。")

    # 3. 表情符號
    emoji_count = len(EMOJI_RE.findall(text))
    if emoji_count > MAX_EMOJI:
        add("warn", "EMOJI_MANY", f"表情符號 {emoji_count} 個,偏多。", f"控制在 {MAX_EMOJI} 個以內,別當標點用。")

    # 4. AI 腔
    hits = [p for p in AI_PHRASES if p in text]
    if hits:
        add("warn", "AI_TONE", "出現常見的 AI 腔 / 空話:" + "、".join(hits),
            "改成具體的事實、數字或你自己的說法;可用 ig-humanizer 重寫。")

    # 5. 標點
    bangs = text.count("!") + text.count("！")
    if bangs > 3:
        add("warn", "BANG_MANY", f"驚嘆號 {bangs} 個,語氣太用力。", "保留最多 1~2 個。")
    if re.search(r"[!！?？]{3,}", text):
        add("warn", "PUNCT_REPEAT", "連續 3 個以上的驚嘆號或問號。", "改成一個。")
    if "..." in text or "。。" in text:
        add("info", "ELLIPSIS", "用了「...」或重複句號,建議改成「…」或直接換行。")

    # 6. 高風險用語
    risk = [p for p in RISK_PHRASES if p in text]
    if risk:
        add("error", "RISK_CLAIM", "含高風險或極限用語:" + "、".join(risk),
            "避免保證、療效、最有效等說法;改成個人經驗(「我自己用了 X 週,感覺…」)。")

    # 7. 業配揭露
    mentions_sponsor = any(w in text for w in SPONSOR_WORDS)
    has_disclosure = any(t in text for t in DISCLOSURE_TAGS)
    if (sponsored or mentions_sponsor) and not has_disclosure:
        add("error" if sponsored else "warn", "NO_DISCLOSURE",
            "看起來是業配或合作內容,但沒有揭露標示。" if not sponsored else "標示為業配,但文案沒有揭露標示。",
            "在開頭或明顯處加上 #廣告 或 #業配,並同時使用 Instagram 內建的「付費合作夥伴關係」標籤。")

    # 8. CTA
    low = text.lower()
    if not any(p.lower() in low for p in CTA_PATTERNS):
        add("info", "NO_CTA", "沒看到行動呼籲。",
            "結尾加一個具體、單一的動作,例如「存起來下次用」或「留言告訴我你選哪個」。")

    # 9. 段落
    paragraphs = [p for p in re.split(r"\n\s*\n", text) if p.strip()]
    for i, p in enumerate(paragraphs, 1):
        p_clean = HASHTAG_RE.sub("", p)
        if len(p_clean.replace("\n", "")) > MAX_PARAGRAPH_CHARS and "\n" not in p.strip():
            add("warn", "PARAGRAPH_LONG",
                f"第 {i} 段有 {len(p_clean)} 字且沒換行,手機上會像一堵牆。",
                "每 1~2 句換行一次,重點句獨立成行。")
            break

    return issues


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Instagram 中文文案檢查器")
    ap.add_argument("file", help="文案檔案路徑,或 - 表示從 stdin 讀取")
    ap.add_argument("--json", action="store_true", help="輸出 JSON")
    ap.add_argument("--sponsored", action="store_true", help="標記這是業配/合作貼文,強制檢查揭露")
    args = ap.parse_args(argv)

    try:
        text = sys.stdin.read() if args.file == "-" else open(args.file, encoding="utf-8").read()
    except OSError as e:
        print(f"讀不到檔案:{e}", file=sys.stderr)
        return 2

    issues = lint(text, sponsored=args.sponsored)
    errors = sum(1 for i in issues if i["level"] == "error")
    warns = sum(1 for i in issues if i["level"] == "warn")

    if args.json:
        print(json.dumps({"errors": errors, "warnings": warns, "issues": issues}, ensure_ascii=False, indent=2))
    else:
        icon = {"error": "✗ 錯誤", "warn": "! 警告", "info": "· 提示"}
        if not issues:
            print("沒有發現問題。")
        for i in issues:
            print(f"[{icon[i['level']]}] {i['code']}: {i['message']}")
            if i["fix"]:
                print(f"        → {i['fix']}")
        print(f"\n共 {errors} 個錯誤、{warns} 個警告。")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
