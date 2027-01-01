# Agent Work Map

把你這一年交給 Claude Code 或 Codex 的工作，做成**一張圖**、**一段數據文字**和**一個可以用滑鼠飛進去看的 3D 頁面**。圖和文字可以直接拿去分享，3D 頁面用來看進度、找出還沒收尾的事。

**[打開實際案例](https://romanticamaj.github.io/skills/agent-work-map/)**，用滑鼠轉轉看。

## 你會拿到的三樣東西

**1. 一張方形圖**（3000 × 3000 PNG）

<p>
  <img src="https://raw.githubusercontent.com/romanticamaj/skills/main/docs/agent-work-map/sample-claude.webp" width="49%" alt="範例圖「2026 年，我使用 Claude」：上方是用過的模型，中間每個圓圈是一個專案，下方是總數">
  <img src="https://raw.githubusercontent.com/romanticamaj/skills/main/docs/agent-work-map/sample-codex.webp" width="49%" alt="範例圖「2026 年，我使用 Codex」：上方是用過的模型，中間每個圓圈是一個專案，下方是總數">
</p>

**2. 一段完整數據**，直接貼在對話裡，複製就能發文。跟左邊那張圖一起給的文字長這樣：

```text
2026 年，我使用 Claude

57 個專案
271 個主題，完成 231 個
5 種 Claude 模型
2,366 次子代理派工
1,869 個 session
11,825 個 commit，全部有 Claude 署名
1,306 個合併的 PR，全年開了 1,417 個
347 天有 commit，最長連續 347 天
10 月最忙，一個月 2,032 個 commit

截止 2026 年 12 月 28 日
```

**3. 一個 3D 互動頁面**，單一 HTML 檔案，雙擊就能用瀏覽器開，不用連網

<p>
  <img src="https://raw.githubusercontent.com/romanticamaj/skills/main/docs/agent-work-map/sample-3d-map.webp" width="100%" alt="3D 頁面範例：玻璃球是專案，裡面的藍球和黃球是完成和未完成的主題，左上角可以篩選，下方是時間軸">
</p>
<p>
  <img src="https://raw.githubusercontent.com/romanticamaj/skills/main/docs/agent-work-map/sample-3d-item.webp" width="74%" alt="點進一件還沒合併的主題：右邊寫著下一步、做到哪，還有開發分支和待辦清單的連結">
  <img src="https://raw.githubusercontent.com/romanticamaj/skills/main/docs/agent-work-map/sample-3d-phone.webp" width="21%" alt="同一件主題在手機上的樣子">
</p>

- **轉動和放大**：拖曳轉動，滾輪或兩指縮放，點專案或主題飛進去看。
- **篩選**：還沒收尾、快好了、卡住了、放很久、已換掉。
- **時間軸**：從一月播到現在，看工作怎麼長出來。
- **每件沒收尾的事**：做到哪、卡在哪、下一步，按一下就打開對應的 repo、PR、分支或文件。
- **接著做**：複製一段指令，貼給你的 agent 就能繼續。

*圖、文字和 3D 頁面都是範例，專案和數字全是虛構的。點圖可以放大。*

*In short ([live example](https://romanticamaj.github.io/skills/agent-work-map/)): a skill that turns a year of work with one coding agent into a single shareable picture, the full numbers as text to paste, and an interactive 3D page of what is done, what is stuck and what comes next. The samples in this section are invented data. The live example has real totals and invented names.*

## 實際案例

<a href="https://romanticamaj.github.io/skills/agent-work-map/"><img src="https://raw.githubusercontent.com/romanticamaj/skills/main/docs/agent-work-map/case-3d.webp" width="100%" alt="實際案例的 3D 頁面：119 個專案、1,158 件工作，1,019 件完成"></a>

[這個 3D 頁面](https://romanticamaj.github.io/skills/agent-work-map/)來自作者 2026 年交給 Claude 的工作：119 個專案、1,158 件工作，完成 1,019 件，還有 85 件沒收尾。電腦和手機都能開。

專案名稱、主題和進度說明都改過，總數和每件工作的狀態是真的。各專案的數字取概數，日期挪動了幾天，GitHub 連結也拿掉了。

## 怎麼看這張圖

- **一個大圓是一個專案**，commit 越多，圓越大。
- **裡面的小圓是做過的主題**：藍色是完成的，黃色是還沒完成的。
- **上方的綠線**是哪個模型寫了哪個專案的 commit。
- **左下的紅線**是派出去的子代理。
- **最下面一排**是總數：專案、主題、模型、子代理、session、commit、合併的 PR。

紀錄裡查不到的數字不會出現。例如全年開了幾個 PR，要讓它連 GitHub 才數得到。

## 安裝和使用

需要 Python 3.9 以上、git，以及 Chrome、Edge 或其他能出圖的工具（清單在 [`SKILL.md`](SKILL.md)）。

**Codex**

```bash
npx skills add romanticamaj/skills --skill agent-work-map -a codex -g
```

打開 Codex，輸入：

```text
$agent-work-map 幫我做一張今年的圖
```

**Claude Code**

```bash
claude plugin install workflows --marketplace romanticamaj/skills
```

打開 Claude Code，輸入：

```text
/workflows:agent-work-map 幫我做一張今年的圖
```

它會先問你兩件事：圓圈上要寫專案或產品名稱，還是 repo 名；以及能不能去 GitHub 讀 PR 和分支，找回被壓成一個 commit 的歷史，並確認 3D 頁面上的連結。畫圖前會列出所有名稱，讓你改掉或藏起不想公開的。

3D 頁面最花時間，因為每件沒收尾的事都要回 repo 重讀一次。只想要圖和文字的話，跟它說不用做 3D 頁面。

## 分享之前

圖上只有專案名稱。3D 頁面還有主題名稱、卡在哪、下一步、分支名稱和私人 repo 的連結，所以把它當成自己看的檔案。要給別人看，先整頁看過一次，請 agent 把不想公開的專案藏起來再重做。

## 它會讀什麼

- 你電腦上 Claude Code 或 Codex 的 session 紀錄。
- 你電腦上各個 repo 的 git 歷史。

腳本不會上傳任何東西，也不會改動你的紀錄和 repo。不過整理主題時，你的 agent 會讀到 commit 標題和每個 session 的第一句話，做 3D 頁面時也會讀到相關的文件和程式，這些會進到你和它的對話裡。不想被讀到的專案，先跟它說要跳過。

## 可靠嗎

- 每個數字都由腳本從紀錄裡數出來，不靠估計。
- 只算這個 agent 的工作：commit 上有它的署名，或 session 紀錄看得到是它做的。別的 agent 署名的、看不出是誰做的，都不算進來。
- 出圖前會另開一個子代理從頭重數一次，兩邊不一樣就先找原因。
- 3D 頁面上的連結都先用 git 或 GitHub 查過，查不到的不會放上去。
- 「下一步」會標明是文件裡寫的，還是 agent 讀完後的推測。判斷不了的主題會標成「看不出狀態」，不會硬猜。
- Claude Code 預設只留 30 天的 session 紀錄，所以更早的 session 和子代理會偏少，圖上會標 `*`。

Cursor、Copilot、Gemini 等其他 agent 只能從 commit 的署名來數，結果裡不會有 session 和子代理。

## 授權

[MIT](https://github.com/romanticamaj/skills/blob/main/LICENSE)。3D 頁面使用 [three.js](https://threejs.org)（MIT）。
