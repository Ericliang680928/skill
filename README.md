# skill

Personal collection of Claude skills.

| Skill | Description |
|---|---|
| [dsm-ransomware-rescue](skills/dsm-ransomware-rescue/SKILL.md) | Defensive rescue for C3RB3R / `.L0CK3D` ransomware on Synology DSM / Linux: preserve memory and keys, decrypt independent copies, Btrfs old-block recovery. Source: [soimy/c3rb3r-rescue](https://github.com/soimy/c3rb3r-rescue). |
| [arch-render](skills/arch-render/SKILL.md) | 建築/室內 AI 視覺化(ComfyUI):草圖轉寫實、照片翻新、虛擬家具佈置、日夜季節天氣變化、文字生成概念圖,可選導覽短片。 |
| [tv-debloat](skills/tv-debloat/SKILL.md) | Android TV / Google TV 瘦身：透過網路 ADB 停用廣告、遙測與預載 App，可選裝簡潔主畫面；只停用不刪除，附還原。Source: [Gathin23/cleanyourtv](https://github.com/Gathin23/cleanyourtv). |

## arch-render 使用方式

### 事前準備(只做一次)
1. 安裝 `python3`,啟動 ComfyUI(預設 `http://127.0.0.1:8188`)。
2. 準備一個寫實風 SDXL(或 Flux)checkpoint,以及 ControlNet(草圖/CAD 用 canny 或 lineart,照片用 depth)。
3. 把 `skills/arch-render/` 複製到 `~/.claude/skills/` 或 `<專案>/.claude/skills/`。
4. 在**你自己的電腦**執行 Claude Code;雲端環境連不到你的 `127.0.0.1`。

### 使用
在放有來源圖的資料夾執行 `claude`,例如:

> 用 arch-render 把 `sketch.jpg` 這張外觀草圖做成寫實渲染,木構兩層住宅,出早上、黃昏、夜晚三張。ComfyUI 是 `http://127.0.0.1:8188`。

> 用 arch-render 幫 `empty_room.jpg` 做虛擬家具佈置,日式無印風和北歐風各一張。

Claude 會:檢查連線 → 判斷任務類型 → 查可用節點與模型 → 產生提示詞清單(請你確認)→ 先試跑 1 張 → 批次出圖到 `renders/`。

### 調整
- 建築形狀跑掉:「降低 denoise」或「提高 ControlNet 強度」。
- 看起來還像草圖:「提高 denoise」。
- 只重跑某幾張:「第 2、4 張換 seed 重跑」。

### 注意
- AI 渲染是概念圖,尺寸、結構、法規、材料規格需由專業人員複核。
- 客戶圖面只上傳到你接受其資料政策的服務。
- 範本未在真實 ComfyUI 上實測,節點名稱可能需依你的安裝調整(Claude 會先查 `/object_info`)。

### 手動指令(進階)
```
python3 skills/arch-render/scripts/comfy_client.py --url URL check
python3 skills/arch-render/scripts/comfy_client.py --url URL models checkpoints
python3 skills/arch-render/scripts/plan_renders.py --task time_season --subject "two-storey timber house" --variants time --pick morning,dusk,night -o renders.json
python3 skills/arch-render/scripts/comfy_client.py --url URL upload house.png
python3 skills/arch-render/scripts/comfy_client.py --url URL run skills/arch-render/templates/img2img_controlnet.json renders.json --image house.png --set ckpt=MODEL.safetensors --set controlnet=CN.safetensors --only 1 --wait
```
