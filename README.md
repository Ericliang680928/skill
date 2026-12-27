# skill

Claude Code skills.

## comfyui-music-video

給 Claude Code 一首歌、一張主唱圖和 ComfyUI 網址,它會規劃 12 段分鏡與秒數、分離人聲、透過 ComfyUI API 送出 MiniMax H3 影片工作流,最後合併成配上原曲的 MV。

### 事前準備(只做一次)
1. 安裝 `python3`、`ffmpeg`(含 `ffprobe`);要自行分離人聲再裝 `pip install demucs`。
2. 把 `comfyui-music-video/` 複製到 `~/.claude/skills/`(全域)或 `<專案>/.claude/skills/`。
3. 啟動 ComfyUI(預設 `http://127.0.0.1:8188`),並裝好 MiniMax Hailuo / H3 影片節點(可能需登入或點數)。
4. 請在**你自己的電腦**執行 Claude Code。雲端環境連不到你的 `127.0.0.1`;若 ComfyUI 在遠端,用它的公開網址(並注意存取保護)。

### 使用
1. 建一個資料夾,放入歌曲(mp3/wav)與主唱圖(png/jpg),在該資料夾執行 `claude`。
2. 下指令,例如:

   > 用 comfyui-music-video 幫我做 MV。音樂是 `PeachOnTheSill.mp3`,主唱圖是 `singer.png`,ComfyUI 網址是 `http://127.0.0.1:8188`。風格:復古拍立得、夏日、溫暖。

   可補充歌詞、段落時間、分鏡數(預設 12)。
3. Claude 會:檢查連線與節點 → 切段 → 寫分鏡提示詞(請你確認)→ 分離人聲 → 建 workflow → 先試跑第 1 段 → 全部送出 → 合併 `mv.mp4`。

### 事後調整
直接說:「第 5、7 段重跑,鏡頭改慢慢推近」、「角色外貌描述再具體一點」。只會重跑指定分鏡並重新合併。

### 輸出
`plan.json`(分鏡與提示詞)、`clips/`(各段影片)、`mv.mp4`(成品)。

### 注意
- 先試跑 1 段再全部送出,避免白花點數。
- 尚未對真實 ComfyUI / H3 節點實測,首次建立 workflow 可能需要來回調整;可先用 `--dry-run` 檢查。
- 成品不保證完美,可調提示詞、seed、秒數。

### 手動指令(進階)
```
python3 comfyui-music-video/scripts/comfy_client.py --url URL check
python3 comfyui-music-video/scripts/plan_segments.py song.mp3 --shots 12 [--allowed 6,10] -o plan.json
python3 comfyui-music-video/scripts/comfy_client.py --url URL fanout workflow_template.json plan.json --image singer.png --audio vocals.wav --wait --out clips/
python3 comfyui-music-video/scripts/assemble.py clips/ --audio song.mp3 --plan plan.json -o mv.mp4
```

## design-style-to-web

給 Claude Code 一個網站或圖片，它會拆解設計風格（配色、字體、字號、留白、網格、圖片比例、卡片、動畫），整理成 `design-rules.md`，再用這套規則把你的內容做成強互動的 `index.html`。

安裝：把 `design-style-to-web/` 複製到 `~/.claude/skills/`。拆解網址需要 Node.js 與 Playwright（`npm i playwright && npx playwright install chromium`）；只用圖片則不需要。

使用：

> 1. 用 design-style-to-web 拆解 https://example.com 的設計風格，整理成規則文件。
> 2. 基於這份 `內容.md`，用整理好的設計規則做一個 HTML 網頁，強互動性。

也可以指定前端套件：ECharts（圖表）、Spline（現成 3D 模型）、GSAP（捲動與拖曳動效）、Three.js（自訂 3D），例如「用 GSAP 做章節轉場、ECharts 做業績圖」。沒指定時會依內容挑選。

參考網站若擋住自動瀏覽，改附截圖即可（數值會是估計值）。

### 更多用法

> - 用我給的作品集圖片，做一個 GSAP 無限循環的橫向輪播，可拖曳、會吸附，雜誌大片風。主標：PPT 作品集。
> - 用這份大綱和數據，照設計規則做成 HTML 匯報頁。
> - 在這個 HTML 加入可視化編輯，讓我像改 PPT 一樣改。
> - 這個風格我確認了，幫我封裝成 skill。

輸出前會自動檢查字體、顏色、間距、圖表樣式和頁面節奏。可視化編輯的修改**不會自動存檔**，關閉分頁前請先匯出。

### 同類 skill 參考

整理自影片〈比PPT更好用！手把手教你从0到1做HTML〉（Xuan酱）的截圖，未逐一安裝測試；安裝前請先看過內容。

| 名稱 | 用途 | GitHub |
|---|---|---|
| frontend-slides | 動畫豐富的 HTML 簡報，可由 PPT／PPTX 轉換 | `zarazhangrui/frontend-slides` |
| huashu-design | 一句話產出發表動畫、App 原型、可編輯 PPT、資訊圖 | `alchaincyf/huashu-design` |
| guizang-ppt-skill | 單檔橫向翻頁 PPT，雜誌風與瑞士國際主義風 | `op7418/guizang-ppt-skill` |
| html-ppt-skill | 多主題、多版型、講者模式 | `lewislulu/html-ppt-skill` |
| taste-skill | 改善排版、字體、動效，減少 AI 味 | `Leonxlnx/taste-skill` |
| ui-ux-pro-max-skill | UI 風格、配色、字體、圖表與 UX 規則 | `nextlevelbuilder/ui-ux-pro-max-skill` |
