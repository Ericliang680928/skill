# Instagram 經營 Skills(中文版)

13 個給 Claude Code 用的 Instagram 經營 skills,全部以繁體中文(台灣用語)撰寫。免費、MIT、**不需註冊、不需 API key、不連接你的 Instagram 帳號**。

結構參考英文版 `instagram-agent-skill` 的做法(一組 skills + 模板 + 共用的帳號檔),內容為重新撰寫,不是翻譯。

## 內容

| Skill | 用途 |
|---|---|
| `ig-account-setup` | 建立帳號定位檔 `brand.md`、優化名稱/簡介/精選動態 |
| `ig-niche-research` | 賽道與對標帳號研究、找空白切角、定內容支柱 |
| `ig-viral-research` | 拆解爆款貼文,萃取公式並產出你自己的版本 |
| `ig-hook-formulas` | 26 種中文鉤子公式 |
| `ig-reels-script` | Reels 腳本(時間軸、字幕、拍攝清單、文案) |
| `ig-reels-scorer` | 100 分制 Reels 評分 + 最該改的 3 件事 |
| `ig-carousel` | 輪播貼文逐頁設計 |
| `ig-caption-writer` | 貼文文案(精簡/標準/故事 3 版) |
| `ig-caption-linter` | 文案檢查(搭配 `scripts/caption_lint.py`) |
| `ig-humanizer` | 去 AI 味,改成像真人說話 |
| `ig-hashtag-seo` | 搜尋關鍵字與少量精準的主題標籤 |
| `ig-content-calendar` | 週/月內容日曆 |
| `ig-weekly-review` | 貼上洞察數據後做週檢討與下週實驗 |

## 安裝

每個 skill 資料夾都是獨立的(自己的模板與腳本放在資料夾內),直接複製即可:
```
mkdir -p ~/.claude/skills
cp -r instagram-agent-skill-zh/skills/* ~/.claude/skills/
```
專案專用則複製到 `<專案>/.claude/skills/`。重新啟動 Claude Code 後生效。

`ig-humanizer` 等 skill 會用到 `ig-caption-linter` 裡的檢查腳本,所以請把 13 個資料夾一起裝。

也可以當成 plugin 載入:`claude --plugin-dir ./instagram-agent-skill-zh`。

## 使用

1. 在你的專案資料夾執行 `claude`。
2. 先說:「用 ig-account-setup 幫我建立 IG 帳號定位」,回答問題後會產生 `brand.md`。
3. 之後直接下指令,例如:
   - 「幫我研究『上班族理財』這個賽道」
   - 「拆解這支爆款:(貼文案或逐字稿)」
   - 「用 ig-hook-formulas 幫我想 8 個鉤子,主題是…」
   - 「寫一支 30 秒 Reels 腳本,再用 ig-reels-scorer 評分」
   - 「檢查這段文案」/「去 AI 味」
   - 「排下個月的內容日曆,每週 3 篇」
   - 「這是我這週的數據…幫我做週報」

## 檢查腳本

```
python3 skills/ig-caption-linter/scripts/caption_lint.py caption.txt
python3 skills/ig-caption-linter/scripts/caption_lint.py caption.txt --sponsored   # 業配貼文
python3 skills/ig-caption-linter/scripts/caption_lint.py caption.txt --json
```
檢查:第一行過長、標籤過多、emoji 過量、AI 腔、標點濫用、高風險用語、業配揭露、CTA、段落過長。僅用標準庫,不連網。

## 重要限制(請讀)

- 評分表、門檻(30 字、5 個標籤等)與內容配比都是**經驗法則**,不是 Instagram 官方規則,也**無法預測或保證流量**。平台演算法會變,請以官方說明與你自己的 Insights 為準。
- 這套 skills **不會抓取 Instagram 資料**。研究與檢討用的是你貼上的內容與數據,或 Claude 查到的公開資料(會標示來源)。
- 高風險用語清單只做字面比對,**不是法律意見**。醫療、食品、化粧品、金融、投資類內容請自行確認法規。
- 業配請同時加上 #廣告 / #業配與 Instagram 的「付費合作夥伴關係」標籤。
- 只學爆款的結構與切角,不要抄襲他人文案、畫面或音檔。

## 目錄

```
instagram-agent-skill-zh/
├── .claude-plugin/plugin.json
├── skills/            # 13 個 skill,各自有 SKILL.md
│   ├── ig-account-setup/templates/brand.md
│   ├── ig-caption-linter/scripts/caption_lint.py
│   └── ...(其餘 skill 的模板放在各自的 templates/)
├── LICENSE
└── README.md
```
