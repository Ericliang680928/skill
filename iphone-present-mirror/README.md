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
iPhone ─(AirPlay 螢幕鏡像)─▶ UxPlay（免費開源的 AirPlay 接收器）
                                   │ 鏡像視窗
你按快捷鍵 ─▶ present_mirror.py ──┤ 移動、縮放、置頂、隱藏這個視窗
                                   └─ 透過 COM 讀取 PowerPoint 目前頁數與備忘稿
```

---

## 第 1 步：安裝 UxPlay（只做一次，大約 20 分鐘）

UxPlay 是讓 Windows 接收 iPhone 畫面的程式，官方以原始碼發佈，要用 MSYS2 編譯。

1. **安裝 Bonjour SDK**：到 Apple Developer 網站（https://developer.apple.com/download/all/ ，用免費的 Apple ID 登入）搜尋 *Bonjour SDK for Windows*，下載並安裝。這會同時安裝 Bonjour 服務，讓 iPhone 能找到這台電腦。
2. **安裝 MSYS2**：從 https://www.msys2.org 下載並安裝到預設位置 `C:\msys64`。
3. 從開始選單打開 **「MSYS2 UCRT64」**（不是其他版本），依序貼上下列指令：
   ```bash
   pacman -Syu --noconfirm
   pacman -S --needed --noconfirm git mingw-w64-ucrt-x86_64-cmake mingw-w64-ucrt-x86_64-gcc \
     mingw-w64-ucrt-x86_64-ninja mingw-w64-ucrt-x86_64-libplist mingw-w64-ucrt-x86_64-openssl \
     mingw-w64-ucrt-x86_64-gstreamer mingw-w64-ucrt-x86_64-gst-plugins-base \
     mingw-w64-ucrt-x86_64-gst-plugins-good mingw-w64-ucrt-x86_64-gst-plugins-bad \
     mingw-w64-ucrt-x86_64-gst-libav
   git clone https://github.com/FDH2/UxPlay.git
   cd UxPlay && mkdir build && cd build
   cmake .. -G Ninja
   ninja install
   ```
   （第一行如果要求關閉視窗，就重開「MSYS2 UCRT64」再執行一次。cmake 如果說找不到 Bonjour，先執行 `export BONJOUR_SDK_HOME="/c/Program Files/Bonjour SDK"` 再重跑 cmake。）
4. 完成後應該會有 `C:\msys64\ucrt64\bin\uxplay.exe`。
5. **防火牆**：在 `setup_firewall.bat` 上按右鍵，選「以系統管理員身分執行」。
6. **測試**：打開「命令提示字元」，執行下面這行，再到 iPhone 的「控制中心 → 螢幕鏡像輸出」選擇 **PresentMirror**：
   ```
   C:\msys64\ucrt64\bin\uxplay.exe -n PresentMirror -nh -vs d3d11videosink
   ```
   畫面出現，而且延遲大約在 0.5 秒以內，第 1 步就完成了。按 Ctrl+C 結束。如果沒有畫面，先拿掉 `-vs d3d11videosink` 再試一次，再把 `config.json` 裡的 `receiver.command` 改成可以用的參數組合。

> 不想自己編譯的話，也可以改用 AirServer 或 LonelyScreen 這類現成的接收軟體：把 `config.json` 的 `receiver.command` 設為 `[]`，`receiver.window_title_contains` 填入那個軟體視窗標題裡的文字（例如 `"AirServer"`），並自行先開啟那個軟體。

## 第 2 步：安裝本程式

1. 安裝 Python 3.10 以上（https://www.python.org ，安裝時勾選 **Add python.exe to PATH**）。
2. 把整個 `iphone-present-mirror` 資料夾複製到電腦上。
3. 執行 `install.bat`，安裝 pywin32、pystray 和 Pillow。
4. 執行 `check.bat`，全部顯示 ✅ 就可以使用。

## 第 3 步：使用

1. 投影機接上後按 **Win+P**，選「**延伸**」。
2. 執行 `start.bat`，右下角系統匣會出現藍色圖示（右鍵可以選模式或結束）。
3. iPhone：控制中心 → 螢幕鏡像輸出 → **PresentMirror**。
4. 打開 PowerPoint，按 F5 開始放映，用 F9、F10、F11、F8 切換。

第一次使用或遇到問題時，改用 `start_debug.bat`，可以看到即時訊息。紀錄會寫在 `present_mirror.log` 和 `uxplay.log`。

想做成雙擊就能用的 exe：執行 `build_exe.bat`，產生 `dist\PresentMirror.exe`，使用時要和 `config.json` 放在同一個資料夾。

## 設定檔 config.json

| 欄位 | 說明 |
|---|---|
| `receiver.command` | 啟動 UxPlay 的指令。`-n` 後面是 iPhone 上看到的名稱 |
| `receiver.window_title_contains` | 改用其他接收軟體時，用視窗標題來找鏡像視窗 |
| `projector_monitor` | `null` 表示自動選擇（非主螢幕的那個）。也可以填 `check.bat` 列出的螢幕編號 |
| `phone_aspect` | 偵測不到時採用的手機畫面寬高比（直向 iPhone 約 0.46） |
| `presenter` | 簡報模式下筆電上小視窗的位置（`corner`：top-left、top-right、bottom-left、bottom-right）、高度比例和是否置頂 |
| `pip` | 子母畫面的位置與高度比例（相對投影機高度） |
| `hotkeys` | 快捷鍵，例如 `"F9"`、`"Ctrl+Alt+P"`、`"PageDown"` |
| `powerpoint.auto_switch` | 是否依備忘稿標籤自動切換 |

## 常見問題

| 狀況 | 解法 |
|---|---|
| iPhone 找不到 PresentMirror | 確認兩邊在同一個網路；場地 Wi-Fi 常會隔離裝置，改用 **iPhone 個人熱點** 讓筆電連上最穩。確認 Bonjour 服務執行中（`check.bat`），並重跑 `setup_firewall.bat` |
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
- [ ] 執行 `check.bat`，全部 ✅
- [ ] F9、F10、F11、F8 各按一次
- [ ] 從第一頁到最後一頁完整彩排一次

## 開發者

```
python -m unittest discover -s tests   # 模式切換與版面計算的邏輯測試（任何系統都能跑）
```
檔案：`present_mirror.py`（主程式、系統匣、檢查）、`controller.py`（模式邏輯）、`layout.py`（版面計算）、`keys.py`（快捷鍵解析）、`wincontrol.py`（Windows API）、`ppt.py`（PowerPoint COM）。
