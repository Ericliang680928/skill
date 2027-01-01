---
name: video-editing
description: 用打字的方式剪影片：安裝 FFmpeg / Whisper / HyperFrames、建立每支影片的資料夾、依 Style Guide 剪接、上字幕、做字卡與封面，並把「以後都照這樣改」寫回 Style Guide。當使用者說「幫我剪片」「剪影片」「上字幕」「做字卡」「剪掉停頓」「安裝剪片工具」「開一支新影片」或對成品風格提出修改時使用。用 ComfyUI 生成 MV 請改用 comfyui-music-video。
---

# 剪片

使用者多半不會寫程式。用白話回報，不要請對方自己打指令。

## 硬規則

1. **素材唯讀**。`1_素材/` 的檔案不改、不搬、不刪；產出一律寫到別的資料夾。
2. **動手前先讀 `STYLE_GUIDE.md`**（主資料夾那份）。標「未定」的項目，第一次用到時才問，問完寫回去。
3. **「以後都照這樣改」= 寫進 `STYLE_GUIDE.md`**。同一項目直接改掉舊規則，不要留兩條互相矛盾的，並在最下面「修改紀錄」加一行。沒說「以後」的修改只套用在這一支；看起來像通則時，問一句要不要記下來。
4. **剪掉有內容的段落前先給使用者看清單**（時間、講了什麼、為什麼剪）。純停頓可以直接剪。
5. **交件前親眼看過**：抽幾格畫面出來看字幕、字卡，並用 `ffprobe` 核對長度與聲音。

## 1. 安裝工具（每台電腦一次）

要裝在使用者自己的電腦。雲端 session 結束後就清空，裝了也留不住，遇到時先說明。
先檢查，缺什麼才裝什麼：`ffmpeg -version`、`whisper --help`、`node -v`、`npx -y hyperframes doctor`。

| 工具 | Mac | Windows |
|---|---|---|
| FFmpeg | `brew install ffmpeg` | `winget install Gyan.FFmpeg` |
| Whisper（需 Python 與 FFmpeg） | `pipx install openai-whisper` | `py -m pip install -U openai-whisper` |
| Node.js 22.19 以上 | `brew install node` | `winget install OpenJS.NodeJS.LTS` |
| HyperFrames | 免安裝，用 `npx -y hyperframes` | 同左 |

- 裝完若找不到指令，重開 Claude 再試。
- Whisper 第一次執行會下載模型（`turbo` 約 1.5 GB），先告訴使用者要等。
- `ffmpeg -filters` 裡要有 `subtitles`，沒有就無法燒字幕，要換成含 libass 的版本。

## 2. 開資料夾

```
python3 <skill>/scripts/new_project.py "影片名稱" --root "<主資料夾>"
```

Windows 用 `py`。已存在的檔案不會被覆蓋。

```
影片剪輯/
├── STYLE_GUIDE.md          所有影片共用
└── 2027-01-01_影片名稱/
    ├── 1_素材/  2_剪輯檔/  3_成品/  4_封面/
```

## 3. 剪片流程

以下都在該支影片的資料夾裡執行，用相對路徑（`subtitles` 濾鏡遇到 `C:\` 這類路徑會解析失敗）。

1. **看素材**：`ffprobe` 查尺寸、fps、長度、有沒有聲音。
2. **聽打**：`whisper "1_素材/a.mp4" --language zh --model turbo --word_timestamps True --initial_prompt "以下是繁體中文的內容。" -f all -o 2_剪輯檔`
   `initial_prompt` 用來偏向繁體，不保證，仍要檢查簡體字、人名、品牌名。
3. **決定剪哪裡**：找停頓用 `ffmpeg -i 素材 -af silencedetect=noise=-35dB:d=0.6 -f null -`，環境吵就調高 noise。停頓前後各留約 0.1 秒。口誤與重講從逐字稿找。
4. **剪接**：把保留區段列出來，重新編碼，音畫一起切（`-c copy` 只能切在關鍵影格，會不準）：
   ```
   ffmpeg -i 1_素材/a.mp4 -filter_complex "[0:v]trim=0:3,setpts=PTS-STARTPTS[v0];[0:a]atrim=0:3,asetpts=PTS-STARTPTS[a0];[0:v]trim=5:9,setpts=PTS-STARTPTS[v1];[0:a]atrim=5:9,asetpts=PTS-STARTPTS[a1];[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]" -map "[v]" -map "[a]" -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a aac 2_剪輯檔/cut.mp4
   ```
5. **字幕**：對 `cut.mp4` **重新聽打**，時間軸才會對。存成 `2_剪輯檔/cut.srt`，校對錯字，並依 Style Guide 的每行字數手動斷行（中文不一定會自動換行）。
   ```
   ffmpeg -i 2_剪輯檔/cut.mp4 -vf "subtitles=2_剪輯檔/cut.srt:force_style='FontName=Noto Sans TC,FontSize=9,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,Outline=1,MarginV=40'" -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a copy 2_剪輯檔/sub.mp4
   ```
   - SRT 以高度 288 為基準：`FontSize`、`MarginV`、`Outline` = 想要的像素 × 288 ÷ 影片高度。
   - 顏色是 `&H00BBGGRR`，順序與 `#RRGGBB` 相反。
   - 字體要先裝在電腦上，否則會默默換成別的字體。看 ffmpeg 訊息裡的 `fontselect` 確認。
6. **字卡、動畫**：`npx -y hyperframes init 2_剪輯檔/card --example blank --resolution portrait --non-interactive --skip-skills`（橫式用 `landscape`），改 `index.html`，照該資料夾的 `CLAUDE.md` 寫。
   `npx -y hyperframes check 2_剪輯檔/card` 通過後再算圖：
   `npx -y hyperframes render 2_剪輯檔/card --format mov -o 2_剪輯檔/card.mov`
   要疊在影片上，`html`、`body` 背景須為 `transparent`，再疊上去（例：第 2 秒出現）：
   ```
   ffmpeg -i 2_剪輯檔/sub.mp4 -i 2_剪輯檔/card.mov -filter_complex "[1:v]setpts=PTS+2/TB[c];[0:v][c]overlay=eof_action=pass[v]" -map "[v]" -map 0:a -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a copy 2_剪輯檔/final.mp4
   ```
7. **輸出**：音量統一並放進成品：
   `ffmpeg -i 2_剪輯檔/final.mp4 -c:v copy -af loudnorm=I=-14:TP=-1.5 -ar 48000 -c:a aac -b:a 192k -movflags +faststart 3_成品/影片名稱_v1.mp4`
   改版遞增 v2、v3，不覆蓋舊版。
8. **封面**：抽一格 `ffmpeg -ss 3 -i 2_剪輯檔/cut.mp4 -frames:v 1 4_封面/base.png`，要加標題就用 HyperFrames 排版。

先交一版讓使用者看，再依回饋修改；每次改完說明改了什麼、有沒有寫進 Style Guide。
