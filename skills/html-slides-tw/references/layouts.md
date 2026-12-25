# 版型與寫法

## 檔案格式

```html
<!--
title: 瀏覽器分頁上的標題
theme: sky
-->
<section class="s cover">…</section>
<section class="s points">…</section>
```

每頁是一個 `<section class="s 版型名稱">`，畫布固定 1920×1080。每頁都可以加：

- `<aside class="notes">備忘稿，換行會保留</aside>`：只出現在講者視窗。
- 任何元素加 `data-step`：按一次才出現一個。只在需要控制節奏時用，PDF 會全部顯示。

## 依內容挑版型

| 內容 | 版型 | 份量上限 |
|---|---|---|
| 開場 | `cover` | 標題兩行，每行 8 字 |
| 目錄 | `agenda` | 5 項 |
| 換章節 | `section` | 標題 10 字 |
| 一句最重要的話 | `statement` | 兩到三行，每行 14 字 |
| 幾個並列重點 | `points` | 5 項，粗體 11 字、說明一行 |
| 前後、方案 A/B | `two` | 每欄 5 項 |
| 一張圖加說明 | `figure`（`flip` 圖在左） | 說明 3 段 |
| 照片本身就是重點 | `full` | 一句話 |
| 2 到 4 個關鍵數字 | `stats` | 每個數字 4 位 |
| 比大小 | `bars` | 7 列，標籤 8 字 |
| 先後步驟 | `steps` | 5 步 |
| 日期時程 | `timeline` | 5 點 |
| 對照明細 | `table` | 7 列、5 欄 |
| 引言 | `quote`（`v` 直書） | 橫書 50 字；直書 3 行，每行 10 字 |
| 團隊、講者 | `people` | 4 人 |
| 結尾 | `closing` | 寫清楚要對方做什麼，不要只寫「謝謝」 |

同一版型不要連用三頁以上。長簡報每 4 到 6 頁放一頁 `statement`、`full` 或 `section` 換氣。

## 寫法

```html
<section class="s cover">
  <h1>主標第一行<br>第二行</h1>
  <p class="sub">副標</p>
  <p class="meta">單位　講者　日期</p>
</section>

<section class="s agenda">
  <h2>今天談<br>三件事</h2>
  <ol><li><b>項目</b><span>一句說明</span></li></ol>
</section>

<section class="s section"><p class="no">1</p><h2>章節名</h2><p>一句說明（可省略）</p></section>

<section class="s statement">
  <p class="big">一句話，<em>重點</em>會變色。</p>
  <p class="src">出處或補充（可省略）</p>
</section>

<section class="s points">
  <h2>結論式標題</h2>
  <ul><li><b>重點</b><span>說明</span></li></ul>
</section>

<section class="s two">
  <h2>標題</h2>
  <div class="cols">
    <div><h3>現在</h3><ul><li>…</li></ul></div>
    <div class="pick"><h3>建議</h3><ul><li>…</li></ul></div>   <!-- pick 用主色強調 -->
  </div>
</section>

<section class="s figure">   <!-- 圖在左：class="s figure flip" -->
  <h2>標題</h2>
  <div class="txt"><p>…</p></div>
  <figure><img src="photo.jpg" alt="描述圖片內容"><figcaption>圖說</figcaption></figure>
</section>

<section class="s full"><img src="photo.jpg" alt="…"><div class="cap"><h2>一句話</h2></div></section>

<section class="s stats">
  <h2>標題</h2>
  <dl><div><dt>指標名稱</dt><dd>68<small>%</small></dd><dd class="note">比較基準或說明</dd></div></dl>
</section>

<section class="s bars">
  <h2>從圖得到的結論</h2>
  <div class="chart">
    <div class="row hi" style="--v:1"><span>最大項</span><div class="bar"><i></i><b>126 人</b></div></div>
    <div class="row" style="--v:.63"><span>其他</span><div class="bar"><i></i><b>79 人</b></div></div>
    <p class="src">資料來源、期間</p>
  </div>
</section>

<section class="s steps"><h2>標題</h2><ol><li><b>步驟</b><span>說明</span></li></ol></section>

<section class="s timeline">
  <h2>標題</h2>
  <ol><li class="now"><time>二月</time><b>事項</b><span>說明</span></li></ol>   <!-- now 標示目前 -->
</section>

<section class="s table">
  <h2>標題</h2>
  <table>
    <thead><tr><th>項目</th><th class="num">金額（元）</th></tr></thead>
    <tbody><tr><td>…</td><td class="num">1,000</td></tr><tr class="hi"><td>合計</td><td class="num">1,000</td></tr></tbody>
  </table>
</section>

<section class="s quote v"><blockquote>直書引言，<br>自己決定斷行。</blockquote><cite>出處</cite></section>

<section class="s people">
  <h2>標題</h2>
  <ul><li><img class="pic" src="a.jpg" alt="姓名"><b>姓名</b><span>職稱</span></li>
      <li><span class="pic">王</span><b>沒有照片時放一個字</b><span>職稱</span></li></ul>
</section>

<section class="s closing">
  <h2>要對方做的事</h2><p>說明</p>
  <img class="qr" src="qr.png" alt="報名網址 QR Code">
  <p class="meta">聯絡方式</p>
</section>
```

`bars` 的 `--v` 是該列數值除以最大值（0 到 1），一定要照實計算，不可為了好看調整。

## 品牌客製

在 `slides.html` 第一頁之前加 `<style>`，覆寫主題變數：

```html
<style>
:root{--accent:#B3261E;--accent-ink:#fff;--hero-bg:#7A1712;--hero-ink:#fff;--hero-accent:#FFD9A0}
</style>
```

| 變數 | 用途 |
|---|---|
| `--bg` `--ink` `--mute` | 內頁底色、文字、次要文字 |
| `--accent` `--accent-ink` | 主色，與放在主色上的文字 |
| `--panel` `--line` `--bar` | 色塊、線條、一般長條 |
| `--hero-bg` `--hero-ink` `--hero-accent` | 封面、章節、結尾的底、文字、數字 |
| `--r` | 圓角 |

- 文字與底色的對比至少 4.5:1。
- 不要主題圖樣、只留純色封面時加：`[data-theme] .s:is(.cover,.section,.closing){background:var(--hero-bg)}`
- Logo 放封面標題上方：`<img src="logo.png" alt="公司名稱" style="height:110px">`，原檔使用，不變形、不改色。
- 只有這六套主題內建的字型會被內嵌。
