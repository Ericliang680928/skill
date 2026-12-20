---
name: ig-caption-linter
description: 檢查 Instagram 中文文案:鉤子過長、主題標籤過多、表情符號過量、AI 腔、標點濫用、誇大/療效等高風險用語、業配未揭露、缺少行動呼籲、段落過長。當使用者說「檢查我的文案」「文案有沒有問題」「發文前檢查」「caption lint」時使用。
---

# 文案檢查器

用本專案的腳本做**確定性**檢查(同一份文案永遠得到同一結果),再由你補上語意層面的建議。腳本只用 Python 標準庫,不連網、不需 API key。

## 步驟

1. 把使用者的文案存成檔案(例如 `caption.txt`),或用 stdin。
2. 執行:
   ```
   python3 scripts/caption_lint.py caption.txt
   # 業配/合作貼文,強制檢查揭露標示
   python3 scripts/caption_lint.py caption.txt --sponsored
   # 機器可讀
   python3 scripts/caption_lint.py caption.txt --json
   ```
   腳本在本 skill 資料夾內:`scripts/caption_lint.py`(相對於本 SKILL.md 所在目錄;請用實際安裝路徑執行)。
3. 逐條轉述結果,分成**必須修**(錯誤)、**建議修**(警告)、**可參考**(提示)。
4. 針對每個問題提供改寫範例,並問使用者要不要你直接給修改版。
5. 修改後再跑一次,確認沒有錯誤。

## 檢查項目與意義

| 代碼 | 說明 |
|---|---|
| HOOK_TOO_LONG / HOOK_LONG | 第一行太長,動態牆會折疊;重點要放最前 |
| HOOK_FLAT | 第一行缺乏數字、疑問、否定或具體細節 |
| HASHTAG_MANY / HASHTAG_DUP | 主題標籤過多或重複;以少量精準為原則 |
| EMOJI_MANY | 表情符號過量 |
| AI_TONE | 出現模板化的空話、AI 腔 |
| BANG_MANY / PUNCT_REPEAT | 驚嘆號、問號濫用 |
| RISK_CLAIM | 保證、療效、極限用語,有廣告法規風險 |
| NO_DISCLOSURE | 看起來是業配,卻沒有揭露標示 |
| NO_CTA | 缺少行動呼籲 |
| PARAGRAPH_LONG | 段落太長沒換行 |

## 必須誠實說明的限制
- 門檻(30 字、5 個標籤、8 個 emoji)是**經驗法則**,不是 Instagram 官方規定。
- 「高風險用語」清單只做字面比對,**不是法律意見**。涉及醫療、食品、化粧品、金融、投資等,請使用者自行確認當地法規或諮詢專業人士。
- 偵測不到不等於合規,只代表腳本沒有比對到。

## 規則
- 不替使用者隱瞞業配;若判斷是合作內容,務必提醒加揭露標示與平台的付費合作標籤。
- 修改版保留使用者的原意與語氣,不為了過關而變得空洞。
