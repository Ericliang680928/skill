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

## daily-ai-teacher

每日一課的 AI 應用與資料庫家教。56 天課程，從「LLM 是什麼、SQL 怎麼寫」一路到 Claude API、Tool use、RAG、pgvector、Agent、安全的 Text-to-SQL，最後做一個結合 AI 與資料庫的 Capstone。

### 每天會發生什麼
1. 抽問到期的舊課（間隔重複：1 → 3 → 7 → 14 → 30 天，答不好就隔天再來）。
2. 新課：一句話重點 → 為什麼重要 → 核心概念 → **動手做（真的執行）** → 3 題小測驗。
3. 記錄進度與連續天數；每 7 天一個複習＋迷你專案。

課程分四階段：打地基（1–14）→ 動手做（15–28）→ AI 遇上資料庫（29–42）→ 進階與整合（43–56）。完整課綱見 `daily-ai-teacher/curriculum.json`。

### 事前準備
1. 需要 `python3`（只用標準庫）。後面的課會用到 Docker（Postgres / pgvector / Redis）與 Anthropic API key，沒有也能先上前面的課。
2. 把 `daily-ai-teacher/` 複製到 `~/.claude/skills/`（全域）或 `<專案>/.claude/skills/`。
3. 在**你自己的電腦**執行 Claude Code；進度存在 `~/.daily-ai-teacher/progress.json`，雲端暫時性環境不會保留。

### 使用
在你的學習資料夾執行 `claude`，然後說：

> 今天的課

第一次會問你每天可用分鐘數、程度與可用環境。之後每天同一句話即可。其他說法：
- 「我學到哪了」：進度、連續天數、弱點課程
- 「複習」：只做到期複習
- 「跳到第 16 課」、「這課跳過」、「今天只有 10 分鐘」

### 手動指令（進階）
```
python3 daily-ai-teacher/scripts/progress.py today|status
python3 daily-ai-teacher/scripts/progress.py done 5 --score 4 --note "..."
python3 daily-ai-teacher/scripts/seed_shop_db.py -o shop.db [--bulk 100000]
```

### 想每天自動提醒
Claude Code 本身不會自己跳出來。可以用排程任務（例如 `/loop` 或 Claude Code 的 scheduled tasks）每天固定時間叫它執行「今天的課」，或把提醒放進你的行事曆。

