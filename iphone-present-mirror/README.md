# iPhone 簡報鏡像（Windows）

把 iPhone 畫面無線投到 Windows 電腦，一邊用 PowerPoint 放簡報，一邊用手操作 iPhone。用快捷鍵決定觀眾在投影機上看到什麼。

| 快捷鍵 | 模式 | 投影機（觀眾） | 筆電（你） |
|---|---|---|---|
| **F9** | 簡報模式 | 只有 PPT | 右上角有手機小視窗 |
| **F10** | 手機全螢幕 | iPhone 畫面放大，旁邊補黑邊 | 簡報者檢視畫面 |
| **F11** | 子母畫面 | PPT 加右下角的手機畫面 | 簡報者檢視畫面 |
| **F8** | 隱藏／顯示手機 | 立刻收掉手機畫面（緊急用） | |
| **Ctrl+F8** | 切換橫／直向 | 手機轉成橫向時按一下 | |

> Windows 不允許程式註冊單獨的 F12，所以緊急隱藏改用 **F8**。筆電如果要按 Fn 才能用 F 鍵，可以在 `config.json` 改成其他按鍵。

PowerPoint 放映時，在投影片的**備忘稿**寫 `#phone`，翻到那一頁就會自動切成手機全螢幕；寫 `#pip` 會切成子母畫面。翻到沒有標籤的頁面，會自動回到簡報模式。

## 運作方式

```
iPhone ─(AirPlay 螢幕鏡像)─▶ uxplay-windows（免費開源的 AirPlay 接收器，UxPlay 的 Windows 版）
                                   │ 鏡像視窗
你按快捷鍵 ─▶ PresentMirror ──────┤ 移動、縮放、置頂、隱藏這個視窗
                                   └─ 讀取 PowerPoint 目前頁數與備忘稿
```

## 安裝（一個安裝檔搞定）

1. 下載 `PresentMirror-Setup-x.y.z.exe`，雙擊安裝。
   - Windows 可能會跳出「Windows 已保護您的電腦」，因為安裝檔沒有數位簽章。按「其他資訊」→「仍要執行」。
2. 安裝時保留勾選「**下載並安裝 uxplay-windows**」。安裝程式會自動下載它（約 92 MB），核對檔案完整後一起裝好，不需要另外安裝 Bonjour。
3. 第一次執行時 Windows 防火牆如果詢問，請按「**允許**」（私人和公用網路都勾選）。
4. 從開始選單執行「**環境檢查（上台前）**」，確認沒有 ❌。

## 使用

1. 投影機接上後按 **Win+P**，選「**延伸**」。
2. 從開始選單打開「**iPhone 簡報鏡像**」。右下角系統匣會出現藍色圖示，uxplay-windows 也會自動開啟。如果 uxplay-windows 的系統匣圖示顯示 AirPlay 停止，右鍵選擇開始（Start AirPlay）。
3. iPhone：控制中心 → 螢幕鏡像輸出 → **PresentMirror**（安裝時沒勾改名的話，名稱是 uxplay-windows）。
4. 打開 PowerPoint，按 F5 開始放映，用 F9、F10、F11、F8 切換。

