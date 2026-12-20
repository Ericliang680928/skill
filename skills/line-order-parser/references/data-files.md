# 資料檔格式

全部是 UTF-8 CSV（可帶 BOM），第一列是欄名。欄名用英文，方便在不同 ERP 之間對照；內容可以是中文。範例在 `../assets/`。

## products.csv（品項主檔，必要）

| 欄位 | 說明 |
|---|---|
| `sku` | 品項代碼，對齊 ERP 的料號 |
| `name` | 品名 |
| `spec` | 規格，例如 `10kg/箱`、`1kg/包` |
| `unit` | 出貨單位（寫進訂單的單位） |
| `alt_units` | 可接受的單位與換算，`X=n` 表示 1 X ＝ n 個出貨單位。出貨單位是包時寫 `包=1;箱=10`（1 箱＝10 包）；出貨單位是箱時寫 `箱=1;公斤=0.1`（1 公斤＝0.1 箱） |
| `default_unit` | 客戶沒寫單位時用哪個，空白就待確認 |
| `allow_fraction` | `yes` 可接受半箱等小數 |
| `active` | `no` 表示停售，比對到時要提醒 |

## customers.csv（客戶，必要）

一個分店一列；同一客戶多家店就多列、`customer_id` 相同。

| 欄位 | 說明 |
|---|---|
| `customer_id` | 客戶代碼，對齊 ERP |
| `customer_name` | 客戶名稱 |
| `line_name` | LINE 聊天室名稱或傳訊人顯示名稱，多個用 `;` 分隔 |
| `branch` | 分店名稱 |
| `branch_aliases` | 分店別稱，`;` 分隔，例如 `內湖;內湖那間` |
| `address` | 送貨地址 |
| `is_default_branch` | `yes` 表示沒講分店時送這裡 |
| `delivery_days` | 固定送貨日，例如 `一;三;五` |
| `note` | 例如「要開三聯式發票」「下午不收貨」 |

## aliases.csv（別名，選用）

| 欄位 | 說明 |
|---|---|
| `alias` | 客戶的說法，例如 `雞清` |
| `sku` | 對應的品項代碼 |
| `customer_id` | 空白＝所有客戶通用；有值＝只限這個客戶 |
| `added` | 加入日期 |

## order_history.csv（歷史訂單，選用）

欄位同「訂單輸出」，只放使用者確認過的訂單。

## 訂單輸出

預設欄位（`orders_YYYYMMDD.csv`）：

| 欄位 | 說明 |
|---|---|
| `order_no` | 本批流水號，例如 `20261205-01` |
| `order_date` | 收單日（訊息日期） |
| `delivery_date` | 交貨日 `YYYY-MM-DD` |
| `delivery_slot` | 送貨時段，可空白 |
| `customer_id` | 客戶代碼 |
| `customer_name` | 客戶名稱 |
| `branch` | 分店 |
| `address` | 送貨地址 |
| `line` | 行號 |
| `sku` | 品項代碼 |
| `item_name` | 品名規格 |
| `qty` | 數量 |
| `unit` | 單位 |
| `note` | 行備註（原文換算、改單紀錄、未確認等） |
| `order_note` | 整單備註（發票、急件、自取等） |
| `source` | 來源，例如 `LINE 王記便當 2026-12-05 08:12` |

## settings.md（選用）

自由文字即可，Claude 會讀。建議寫：

- 收單截止時間（例如「下午 3 點前的單隔天送，之後算後天」）與公休日。
- 檔名用整理日還是交貨日。
- ERP 匯入對照：ERP 匯入範本的欄名、順序、日期格式、編碼（UTF-8 或 Big5）。最簡單是把 ERP 匯出的空白匯入範本放進資料夾，寫「照 `erp_template.xlsx` 的欄位」。
- 輸出位置：本機資料夾或某個 Google 試算表的網址與工作表名稱。
