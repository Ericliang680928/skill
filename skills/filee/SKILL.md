---
name: filee
description: Convert files offline with the Filee command-line tool (images, documents, PDF, spreadsheets, audio, video, e-books) on the user's own computer. Use when the user says 轉檔, 批次轉檔, HEIC 轉 JPG, 報價單轉 PDF, Excel／Word 轉 PDF, PDF 表格轉 Excel, 合併或分割 PDF 頁面, or asks whether Filee can convert a format. Needs Filee installed on that computer. Not for editing what a file says.
---

# Filee 離線轉檔

用 [Filee](https://github.com/KnifeLemon/Filee) 的 `filee` 指令在使用者的電腦上轉檔，檔案不會上傳。本檔依官方英文 skill 改寫（見 `SOURCE.md`）；指令與本檔不符時，以 `filee help convert` 的輸出為準。

## 1. 確認可以執行

```sh
filee version
```

- **要在使用者的電腦上執行**。雲端工作階段沒有 Filee，也碰不到使用者的檔案；請改用使用者裝置上的 Remote Control，或請使用者在自己的電腦開 Claude Code。
- **找不到指令**：可能裝了但不在 PATH。Windows 用完整路徑執行 Filee 資料夾裡的 `cli\filee.cmd`；Linux／macOS 看 `$HOME/.local/bin/filee`。
- **真的沒裝**：請使用者到 https://filee.sh 下載，或在 Windows 執行 `winget install KnifeLemon.Filee`。安裝前先取得同意。

## 2. 先查能不能轉

```sh
filee formats heic --json
```

- `targets`：現在就能轉的格式。
- `withEngines`：裝了額外引擎才能轉的格式，需要哪個引擎看 `needsEngines`。
- 兩邊都沒有：Filee 做不到，直接告訴使用者，不要硬試。

## 3. 轉檔

固定加上 `-o <資料夾> --json --quiet`：

```sh
filee convert <檔案或資料夾...> --to <格式> -o <輸出資料夾> --json --quiet
```

路徑有空格或中文時用引號包起來。`-o` 讓結果集中在指定的資料夾，`--quiet` 避免進度訊息混進 JSON。

| 選項 | 用途 |
|---|---|
| `-r` | 包含子資料夾 |
| `-q 85` | 圖片品質 1–100（JPG、WebP、AVIF…） |
| `--pages 1-3,8` | 只取 PDF 的某些頁 |
| `--split-every 1` | PDF 每 n 頁拆成一檔（PDF 轉 PDF） |
| `--merged-cells smart\|keep\|fill` | 表格轉試算表時，合併儲存格的處理方式 |
| `--keep-dates` | 保留原檔的建立與修改日期 |
| `--preset <名稱>` | 用 App 裡的預設組合取代 `--to`，清單見 `filee presets --json` |
| `--skip` | 已有同名輸出就略過 |

同名檔案預設會加上編號，不會覆蓋。`--overwrite`（覆蓋既有檔案）和 `filee watch` 的 `--move-originals`（搬移原檔）只在使用者明確要求時使用。

## 4. 讀結果

**結束代碼 0 不代表每個檔案都轉好了**，一定要讀 stdout 的 JSON。只有 `state` 是 `done` 且 `outputs` 不是空的，才算完成。輸出路徑照 `outputs` 寫的回報，不要自己猜檔名。

| 代碼 | 意思 | 處理 |
|---|---|---|
| 0 | 沒有失敗或取消 | 仍要看 `state`，`skipped` 表示沒有轉 |
| 1 | 部分失敗或取消 | 看該檔的 `error` 與 `needsEngines` |
| 2 | 指令寫錯或找不到檔案 | 看 `error`、`errorKey`；`cli.not_found` 的 `paths` 會列出缺少的檔案 |
| 3 | 沒有可轉的檔案 | 檢查輸入路徑 |

有 `needsEngines` 時，告訴使用者缺哪個引擎，請使用者到 Filee 的「設定 → 引擎」安裝；使用者同意後，也可以執行 `filee engines install <引擎>`（會下載檔案）。裝好再重跑同一個指令。其他錯誤把 `error` 的內容告訴使用者，不要一直重試。

## 常用情境

### iPhone 照片 HEIC 轉 JPG

```sh
filee convert "D:\照片\活動" --to jpg -q 90 -o "D:\照片\活動_JPG" --json --quiet
```

資料夾會轉換裡面 Filee 認得的**所有**檔案，不只 HEIC。只要 HEIC 時改用 `"D:\照片\活動\*.heic"`。照片要公開時，提醒使用者照片可能帶有拍攝地點等資訊。

### 報價單（Excel、Word）轉 PDF

```sh
filee convert "報價單.xlsx" --to pdf -o "PDF" --json --quiet
```

- XLSX、DOCX 不需要 Office；舊版 DOC 需要 LibreOffice 引擎。
- Excel 每個**未隱藏**的工作表都會輸出。先確認裡面沒有成本、毛利等內部工作表，再給客戶。
- Excel 轉 PDF 時，**圖片（公司 logo、印章）、圖表、條件式格式、列印範圍和分頁都不會帶過去**。報價單有 logo 或印章時，先告訴使用者，建議改用 Excel 本身的「另存 PDF」。
- 打開 PDF 檢查分頁、欄寬、中文字和金額，確認後才說可以寄出。

### PDF 表格轉 Excel

```sh
filee convert "價目表.pdf" --to xlsx -o "Excel" --json --quiet
```

- 只抓**有畫框線**的表格，每個表格一張工作表；表格外的文字不會帶過去，只靠空白對齊的表格抓不到。
- 掃描檔或沒有框線表格的 PDF 會失敗，錯誤是 `error.pdf_no_tables`。這時說明原因，改用其他方式讀取，不要重試。
- 轉完抽查幾列數字，並核對合計。開頭有 0 的編號會保留為文字；日期只認得年份在前的寫法，民國年日期要特別核對。

## 回報

用一兩句話說轉好幾個、放在哪裡；有失敗或略過的檔案，逐一列出檔名和原因。
