---
name: html-slides-tw
description: Make a Traditional Chinese (Taiwan) slide deck as one self-contained HTML file that opens offline in any browser, with keyboard and swipe navigation, presenter window, 16 layouts, 6 original themes and PDF printing. Use when the user asks for HTML 簡報, 網頁簡報, 單檔簡報, 可以用瀏覽器播放的投影片, or a Chinese deck to present from a browser or send as a link or PDF. Not for editable PowerPoint files; use a pptx skill when they need .pptx.
---

# 繁體中文 HTML 簡報（html-slides-tw）

你只寫內容檔 `slides.html`，`scripts/build.py` 把版型、主題、翻頁程式、圖片與字型打包成一個可離線播放的 HTML。**不要手寫或複製引擎的 CSS／JS**。

使用者要的是可在 PowerPoint 編輯的檔案時，先說明這裡產出的是 HTML 與 PDF，改用 pptx 類的 skill。

## 流程

1. **弄清楚場合**：給誰看、要對方做什麼決定、講幾分鐘、現場投影還是傳檔自己看。使用者已給的就不要再問；缺的先用合理假設並說出來。
2. **排大綱**：一頁一個重點，標題直接寫結論（「活動日來客是平日兩倍」，不是「來客分析」）。粗估一頁講一分鐘。
3. **選主題**：看 [assets/themes.jpg](assets/themes.jpg) 與下表。使用者有品牌色時，選氣質最接近的主題再覆寫顏色。
4. **寫 `slides.html`**：先讀 [references/layouts.md](references/layouts.md)，照內容的形狀挑版型。完整範例在 [examples/slides.html](examples/slides.html)。
5. **打包**：
   ```bash
   python3 <skill>/scripts/build.py slides.html -o 簡報.html
   ```
   有 ⚠️ 就回去改 `slides.html`，不要直接改成品。
6. **檢查**：
   ```bash
   node <skill>/scripts/check.mjs 簡報.html --shots shots --pdf 簡報.pdf
   ```
   會抓文字超出、重疊、字太小、破圖、連外網址。通過後**仍要看過每張截圖**，程式看不出版面是否空洞、圖是否切到人臉。沒有 Playwright 時，用手邊的瀏覽器工具逐頁看；兩者都沒有就明說沒檢查過。
7. **交付**：給 HTML（需要時加 PDF），附一句操作方式：方向鍵或滑動翻頁、`?` 看快捷鍵。保留 `slides.html` 與圖片，之後修改都從它重新打包。

## 主題

| 名稱 | 取材 | 適合 |
|---|---|---|
| `sky` 晴空（預設） | 藍天與太陽 | 商務提案、營運報告 |
| `terrazzo` 磨石子 | 老屋磨石子地板 | 地方、教育、社區、生活品牌 |
| `ironwork` 鐵花窗 | 鐵窗花，宋體標題 | 文化、建築、正式典禮 |
| `nightmarket` 夜市 | 夜市招牌，深色 | 活動、發表會、年輕族群 |
| `tea` 茶席 | 一杯茶，楷體標題 | 課程、分享、品牌故事 |
| `ticket` 車票 | 硬票與打孔線 | 活動流程、旅遊 |

品牌客製寫法見 [layouts.md 的「品牌客製」](references/layouts.md#品牌客製)。

## 文字

- 用台灣用語與全形標點：影片、資訊、網路、軟體、螢幕、品質、預設、列印。引號用「」『』。`build.py` 會提醒常見的簡體字與中國用語，但它只收常見的，仍要自己讀過。
- 來源是簡體時，要改寫成台灣說法，不是只轉字：「视频质量」→「影片品質」。
- 中文與英文、數字之間的空格，全份一致即可。日期、金額照使用者原本的寫法（民國或西元不要自行換算）。
- 投影片上寫短句，完整說明放 `<aside class="notes">` 備忘稿。塞不下就拆成兩頁，不要縮字。
- 不想被斷開的詞（人名、產品名）包 `<span class="nb">…</span>`。

## 規則

- **不編造**數字、引言、客戶名稱、照片。沒有資料就問，或用明顯的「待補」標示。
- 圖片用使用者提供的或有授權的；AI 生成圖與示意圖要在圖說標明。遠端圖片要先下載，打包程式不接受外部網址。
- 不要拿別人的簡報模板（包含岚叔 lanshu-html-ppt-templates 的 30 套）改成這裡的主題，它們的授權不明。
- 成品 HTML 內含備忘稿，按 S 或看原始碼就讀得到。備忘稿有不宜外流的內容時，對外只給 PDF，或先刪掉再打包。

## 字型

預設向 Google Fonts 下載「這份簡報用到的字」並內嵌（思源黑體／宋體、霞鶩文楷，皆為 OFL 授權，可商用），因此每台電腦看起來一樣，一份約 0.3 MB 加上圖片。過程會把排序去重後的用字清單送到 Google，不含原文。內容連用字都不能外傳、或沒有網路時，加 `--fonts system`，改用電腦內建的蘋方或微軟正黑體。

## 播放與 PDF

| 操作 | 按鍵 |
|---|---|
| 下一頁／上一頁 | `→` 空白鍵 PageDown／`←` PageUp（一般簡報筆可用），手機與平板左右滑動 |
| 跳頁 | 數字＋Enter，Home，End |
| 總覽、講者視窗、全螢幕、黑畫面 | `O`、`S`、`F`、`B` |
| 列印／存成 PDF | `P` |

講者視窗顯示這頁、下一頁、備忘稿與計時，把它留在筆電、主視窗拖到投影幕。

存 PDF 時用 Chrome 或 Edge，目的地選「另存為 PDF」，邊界選「無」，並勾選「背景圖形」。Safari 可能不理會頁面尺寸，建議直接用 `check.mjs --pdf` 產生。
