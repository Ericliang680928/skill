---
name: hyperframes-tw
description: Make short vertical promo videos (9:16 MP4) with Traditional Chinese text using HyperFrames, which renders HTML to video. Ships two ready templates in 米樂家食材 brand colours, a product clip and an event clip, and can batch-render one clip per product. Use when the user says 商品短片, 活動短片, 做 Reels／Shorts／限動影片, 促銷影片, 把商品照做成影片, 一次做多支商品影片, HyperFrames, or HTML 轉影片. Not for AI-generated footage, music videos, or cutting long recordings.
---

# HyperFrames 繁中短片

用 [HyperFrames](https://github.com/heygen-com/hyperframes)（Apache-2.0，實測版本 0.10.85）把 HTML 範本輸出成 1080×1920、15 秒的 MP4。畫面是文字、照片與動態圖形，不是 AI 生成的實拍。

| 範本 | 四段內容 | 需要的素材 |
|---|---|---|
| `product` | 商品照與大字 → 品名與三個賣點 → 價格或優惠 → 片尾 | 商品照一張 |
| `event` | 活動名稱與日期 → 三個亮點 → 時間、地點、費用 → 片尾 | 只要文字 |

## 1. 確認環境

需要 Node.js 22.19 以上、FFmpeg、Chrome，以及可用的網路。

```sh
npx --yes hyperframes@0.10.85 telemetry disable
npx --yes hyperframes@0.10.85 doctor
```

第一行關掉使用統計（預設會送出）；使用者說要保留就略過。`doctor` 標示 FFmpeg 或 Chrome 有問題時，照它的提示處理，安裝軟體前先取得同意。「TTS」「BGM」「Docker」沒裝不影響本 skill。

不需要 HeyGen 帳號。`cloud`、`share`、`publish` 會把專案上傳到外部，使用者明確要求才用。

## 2. 收集內容

先從對話和使用者給的檔案找，缺的一次問完。

- **商品**：照片、品名、三個賣點、價格或優惠、規格、活動期限與條件。
- **活動**：名稱、日期（核對星期）、時間、地點、三個亮點、費用與名額、報名方式。
- **共通**：logo。米樂家的 logo 在使用者電腦的「米樂家\CI」資料夾，用只有圖形的那張；專案檔案的 `milejia-website/mark.png` 是同一張。

**價格、優惠、期限、成分、產地只能用使用者給的資料，不可自己編。** 沒有價格時，第三段改放規格。食品文案不可宣稱療效（例如降血壓、治失眠、排毒）；「純素」「無添加」「第一」這類說法要有依據，沒有就請使用者確認。

## 3. 建立專案

```sh
node <本 skill 資料夾>/scripts/new_project.mjs product <新資料夾> --photo <照片> --logo <logo>
node <本 skill 資料夾>/scripts/new_project.mjs event <新資料夾> --logo <logo>
```

第一次會下載約 13 MB 的標題字型（霞鶩文楷 TC，OFL 授權），之後用快取。內文的 Noto Sans TC 由 HyperFrames 在輸出時從 Google Fonts 取得。

- 照片會裁切填滿，方形或 4:5、商品置中的最合適；HEIC 先轉 JPG。
- 照片短邊最好有 1080 px，太小會糊，要先告訴使用者。

## 4. 填文字

在專案裡寫 `vars.json`，只放要改的欄位，換行用 `\n`：

```json
{
  "hook": "拌麵拌飯\n一匙就香",
  "name": "品名",
  "point1": "賣點一",
  "point2": "賣點二",
  "point3": "賣點三",
  "offer": "優惠價\n000 元",
  "offerNote": "規格\n活動期限與條件"
}
```

`event` 的欄位是 `title`、`dateShort`、`item1`～`item3`、`when`、`where`、`fee`。兩個範本都有 `brand`、`cta`、`contact`、`logo`、`green`（主色）、`plum`（深色）。預設是米樂家的店名、LINE 與電話；**替別家做時，這些全部要換掉**。

所有欄位都有「範例…」字樣的預設值，沒填就會出現在影片裡，所以每一欄都要填。

- 開場大字每行 4–6 個字最有力。字級會依最長一行自動縮小，字越多越小。
- 賣點每條 10 個字內，寫具體的事（口味、用法、份量），不寫「品質保證」這種空話。
- `offerNote` 最多四行，`contact` 最多三行。

使用者想先看畫面時，在專案資料夾執行 `npm run dev`，會在瀏覽器開啟可播放、可拖時間軸的預覽，顯示的是範本預設值。不要請使用者直接雙擊 `index.html`：文字要由 HyperFrames 帶入，直接開會是空白。

## 5. 輸出與檢查

```sh
npm run check
npm run render -- --variables-file vars.json --strict-variables -o out.mp4
```

`check` 檢查的是範本預設值，不是 `vars.json`，所以一定要再看實際輸出的畫面。`nested_structure_needs_subcomposition` 警告可忽略：範本刻意寫成單一檔案，批次輸出才能替換文字。其他 error 要修。

抽出四段的畫面，自己看過再交件：

```sh
ffmpeg -v error -y -i out.mp4 -vf "select='eq(n,0)+eq(n,90)+eq(n,200)+eq(n,310)+eq(n,430)',scale=360:-1,tile=5x1" -frames:v 1 frames.png
```

- 沒有「範例」「示意圖」「000」殘留。
- 每個字都正確，沒有缺字、簡體字或奇怪的斷行；數字、日期、星期與使用者的資料一致。
- 商品沒有被裁掉重點，字沒有碰到照片。
- 文字都在安全區內（x 120–780、y 288–1248）。安全區以外會被 TikTok、Reels、Shorts 的介面蓋住，所以下方只放圖案。

給使用者 MP4 時，附上影片裡出現的價格、日期與條件，請使用者核對後再發布。

## 批次：一個商品一支影片

照片都放進專案的 `assets/`，寫 `rows.json`，每筆一支影片，`photo` 指向各自的照片：

```json
[
  { "name": "商品甲", "photo": "assets/a.jpg", "hook": "…", "point1": "…", "point2": "…", "point3": "…", "offer": "…", "offerNote": "…" },
  { "name": "商品乙", "photo": "assets/b.jpg", "hook": "…", "point1": "…", "point2": "…", "point3": "…", "offer": "…", "offerNote": "…" }
]
```

```sh
npm run render -- --batch rows.json --strict-variables -o "renders/{name}.mp4"
```

- 先輸出一支給使用者看，確認後再跑全部。每支都要抽畫面檢查。
- `name` 會變成檔名，不可含 `/ \ : * ? " < > |` 或換行；有的話檔名改用 `{index}`。
- `--strict-variables` 遇到沒宣告的欄位會停下來，通常是欄位名打錯。
- 結果在 `renders/manifest.json`，有失敗的要回報。

## 加音樂

範本沒有聲音。使用者給了音檔才加：放進 `assets/`，在 `index.html` 的 `#root` 內最後加一行，再輸出一次。

```html
<audio id="music" src="assets/music.mp3" data-start="0" data-duration="15" data-track-index="2" data-volume="0.6" data-fade-out="1"></audio>
```

音樂要有商用授權。商業帳號不能隨意用流行歌；也可以輸出無聲版，發布時在平台的商用音樂庫選曲。

## 改版面

改專案裡的 `index.html`，不要改 skill 的範本。改完重跑 `npm run check`。

- 動畫全部寫在同一條暫停的 GSAP 時間軸；不可用 `Date.now()`、`Math.random()`、計時器或無限重複，否則輸出會跟預覽不同。
- 帶 `class="clip"` 的元素不做位移，動它裡面的元素。
- 改長度時，`#root` 的 `data-duration`、各段的 `data-start`／`data-duration` 和時間軸上的秒數要一起改。
- 要橫式影片、旁白、字幕或全新的風格，改用官方英文 skill：`npx skills add heygen-com/hyperframes`。
