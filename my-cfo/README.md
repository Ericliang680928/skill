# 我的帳房

個人＋一家公司的記帳 App。整個程式就是 `index.html`，沒有伺服器、帳號或外部套件；帳本只存在使用者的瀏覽器裡。

## 功能
- 個人：收支、預算、分類統計、近六個月比較
- 公司：收入、進貨、費用、設備、應收應付、公私往來；自動產生分錄、損益表、資產負債表、營業稅（401）試算
- 匯入對帳單：CSV（UTF-8、Big5）與 .xlsx，會擋重複、對應待收待付
- 備份與還原（JSON）、匯出 CSV、離線使用

## 使用
- 電腦：直接用瀏覽器打開 `index.html`。
- 手機：要放到 https 網址，再「加入主畫面」。
- 每個瀏覽器、每個網址各有自己的帳本，不會同步。換位置前先下載備份。

## 限制
- 稅額只是試算，不是申報資料。沒有折舊、營所稅、個人綜所稅，也沒有計算兼營免稅的扣抵比例。
- 帳本和備份檔都沒有加密。
- 不支援舊版 .xls 和有密碼的 Excel。

## 給開發者
- 計算邏輯在 `<script id="core">`，不碰畫面。測試：`node my-cfo/tests/core.test.js`
- 只存原始交易；報表和「代墊公司」這類私帳往來都是即時推算，不另外存。
- `icons/`、`sw.js`、`manifest.webmanifest` 只在放上網址時使用。

## 部署
- 網址：https://my-ledger-room-7k3.netlify.app/ （Netlify 專案 `my-ledger-room-7k3`）
- 只上傳 `index.html`、`sw.js`、`manifest.webmanifest`、`netlify.toml`、`icons/`。不會隨 git push 自動更新。
- 改過 `index.html` 後要先執行 `node my-cfo/tests/csp.js`，否則新程式會被安全設定擋住、畫面空白。
- 不要更換網址：帳本跟著網址走，換網址前要先備份再還原。