系統匣圖示按右鍵可以切換模式、**編輯設定檔**、開啟紀錄檔或結束。設定檔和紀錄檔放在 `%LOCALAPPDATA%\PresentMirror\`。

## 設定檔 config.json

| 欄位 | 說明 |
|---|---|
| `receiver.launch` | 接收器程式的位置，沒在執行時會自動開啟它（預設是 uxplay-windows） |
| `receiver.process_names` | 依執行檔名稱找鏡像視窗。改用 AirServer 等其他軟體時，填它的執行檔名稱 |
| `receiver.window_title_contains` | 改用視窗標題來找鏡像視窗（選填） |
| `receiver.command` | 進階：自行編譯 UxPlay 時，由本程式直接啟動它的指令（設定後會忽略 launch） |
| `projector_monitor` | `null` 表示自動選擇（非主螢幕的那個）。也可以填「環境檢查」列出的螢幕編號 |
| `phone_aspect` | 偵測不到時採用的手機畫面寬高比（直向 iPhone 約 0.46） |
| `presenter` | 簡報模式下筆電上小視窗的位置（`corner`：top-left、top-right、bottom-left、bottom-right）、高度比例和是否置頂 |
| `pip` | 子母畫面的位置與高度比例（相對投影機高度） |
| `hotkeys` | 快捷鍵，例如 `"F9"`、`"Ctrl+Alt+P"`、`"PageDown"` |
| `powerpoint.auto_switch` | 是否依備忘稿標籤自動切換 |

## 常見問題

| 狀況 | 解法 |
|---|---|
| iPhone 找不到 PresentMirror | 確認兩邊在同一個網路；場地 Wi-Fi 常會隔離裝置，改用 **iPhone 個人熱點** 讓筆電連上最穩。確認 uxplay-windows 的系統匣圖示是「開始」狀態，並在防火牆允許 uxplay-windows |
| 電腦睡眠喚醒後連不上 | uxplay-windows 已知問題：結束 uxplay-windows 再重新開啟，或重新開機 |
| 剛連上時畫面卡住不動 | uxplay-windows 已知問題：在 iPhone 上停止鏡像再連一次 |
| 有畫面但延遲很大 | 筆電接上電源、關閉省電模式；靠近無線基地台或改用熱點；關掉其他占用網路的程式 |
| 快捷鍵沒有反應 | 筆電可能要按 Fn；或按鍵被其他程式占用（啟動時會跳出提示），在 `config.json` 改成別的鍵 |
| 按 F9 後簡報筆翻不了頁 | 程式會自動把焦點還給 PowerPoint。如果還是不行，用滑鼠點一下投影片畫面 |
| 自動切換沒作用 | PowerPoint 和本程式要用同樣的權限執行（都不要用「系統管理員身分」）。備忘稿要寫在「備忘稿」欄，不是投影片上 |
| 手機轉橫向後子母畫面比例不對 | 按 Ctrl+F8 |
| 某些 App 投出去是黑畫面 | Netflix 這類有版權保護的 App 會擋鏡像，這是系統限制，沒辦法繞過 |

## 上台前檢查清單

- [ ] 筆電接上電源，關閉省電模式
- [ ] iPhone 打開「專注模式」（避免通知被看到），電量 50% 以上
- [ ] 網路連得上（優先用 iPhone 熱點）
- [ ] Win+P 設成「延伸」
- [ ] 執行「環境檢查（上台前）」，沒有 ❌
- [ ] F9、F10、F11、F8 各按一次
- [ ] 從第一頁到最後一頁完整彩排一次

## 進階：不用安裝檔（直接跑 Python）

1. 安裝 Python 3.10 以上（勾選 Add python.exe to PATH）和 uxplay-windows（https://github.com/leapbtw/uxplay-windows/releases ）。
2. 執行 `install.bat` 安裝套件，再用 `check.bat` 檢查、`start.bat` 啟動（`start_debug.bat` 可看即時訊息）。
3. 想自行編譯 UxPlay（MSYS2），請參考 https://github.com/FDH2/UxPlay 的 Windows 說明，再把 `config.json` 的 `receiver.command` 設成 uxplay.exe 的啟動指令，並以系統管理員身分執行 `setup_firewall.bat`。

## 開發者

```
python -m unittest discover -s tests   # 模式切換與版面計算的邏輯測試（任何系統都能跑）
python tests/smoke_windows.py           # Windows 上的視窗控制測試（用記事本模擬鏡像視窗）
```
安裝檔由 GitHub Actions（`.github/workflows/present-mirror-windows.yml`）在 Windows 主機上建置：先跑上面兩項測試，再用 PyInstaller 打包、Inno Setup（`installer/PresentMirror.iss`）產生 `PresentMirror-Setup-x.y.z.exe`。

檔案：`present_mirror.py`（主程式、系統匣、檢查）、`controller.py`（模式邏輯）、`layout.py`（版面計算）、`keys.py`（快捷鍵解析）、`wincontrol.py`（Windows API）、`ppt.py`（PowerPoint COM）。

uxplay-windows 由 leapbtw 開發（GPL-3.0），本安裝檔只在安裝時從它的 GitHub 發佈頁下載官方安裝檔並核對 SHA-256，未修改其內容。
