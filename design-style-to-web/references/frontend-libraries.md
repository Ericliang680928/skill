# 前端套件選用

先看內容需要什麼，再選套件。CSS 與原生 JS 做得到就不載入；一頁通常 1–2 個，3D 只選一個（Spline 或 Three.js）。

| 套件 | 適合做什麼 | 典型場景 | 前提與代價 |
|---|---|---|---|
| **ECharts** | 長條圖、折線圖、圓餅圖、動態排名、數據看板 | 各縣市排名變化、業務成長看板、營運回顧 | 要有真實數據，不可編造 |
| **Spline** | 3D 模型、產品旋轉、空間展示、可互動模型 | 耳機、手機、汽車、空間、設備展示 | 要有使用者在 Spline 匯出的 `.splinecode` 網址；檔案大 |
| **GSAP** | 捲動動畫、文字動畫、拖曳、路徑運動、時間軸動效 | 作品集輪播、發表會頁面、章節轉場、卡片吸附 | 最輕，多數展示頁首選；標準授權免費但非 MIT，條款見 gsap.com/standard-license |
| **Three.js** | 自訂 3D 場景、粒子、光影、鏡頭運動 | 科技發表、工業展示、沉浸式封面 | 程式碼最多，要自己處理效能 |

需要 3D 時：有現成 Spline 場景 → Spline；沒有場景、可用幾何或粒子表現 → Three.js；要特定產品的寫實模型但沒有模型檔 → 向使用者要檔案，或改用圖片。

## 載入方式
版本固定，不用 `@latest`。以下版本查於 2026-12；要更新時用 `npm view <套件> version` 確認。

```html
<!-- ECharts -->
<script src="https://cdn.jsdelivr.net/npm/echarts@6.1.0/dist/echarts.min.js"></script>

<!-- GSAP：外掛按需載入（ScrollTrigger、Draggable、InertiaPlugin、SplitText、MotionPathPlugin） -->
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.1/dist/gsap.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.1/dist/ScrollTrigger.min.js"></script>

<!-- Three.js：只有 ES module，沒有全域 THREE -->
<script type="importmap">{"imports":{
  "three":"https://cdn.jsdelivr.net/npm/three@0.188.0/build/three.module.js",
  "three/addons/":"https://cdn.jsdelivr.net/npm/three@0.188.0/examples/jsm/"}}</script>

<!-- Spline -->
<script type="module" src="https://cdn.jsdelivr.net/npm/@splinetool/viewer@2.0.259/build/spline-viewer.js"></script>
<spline-viewer url="使用者提供的 .splinecode 網址"></spline-viewer>
```

ES module 的自寫程式放在 `<script type="module">`。需要離線使用時，把檔案下載到 `vendor/` 並改用相對路徑；`file://` 直接開啟時 Three.js 的本機 module 會被瀏覽器擋，須用本機伺服器。發布平台若禁止外部腳本，把 ECharts／GSAP 內嵌進 HTML。

## 使用規則

**ECharts**
```js
const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
const chart = echarts.init(el);
chart.setOption({ animation: !reduce, aria: { enabled: true }, /* 顏色與字體取自 CSS 變數 */ });
new ResizeObserver(() => chart.resize()).observe(el);
```
容器要有明確高度。動態排名用 `realtimeSort: true` 搭配 `label.valueAnimation`，並提供播放／暫停。關鍵數字另用文字寫出。

**GSAP**
```js
gsap.registerPlugin(ScrollTrigger);
gsap.matchMedia().add('(prefers-reduced-motion: no-preference)', () => {
  gsap.from('.card', { y: 40, opacity: 0, stagger: .1, scrollTrigger: { trigger: '.cards', start: 'top 80%' } });
});
```
用 `gsap.from`，讓 HTML 預設就看得到，套件沒載入時內容不會消失。釘住捲動（pin）一頁最多一段，手機上縮短或取消。`Draggable` 之外要另給按鈕或鍵盤操作。

**Three.js**
`renderer.setPixelRatio(Math.min(devicePixelRatio, 2))`；離開畫面或分頁隱藏時停止算圖；減少動態時只畫一張靜態畫面；監聽容器尺寸更新相機比例。

**Spline／Three.js 共同**：WebGL 失敗或載入中要顯示靜態替代圖；canvas 不可攔住頁面捲動；3D 不放首屏必要文字。
