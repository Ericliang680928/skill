---
name: tv-debloat
description: Debloat an Android TV or Google TV over network ADB with the open-source CleanYourTV project, disabling ads, telemetry and unwanted preinstalled apps and optionally installing its clean launcher. Use when the user wants to clean up, speed up, remove ads from or replace the home screen of an Android/Google TV. Needs a computer on the same Wi-Fi as the TV.
---

# Android TV 瘦身（CleanYourTV）

這個 skill 是 [Gathin23/cleanyourtv](https://github.com/Gathin23/cleanyourtv)（MIT 授權）的中文入口。實際的工具、停用清單、啟動器原始碼和安全規則都在上游專案裡，這裡不複製，只負責帶使用者走完流程。上游的 `PROMPT.md` 與 `AGENTS.md` 永遠優先於本檔；兩者衝突時以上游為準。

## 先確認能不能做

1. **電視系統**：只支援 Android TV／Google TV。Samsung（Tizen）、LG（webOS）、Roku、Vizio、Hisense VIDAA 沒有 ADB，不能用；改給使用者 https://cleanyour.tv/not-android 用遙控器關追蹤。Fire TV 只能部分清理，也不能換主畫面。
2. **執行位置**：必須在**和電視同一個區域網路**、能跑終端機指令的電腦上執行。雲端工作階段連不到使用者家裡的電視；這種情況請改用使用者裝置上的 Remote Control，或請使用者在自己電腦開 Claude Code。
3. **機型清單**：先在上游 `examples/README.md` 找使用者的型號、地區與韌體。有清單不代表能裝啟動器（需 Android 8.0／API 26 以上）。沒有完全相符的機型時，**不要直接套用其他機型的清單**，以實機掃描結果為準。
4. **編譯啟動器需要**：Python 3、完整 JDK 17–22（JDK 23 以上不行）、Android SDK Platform 34 與 Build Tools 34.x。只清理不換主畫面時只需要 Python 3。

## 流程

1. **取得上游專案**：`git clone https://github.com/Gathin23/cleanyourtv`，在該資料夾內工作，並完整閱讀 `AGENTS.md` 與 `PROMPT.md`。使用上游的 `tools/`（`tv.py`、`disable.sh`、`recovery.py`）和 `launcher/build-and-install.sh`，不要自己重寫，因為安全檢查都在這些腳本裡。
2. **電視端設定**（請使用者操作）：設定 → 裝置偏好設定 → 關於 → 在「版本號碼」連按七次確定 → 開發人員選項 → 開啟 USB 偵錯（有網路／ADB 偵錯也一起開）。若只有「無線偵錯」，依上游 `tools/native-adb.md` 配對。提醒：部分電視開 USB 偵錯會切斷 USB 埠供電，接 USB 網卡的要一次做完。
3. **連線與備份**：依 `PROMPT.md` 連上電視，在任何變更前把完整套件清單、已停用清單、`getprop` 與設定備份到 `backup/`。
4. **問清楚需求**：家人常用哪些串流 App、要不要保留語音助理、Chromecast、Miracast、系統更新，快捷列放哪幾個 App。這些都要先問，不要自己決定。
5. **小批次停用**：每份清單先用 `tools/recovery.py --save` 建立還原紀錄，再用 `tools/disable.sh <清單>` 套用，批次之間用 `tools/tv.py --screenshot` 截圖確認。有 `com.cvte.*` 套件的電視要照上游 CVTE 說明另外處理。
6. **（可選）安裝啟動器**：編輯 `launcher/.../values/config.xml` 或用 `tools/theme.sh` 套主題，再跑 `launcher/build-and-install.sh`。
7. **驗收**：重新開機後用 `pm list packages -d` 核對、測試 App 開啟、遙控器、輸入來源（HDMI）與還原方式。
8. **收尾**：關閉無線偵錯、網路／ADB 偵錯（不需要時也關 USB 偵錯），並確認 5555 連接埠已關。

## 不可違反的規則（摘自上游，細節以上游為準）

- **只停用，絕不解除安裝**：用 `pm disable-user --user 0`，不用 `pm uninstall`。
- **先備份再動手**，並保留每份清單的還原紀錄。
- **不停用電視必需元件**：電視／輸入來源服務、遙控器與藍牙配對、螢幕鍵盤、Play 商店、Play 服務與 Android 核心套件。
- **不啟動任何工廠或測試 App**。
- **保留 Home 保護**：新啟動器裝好並確認可用後，才停用原廠啟動器。
- **電視拒絕時就停下來說明**，不要用 root 或其他方式繞過。
- 不要把 IP、Wi-Fi 名稱、帳號等個資放進截圖或公開分享的檔案。

## 還原

依上游 README「還原原廠主畫面與應用程式」一節，用 `~/.cleanyourtv/` 中的還原紀錄與 `backup/` 的備份重新啟用套件，並切回原廠主畫面。
