# year-recap

9 秒直式（1080×1920）年度回顧動畫：照片從螢幕飛出、浮在房間裡，再飛回時間軸，最後鑽進螢幕接到下一年，頭尾可循環。房間是 3D 場景，不必實拍或追蹤鏡頭。

## 使用
1. 需要 `node`、`ffmpeg`、`python3`＋`numpy`，以及 `playwright` 和它的 Chromium。
2. `npm install`
3. 把照片或短片放進 `photos/`，依檔名排序，最多 24 個（jpg、png、webp、mp4、mov、m4v）。不足 24 個會重複使用；沒放就用示意圖。`photos/` 不會進版控。
4. 在 `config.json` 改年份、文字和顏色。
5. `node render.mjs`，成品在 `out/recap.mp4`。

## 選項
- `--music 歌.mp3`：換配樂（從檔案開頭取 9 秒）。預設是 `beat.py` 合成的節拍。
- `--stills 0,2.8,5.8`：只輸出指定秒數的截圖，用來快速檢查。
- `--width 540`：低解析度試算。`--photos`、`--out`、`--fps`、`--jobs` 也可指定。
