# year-recap

9 秒直式（1080×1920）年度回顧動畫：照片從螢幕飛出、浮在房間裡，再飛回時間軸，最後鑽進螢幕接到下一年，頭尾可循環。房間是 3D 場景，不必實拍或追蹤鏡頭。

## 網頁產生器（不需要 AI，也不用安裝）
`index.html` 是給一般人用的網頁：選照片、改文字、選顏色／背景／音樂，在自己的瀏覽器裡產生 mp4。照片不會上傳，沒有後端。

- 本機試用：在這個資料夾執行 `python3 -m http.server 8000`，打開 `http://localhost:8000`（直接雙擊 `index.html` 不行）。
- 線上版：<https://year-recap-maker.netlify.app>（Netlify 專案 `year-recap-maker`，手動部署，改程式後要重新上傳）。
- 放上網：需要 `index.html`、`app.js`、`scene.js`、`placeholders.js`、`beat.js`、`lib/` 這幾項，放到任何靜態網站空間（必須是 https）。不要上傳 `photos/` 和 `backgrounds/`。
- 瀏覽器：需要支援 WebCodecs 的新版 Chrome、Edge 或 Safari。
- `lib/` 是打包好的第三方程式，負責 3D 和 mp4 封裝，授權見 `lib/LICENSES.md`。字型來自 Google Fonts。

## 用指令產生
1. 需要 `node`、`ffmpeg`、`python3`＋`numpy`。
2. `npm install`，再執行 `npx playwright install chromium`（只需一次）。
3. 把照片或短片放進 `photos/`，依檔名排序，最多 24 個（jpg、png、webp、mp4、mov、m4v）。不足 24 個會重複使用；沒放就用示意圖。`photos/` 不會進版控。
4. 在 `config.json` 改年份、文字和顏色。加上 `"credit": "AI省工室"` 會在片尾右下角出現小字（網頁產生器固定會加）。
5. `node render.mjs`，成品在 `out/recap.mp4`。

## 選項
- `--music 歌.mp3`：換配樂（從檔案開頭取 9 秒）。預設是 `beat.py` 合成的節拍。
- `--stills 0,2.8,5.8`：只輸出指定秒數的截圖，用來快速檢查。
- `--width 540`：低解析度試算。`--photos`、`--out`、`--fps`、`--jobs` 也可指定。

## 用照片當背景
`config.json` 的 `background` 填 `backgrounds/` 底下的資料夾名稱；留空或找不到就用 3D 房間。`backgrounds/` 含真人照片，不會進版控。資料夾內容：
- `clean.jpg`：把人移除並補好牆面的照片。
- `near.png`、`far.png`：去背的人物圖層（前排、後排），尺寸與 `clean.jpg` 相同。
- `bg.json`：照片尺寸、焦距（像素）、牆的距離，以及投影幕四角、天花板線、地板線的像素位置。

卡片會從投影幕飛出，並依遠近穿過人物圖層。
