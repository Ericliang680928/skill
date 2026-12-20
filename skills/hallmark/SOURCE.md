# 來源

- 上游：[Nutlope/hallmark](https://github.com/Nutlope/hallmark)（Together AI 出品），v2.0.0
- 匯入 commit：`04977e15f3dfd6ee4b74c887dac3eb52665d6c92`（2026-11-11）
- 授權：MIT（見同資料夾 `LICENSE`）。`scripts/photos.json` 只列出 Wikimedia Commons 照片連結，各照片保有自己的授權，使用時會在頁面上標註出處。
- 本資料夾是上游 `skills/hallmark/` 的原樣複本，未修改；只新增這份 SOURCE.md。

## 安裝到自己的電腦

任選一種：

```bash
# 1. 官方方式（Node 18+），-g 代表所有專案都能用
npx skills add nutlope/hallmark -g --agent claude-code

# 2. 從本 repo 安裝（會先檢查所有主題與參考檔再複製到 ~/.claude/skills/hallmark）
node skills/hallmark/scripts/install.mjs --claude
```

想在瀏覽器裡實測版面（`sloplint --render`、截圖），另外需要 Chrome 與 `npm i -g puppeteer-core`；沒有的話仍可跑靜態檢查。

## 使用

- `/hallmark 幫我做一個咖啡店訂位頁`：從 50 個主題中挑 3 個讓你選，再生成頁面並自動檢查。
- 說 `custom` 則不套主題，依你的描述從零設計。
- `/hallmark redesign ./index.html`：保留內容與連結，重新設計。
- `/hallmark audit ./index.html`：只檢查並回報問題，不改檔。
- 單獨檢查任何頁面：`node skills/hallmark/scripts/sloplint.mjs <檔案或資料夾>`

## 更新

重新從上游複製 `skills/hallmark/` 覆蓋本資料夾，並更新上方 commit。
