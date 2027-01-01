# skill

Personal collection of Claude skills.

| Skill | Description |
|---|---|
| [dsm-ransomware-rescue](skills/dsm-ransomware-rescue/SKILL.md) | Defensive rescue for C3RB3R / `.L0CK3D` ransomware on Synology DSM / Linux: preserve memory and keys, decrypt independent copies, Btrfs old-block recovery. Source: [soimy/c3rb3r-rescue](https://github.com/soimy/c3rb3r-rescue). |
| [arch-render](skills/arch-render/SKILL.md) | 建築/室內 AI 視覺化(ComfyUI):草圖轉寫實、照片翻新、虛擬家具佈置、日夜季節天氣變化、文字生成概念圖,可選導覽短片。 |
| [tv-debloat](skills/tv-debloat/SKILL.md) | Android TV / Google TV 瘦身：透過網路 ADB 停用廣告、遙測與預載 App，可選裝簡潔主畫面；只停用不刪除，附還原。Source: [Gathin23/cleanyourtv](https://github.com/Gathin23/cleanyourtv). |
| [voicestudio](skills/voicestudio/SKILL.md) | 本機 AI 配音：文字轉語音、聲音複製與設計、影片配音、有聲書、逐字稿與字幕，透過 VoiceStudio 的 MCP 或本機 API；注意預設模型不可商用。Source: [debpalash/VoiceStudio](https://github.com/debpalash/VoiceStudio). |
| [frontend-developer](skills/frontend-developer/SKILL.md) | 前端工程師：網頁、活動頁、UI 元件的實作、RWD、無障礙與效能，做完在瀏覽器驗證再回報。Adapted from [agency-agents](https://github.com/msitarzewski/agency-agents) (MIT). |
| [marketing-strategist](skills/marketing-strategist/SKILL.md) | 行銷策略與內容：台灣常用平台（FB、IG、Threads、LINE 官方帳號、YouTube）的社群企劃、內容排程、活動宣傳與文案。Adapted from [agency-agents](https://github.com/msitarzewski/agency-agents) (MIT). |
| [sales-strategist](skills/sales-strategist/SKILL.md) | 業務策略與提案：拜訪準備、探詢需求（SPIN／落差分析／痛點漏斗）、異議處理、跟進訊息與提案書。Adapted from [agency-agents](https://github.com/msitarzewski/agency-agents) (MIT). |
| [line-order-parser](skills/line-order-parser/SKILL.md) | LINE 批發訂單整理：把客戶在 LINE 傳的口語訂單、截圖、手寫單對照品項主檔與別名，整理成訂單表，不確定的標出來並擬好回問草稿，確認後輸出 ERP 匯入用 CSV。 |
| [hallmark](skills/hallmark/SKILL.md) | 網頁設計 skill：50 個主題、自動檢查「AI 味」版面（瀏覽器多寬度實測），支援 redesign / audit。Source: [Nutlope/hallmark](https://github.com/Nutlope/hallmark) (MIT). |
| [book-to-skill](skills/book-to-skill/SKILL.md) | 把書（PDF、EPUB、DOCX、Markdown、HTML、RTF）或公司手冊、SOP 拆成 skill：每章重點、名詞表、做法整理、速查表。生成答案的準確度官方尚未測量，別人的書轉成的 skill 僅供個人使用。Source: [virgiliojr94/book-to-skill](https://github.com/virgiliojr94/book-to-skill) (MIT). |
| [filee](skills/filee/SKILL.md) | 離線轉檔：用 Filee 指令在自己的電腦批次轉換圖片、文件、PDF、試算表與影音，含 HEIC 轉 JPG、報價單轉 PDF、PDF 表格轉 Excel 的做法與檢查重點；需先安裝 Filee。Adapted from [KnifeLemon/Filee](https://github.com/KnifeLemon/Filee) (MIT). |
| [hyperframes-tw](skills/hyperframes-tw/SKILL.md) | 繁中短片：用 HyperFrames 把 HTML 範本輸出成直式 MP4，附商品與活動兩個 15 秒範本（米樂家配色），可一次輸出多個商品。需要 Node.js 22.19 以上與 FFmpeg。Uses [heygen-com/hyperframes](https://github.com/heygen-com/hyperframes) (Apache-2.0). |
