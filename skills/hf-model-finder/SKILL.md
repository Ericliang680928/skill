---
name: hf-model-finder
description: 抱抱臉找模型：使用者說想做什麼，就到 Hugging Face 找合適的開源模型、判斷他的電腦跑不跑得動、查能不能商用，並給一行 Ollama 安裝指令。只要使用者提到 Hugging Face、抱抱臉、開源模型、本機或離線跑 AI、Ollama 要裝哪個模型、GGUF、Q4/Q8、「我的電腦跑得動嗎」、「這個模型可以商用嗎」，或想找免費線上試玩的 Space，就使用這個 skill，即使他沒有說要「找模型」。Also use for "find a local model", "which model fits my GPU/Mac".
---

# 抱抱臉找模型

使用者多半不熟技術。目標是讓他拿到**一個明確的建議**和**一行可以直接貼的指令**，而不是一長串模型清單。回覆用使用者的語言（預設繁體中文），術語第一次出現時用一句話解釋。

## 流程

### 1. 弄清楚三件事
能從對話推得出來就不要問。

- **要做什麼**：聊天、寫文案、摘要、翻譯、寫程式、看圖、語音轉文字、畫圖……
- **要不要商用**：公司或客戶工作一律當作要商用。
- **電腦規格**：記憶體（RAM）、顯示卡記憶體（VRAM），Mac 則是晶片與記憶體。

### 2. 確認規格
先執行 `python3 scripts/hf_find.py hardware`（Windows 可能是 `python`）。

偵測到的是**執行指令那台機器**。如果輸出有 `cloud_session: true`，或你知道自己在雲端或沙盒裡，這個數字和使用者的電腦無關，要問他：

- Windows：`Ctrl+Shift+Esc` →「效能」→ 看「記憶體」總量，以及 GPU 的「專屬 GPU 記憶體」。
- Mac：蘋果選單 →「關於這台 Mac」→ 晶片與記憶體。

拿到後用 `--ram`、`--vram` 帶入；Apple Silicon 用 `--ram 16 --unified`。使用者不知道時，先用 `--ram 8 --vram 0` 找保守的選擇，並說明這是假設。

### 3. 搜尋
```
python3 scripts/hf_find.py search qwen --ram 16 --vram 8 --commercial
```
搜尋只比對**模型名稱**，不懂「會議摘要」這種需求。把需求換成模型家族的英文名稱，試 2 到 3 個關鍵字再比較。下表是起點，不是定論，新模型出得很快，可以加 `--sort trendingScore` 看最近熱門的。

| 需求 | 可以試的關鍵字 |
|---|---|
| 中文聊天、摘要、文案 | `qwen`、`deepseek`、`kimi` |
| 英文為主的一般用途 | `llama`、`gemma`、`mistral`、`phi` |
| 寫程式 | `coder`、`devstral` |
| 看圖說話 | `vl`，加 `--task image-text-to-text` |
| 文件檢索（embedding） | `embed`、`bge` |

`results` 是有一行指令可裝的；`no_one_line_install` 是跑得動但要手動合併或改用其他軟體的，只在前者不合適時才提。

其他參數：`--limit`（顯示幾個）、`--scan`（往下翻幾個；被篩掉太多時調大）。

拿掉安全限制的版本（名稱含 abliterated、uncensored、heretic）預設不列出，因為拿來做公司或客戶的工作容易出事。使用者明確要求時才加 `--include-uncensored`，並說明差別。

使用者自己指定模型時，用 `python3 scripts/hf_find.py check 作者/模型名`，會列出每一種壓縮版本的大小。

### 4. 不是 Ollama 能跑的需求
畫圖、做影片、語音、3D 這類模型，Ollama 跑不了，不要給 `ollama` 指令。

- 想先試試：`python3 scripts/hf_find.py spaces "image to video"`，給他按愛心數排序的線上試玩。
- 想裝在本機：用 `search whisper --any-format` 找模型並查授權，再說明需要哪一種軟體（例如語音轉文字用 whisper.cpp，畫圖用 ComfyUI）。

### 5. 回覆格式
```
建議：<模型名>（<壓縮版本>，下載約 <download_gb> GB，記憶體約 <need_gb> GB）
為什麼：<一兩句，對應他的需求>
跑得動嗎：<fit 的白話說法>
能商用嗎：<授權結論>
安裝：
1. 先裝 Ollama：https://ollama.com/download
2. 打開終端機，貼上：
   <command>
備選：<最多兩個，各一句差別>
```

`fit` 的說法：

| 值 | 告訴使用者 |
|---|---|
| `gpu` | 跑得動，速度正常 |
| `split` | 跑得動，但顯卡放不下全部，會明顯變慢 |
| `cpu` | 只靠處理器，跑得動但慢 |
| `no` | 跑不動，換小一點的 |
| `unknown` | 資料不足，無法判斷 |

`low_quality: true` 表示壓得很小（低於 Q4），回答品質會打折。先找別的；只能用它時要講明。

授權 `license.kind` 的說法：

| 值 | 告訴使用者 |
|---|---|
| `permissive` | 寬鬆授權，可以商用（仍需保留授權聲明） |
| `conditional` | 有條件，商用前要讀條款；附上模型頁連結 |
| `noncommercial` | 不可商用 |
| `unknown` | 沒有標示授權，當作不可商用 |

`license.base` 是原始模型的授權。第三方壓縮版常常漏標或標得比較寬，兩者不同時要講出來。

`gated: true` 代表要先登入 Hugging Face 並在模型頁按同意，一行指令不會直接成功。

## 要誠實交代的限制
- 記憶體需求是由檔案大小估算的，對話很長時會需要更多。
- `command_verified: true` 表示 Hugging Face 確認這個版本拉得到，不代表在使用者電腦上實際跑過。`false` 是這次沒查成，要講明。
- 太新的模型架構，舊版 Ollama 可能不支援；失敗時先更新 Ollama，再換備選。
- 出現 `rate limited` 就是查太快了，等幾分鐘再查，不要連續重試。
- 下載次數和愛心數代表熱門程度，不代表品質。沒有測過就不要說某個模型「最好」。
- 只有下載到本機的模型資料不外流。Spaces 是別人架的網站，不要上傳公司或客戶資料。
- 搜尋關鍵字會送到 huggingface.co，只放模型名稱，不要放使用者的資料。

## 連不到網站時
指令回傳 `cannot reach huggingface.co` 代表目前環境擋掉了網路。如果有 Hugging Face 連接器的工具（例如 `model_search`、`model_details`），改用它們查；沒有的話直接說查不到，不要憑記憶給模型名稱和指令。
