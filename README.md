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

## threads-downloader

自製的 Threads 圖片/影片下載器:貼上公開貼文的網址、`/share/` 分享連結或貼文代碼,預覽後下載。只需要 Node.js 20 以上,沒有其他套件。

```
cd threads-downloader
npm start        # 打開 http://127.0.0.1:3000
npm test
```

- 運作方式:伺服器讀取公開貼文頁 → 從內嵌 JSON 找出該貼文的最大尺寸圖片與影片 → 經由本機代理下載(只允許 Meta 的 CDN)。
- 私人、已刪除或需要登入的貼文無法下載;Threads 改版時,可能要調整 `core.mjs` 的 `extractPost`。
- 本機版預設只有這台電腦能連;要用 `HOST=0.0.0.0` 對外開放,必須同時設定 `APP_PASSWORD`(至少 12 個字元)。
- 請只下載自己的內容,或已取得作者同意的內容。

### Netlify 版(整站密碼保護)
1. 在 Netlify 專案的環境變數設定 `APP_PASSWORD`(至少 12 個字元;沒設定時整站會關閉)。
2. 以 `threads-downloader/` 為根目錄部署,設定已寫在 `netlify.toml`,不需要建置指令。
3. 登入有效 30 天。更換 `APP_PASSWORD` 並重新部署後,所有裝置都要重新登入。
