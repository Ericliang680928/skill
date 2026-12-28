---
name: lottery-draw
description: 苗栗IMC 第15屆「抽獎公版」：貼上名單、一次抽一位、全螢幕結果視窗（登機證動畫）、公平隨機。已含社徽、屆徽（ART & ACTION）、第15屆 CI。每場活動只改 CONFIG。當使用者說「抽獎」、「抽籤」、「隨機抽出 N 位」、「做抽獎頁」、「lottery」時使用。
---

# 苗栗IMC 第15屆 抽獎公版

公版在 `template/`（`index.html` 加 `assets/`：`imc-logo.png` 社徽、`15th-logo.png` 屆徽、`globe.jpg` 頁尾圖）。已發布的範例頁：https://ericliang680928.github.io/IMC/Miaoli/15th/Lottery/ （月例會「社友福利驚喜包」場）。

## 每場活動怎麼用

1. 複製 `template/` 整個資料夾，改 `index.html` 裡 `<script>` 開頭的 **`CONFIG`**，其餘不用動：
   - 標題文字：`kicker`／`kickerEm`／`titleRed`／`titleNavy`／`ribbon`
   - `gifts`（獎品清單）、`facts`（日期等資訊卡，`{k}` 會換成抽出人數）
   - `photos`（0–3 張獎品照，放進 `assets/`；沒有就留空，頁首自動改單欄）
   - `prizeName`、`passFrom`（登機證文字）、`help`、`count`（預設人數）、`names`（預填名單，空陣列則用範例名單）
2. 發布：整個資料夾放到 GitHub Pages（例如 `IMC/Miaoli/15th/Lottery/`），或用 Artifact 工具以多檔方式發布。
3. 活動專屬照片與社群分享圖（og:image）不放在公版，每場自己加。

## 不要改弱的抽獎邏輯

- 亂數用 `crypto.getRandomValues`，拒絕取樣避免取餘偏差，一次抽一位並從名單移除，所以機率相同、不重複中獎。不要換成 `Math.random()`。
- 抽到一半會鎖住名單；「重新開始」要按兩次確認。
- 動畫尊重 `prefers-reduced-motion`；複製按鈕在剪貼簿被拒時改用 `execCommand`。

## CI 與規則（苗栗IMC 第15屆）

- 社徽（紅藍圓徽）配藍色（`#1c2c60`）全銜放左，屆徽放右；屆主題「藝術共感・行動共創」。
- 珍珠白、香檳金（`#c5a366`／`#dcb481`）、深藍；深色模式已定義。
- Logo 請用 `assets/` 內的正式檔，不要自行繪製或仿製。
- 名單屬個資，名單只留在使用者瀏覽器，不要寫進公開網址或公版檔案。

## 後台：抽獎清單（admin.html）

- 第一層是**抽獎清單**：可建立無限多組（例如「準時獎」「特殊獎一」「特殊獎二」），右上角「新增抽獎」，每列有開啟、修改、刪除（刪除要按兩次）。
- 每組有自己的網址：`index.html?id=…`（簡短，只能在建立它的同一個瀏覽器開）與 `index.html#d=…`（完整網址，名單編在 `#` 後面，不經過伺服器，換電腦也能開）。資訊組把各組網址各開一個畫面。
- 公版不用再改，只新增抽獎。抽獎頁在後台模式下不顯示名單欄。
- 儲存層是 `store.js`（目前 localStorage）。要多台電腦同步、事後還能改名單，只需把 `store.js` 換成 Supabase 版（需要使用者同意並指定專案）。
- 後台沒有登入保護（GitHub Pages 無伺服器），僅 `noindex`；不要把後台網址公開，名單屬個資。
