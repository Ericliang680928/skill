---
name: year-recap
description: Make a 9-second vertical (1080×1920) year-in-review video in which the user's photos fly out of a screen, float as 3D cards and lead into the next year. Use when the user says 年度回顧影片, 年終回顧, 回顧短片, 照片做成影片, 3D 照片卡片 or year recap video, or wants to change the photos, text, colour or music of one. Comes with a browser page that needs no AI. Not for long slideshows, product or event ads, or editing existing footage.
---

# 年度回顧影片

把最多 24 張照片做成 9 秒直式 MP4，頭尾可循環。背景預設是 3D 房間，不必實拍。全部在本機處理，照片不會上傳。

## 1. 選做法

- **使用者想自己動手**：請他用網頁產生器，選照片、改文字就能下載影片，不必安裝。線上版與本機開法見 `README.md`。網頁版片尾會固定出現「AI省工室」小字。
- **請你代做**：照下面步驟用指令產生。需要 `node`、`ffmpeg`、`python3`＋`numpy`，以及約 200 MB 以上空間放 Chromium。

## 2. 準備

把這個資料夾複製到使用者的工作資料夾再改，不要直接改 skill 本身：

```sh
cp -r <這個 skill 的資料夾> year-recap-work && cd year-recap-work
npm install && npx playwright install chromium
```

1. 照片放進 `photos/`（jpg、png、webp，或 mp4、mov、m4v 短片），依檔名排序，只取前 24 個。建議 12 張以上；不足 24 個會重複使用。HEIC 要先轉成 JPG。
2. 改 `config.json`：

| 欄位 | 內容 |
|---|---|
| `year`、`topText` | 今年與上方的字，例如 `2026`、`謝謝` |
| `nextYear`、`nextTopText` | 片尾的明年與上方的字 |
| `accent`、`lamp` | 主色、檯燈顏色（`#rrggbb`） |
| `cards` | 卡片數，最多 24 |
| `background` | 留空是 3D 房間；用照片當背景的做法見 `README.md` |
| `credit` | 選填，片尾右下角的小字 |

## 3. 先看截圖，再算整支

```sh
node render.mjs --stills 0,2.8,4.5,7.2 --width 540   # 截圖在 out/still_*.jpg
node render.mjs                                      # 成品在 out/recap.mp4
```

打開截圖檢查：臉有沒有被切掉、標題能不能看清楚、年份和文字對不對。有問題先調照片檔名順序或文字再重看。沒有顯示卡的電腦算整支會比較久，可先用 `--width 540` 試算。

配樂用 `--music 歌.mp3`（從檔案開頭取 9 秒）；沒指定就用內建節拍。公開發布時提醒使用者確認音樂授權。

## 4. 交付前檢查

- 用 `ffprobe out/recap.mp4` 確認 9 秒、1080×1920、有聲音。
- 抽看成品的開頭、中段、結尾；執行時出現 `no photos found, using placeholders` 表示沒有讀到照片，成品是示範圖。
- 回報檔案位置。照片、背景和成品都是使用者的私人資料，不要放進版控或上傳。
