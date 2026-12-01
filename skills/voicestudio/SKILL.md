---
name: voicestudio
description: Use when the user wants to turn text into speech, clone or design a voice, add narration or a Chinese voice-over to a video, dub a video into another language, make an audiobook, or transcribe audio into text or SRT subtitles on their own computer, or says 配音, 旁白, 唸稿, 聲音複製, 有聲書, 逐字稿 or 字幕 together with VoiceStudio or local AI voice. Needs VoiceStudio installed and running on the user's computer.
---

# 本機 AI 配音（VoiceStudio）

這個 skill 是 [debpalash/VoiceStudio](https://github.com/debpalash/VoiceStudio)（AGPL-3.0）的中文入口。VoiceStudio 是裝在使用者電腦上的 AI 語音工作室：文字轉語音、聲音複製、聲音設計、影片配音、有聲書、語音轉文字。這裡不複製上游程式碼或文件；API 與 MCP 的實際參數一律以**使用者正在執行的版本**回報的內容為準，上游官方的 `skills/voicestudio/SKILL.md` 與 `docs/mcp.md` 優先於本檔。

## 先確認能不能做

1. **執行位置**：VoiceStudio 跑在使用者自己的電腦上（預設 `http://localhost:3900`）。雲端工作階段連不到使用者的 localhost；這種情況請改用使用者裝置上的 Remote Control，或請使用者在自己電腦開 Claude Code。
2. **有沒有在跑**：先 `GET /health`。連不上就請使用者打開 VoiceStudio App；還沒安裝才進入「安裝」一節。不要另外再裝一套後端，也不要覆蓋現有安裝。
3. **硬體**：有 NVIDIA 顯卡最快；沒有顯卡也能用 CPU，只是慢很多，長稿要先告知預估時間。
4. **模型**：第一次產生語音會下載預設模型（約 2.3 GB）。下載模型、使用雲端翻譯、連到遠端後端都要先問使用者，不要自己決定。

## 安裝（只在使用者同意後）

- **Windows 10/11**：從上游 [Releases](https://github.com/debpalash/VoiceStudio/releases/latest) 下載安裝檔最單純；上游 README 也提供 PowerShell 一行安裝指令，執行前先讓使用者看過指令內容。
- **macOS（Apple Silicon）**：上游 README 有 Homebrew 與 DMG 兩種方式。
- **Linux／Docker**：依上游 README 與 `docs/install/`。Docker 版會要求設定 API 金鑰，不要把金鑰印在對話或檔案裡。
- 裝好後在 App 裡完成首次設定並下載預設模型，再回到「先確認能不能做」第 2 點。

## 兩種連線方式

1. **MCP（建議）**：App 開著時，後端在 `http://localhost:3900/mcp/` 提供 MCP（結尾斜線要留著）。最簡單的做法是在 App 的 **Integrations** 頁面匯出 Claude Code 的 `.mcp.json`。連上後先呼叫 `check_health`、`list_voices`、`list_languages`，工具清單以實際回傳為準。
2. **本機 API**：相容 OpenAI 格式的 `/v1/audio/speech`（文字轉語音）與 `/v1/audio/transcriptions`（語音轉文字），另有更完整的原生端點。先讀 `GET /openapi.json` 和 `GET /v1/audio/voices`，**不要自己猜聲音 ID 或端點**。

## 常用流程

### 唸稿／旁白
1. 確認要用哪個聲音（列出已存的聲音讓使用者挑）、語言（中文是 `zh`／普通話，粵語另有代碼，以 `list_languages` 為準）、輸出格式（預設 WAV）。
2. 長稿先試一小段給使用者聽，確認語氣再整篇生成。段落間停頓可用上游 `docs/expressive-speech.md` 說明的標記。
3. 檢查 HTTP 狀態並確認輸出真的是音訊（錯誤訊息也可能被寫進輸出檔），回報實際檔案路徑、長度與格式。

### 聲音複製
1. **先確認使用者有權使用這個聲音**（自己的聲音，或本人同意）。不確定就停下來問。
2. 需要一段乾淨、無背景音樂的參考錄音。建立聲音後保留原始錄音，不要覆蓋既有的聲音設定。

### 聲音設計
用文字描述性別、年齡、音高、語氣、口音等，先用 `describe_voice` 看哪些描述能對應、哪些對應不到，再建立。

### 影片配音／替影片加旁白
1. 原始影片永遠保留，輸出另存新檔。
2. 保留背景音樂與非人聲音軌（除非使用者要求替換），注意每段配音是否超出原本的時間長度。
3. 翻譯完成不等於配音完成；匯出前檢查缺漏或失敗的片段。
4. 可搭配本 repo 的 `comfyui-music-video` 等影像流程：先出影片，再用這裡產生旁白或配音合成。

### 逐字稿與字幕
上傳音訊後選 `text`（純文字）、`verbose_json`（含時間軸）或 `srt`／`vtt`（字幕）。長錄音先確認語音辨識模型已安裝。

## 授權與規則

- **程式**是 AGPL-3.0，可免費使用（含商用，依 AGPL 條款）。
- **預設聲音模型 OmniVoice 是 CC-BY-NC（不可商用）**。替客戶或商業案子產出前，請使用者在 App 的 Model Manager 確認並改用允許商用的模型。
- 只複製有權使用的聲音；不要用來冒充他人。
- 遇到 401／403 是驗證問題，不要關掉驗證繞過；不要印出金鑰。
- 出錯時讀回應內容，分清楚是後端沒開、缺模型、功能不支援、驗證失敗還是硬體忙碌，再對症處理。不要擅自改用雲端服務或下載模型。
- 沒有實際產出就不要說完成；回報真實的檔案路徑、長度和限制。
