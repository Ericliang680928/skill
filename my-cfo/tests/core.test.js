// 執行：node my-cfo/tests/core.test.js
const test = require("node:test"), assert = require("node:assert/strict"), fs = require("fs"), path = require("path"), vm = require("vm");
const html = fs.readFileSync(path.join(__dirname, "../index.html"), "utf8");
const C = vm.runInThisContext(/<script id="core">([\s\S]*?)<\/script>/.exec(html)[1] + ";Core");
const mk = (list, set = {}) => C.normState({ tx: list.map((t, i) => ({ id: "t" + i, date: "2026-01-10", ...t })), set });
const B = (type, net, o = {}) => ({ book: "b", type, net, ...o });
const balanced = s => { for (const d of ["2025-12-31", "2026-01-31", "2026-06-30", "2027-12-31"]) { const b = C.bs(C.lines(s), d); assert.equal(b.ta, b.tl + b.te, d); } };

test("每種交易的分錄都借貸平衡，資產負債表兩邊相等", () => {
  const list = [];
  for (const type of Object.keys(C.BT)) for (const settle of ["now", "later", "me"]) for (const ded of [true, false]) for (const k of ["C", "X", "A"])
    list.push(B(type, 1000, { tax: 50, settle, ded, k, voucher: "inv", cat: "甲", paid: ded ? "2026-03-02" : "" }));
  const s = mk(list, { openDate: "2026-01-01", openCash: 5000, openVat: 100, openOwner: 9000 });
  for (const t of s.tx) assert.equal(C.journal(t).reduce((n, l) => n + l.dr - l.cr, 0), 0, t.type);
  balanced(s);
});
test("損益：未稅收入、不可扣抵稅額併入費用、設備不算費用", () => {
  const s = mk([B("sale", 10000, { tax: 500 }), B("buy", 4000, { tax: 200, voucher: "inv", ded: true, k: "C", cat: "進貨成本" }), B("buy", 1000, { tax: 50, voucher: "inv", ded: false, k: "X", cat: "交際費" }), B("buy", 30000, { k: "A", cat: "設備" }), B("misc", 10)]);
  const p = C.pl(C.lines(s), "2026-01-01", "2026-12-31");
  assert.deepEqual([p.sum.R, p.sum.C, p.gp, p.sum.X, p.profit], [10000, 4000, 6000, 1050, 4960]);
});
test("應收帳款：收款前不是現金，收款後才是", () => {
  const L = C.lines(mk([B("sale", 1000, { tax: 50, settle: "later", paid: "2026-02-05" })]));
  assert.equal(C.bal(L, "現金及存款", "2026-01-31"), 0); assert.equal(C.bal(L, "應收帳款", "2026-01-31"), 1050);
  assert.equal(C.bal(L, "現金及存款", "2026-02-28"), 1050); assert.equal(C.bal(L, "應收帳款", "2026-02-28"), 0);
});
test("公私往來：代墊不算個人支出，公司代付才算", () => {
  const s = mk([B("buy", 1000, { settle: "me" }), B("loan", 500), B("repay", 300), B("draw", 200, { pcat: "餐飲" })]);
  const p = C.pSum(C.personal(s), "2026-01-01", "2026-12-31");
  assert.equal(p.exp, 200); assert.equal(p.by["餐飲"], 200); assert.equal(-C.bal(C.lines(s), "股東往來"), 1000);
});
test("營業稅：留抵跨年結轉、期限正確", () => {
  const s = mk([B("buy", 20000, { tax: 1000, voucher: "inv", ded: true, date: "2025-11-20" }), B("sale", 10000, { tax: 500 }), B("sale", 20000, { tax: 1000, date: "2026-03-01" }), B("sale", 300, { tax: 0, date: "2026-03-01" })], { openVat: 100 });
  const v = C.vat(s, 2026);
  assert.deepEqual([v[0].cin, v[0].pay, v[0].carry, v[1].pay, v[1].free], [1100, 0, 600, 400, 300]);
  assert.equal(v[0].due, "2026-03-15"); assert.equal(v[5].due, "2027-01-15");
});
test("損壞或惡意的備份內容會被擋下", () => {
  const s = C.normState({ tx: [null, 3, { date: "2026-02-30", type: "exp", amt: 1 }, { date: "2026-02-03", type: "exp", amt: -5 }, { book: "b", type: "constructor", date: "2026-02-03", net: 1 }, { id: '"><img>', date: "2026-02-03", type: "exp", amt: 5 }], cats: { pexp: "x" } });
  assert.equal(s.dropped, 5); assert.match(s.tx[0].id, /^[\w-]+$/); assert.ok(s.cats.pexp.length > 3);
  const r = C.normState(JSON.parse(JSON.stringify(s))); assert.deepEqual(r.tx, s.tx);
});
test("沒有編號的帳會各自拿到不同編號", () => {
  const n = () => C.normTx({ book: "p", type: "exp", amt: 1, date: "2026-01-01" }).id;
  assert.notEqual(n(), n()); assert.notEqual(n(), "undefined");
});
test("日期與金額格式", () => {
  const d = v => C.parseDate(v, "2026-01-15");
  for (const v of ["2026/1/5", "115/01/05", "1150105", "20260105", "115年1月5日", "2026-01-05 12:30", "46027", "1/5"]) assert.equal(d(v), "2026-01-05", v);
  assert.equal(d("12/30"), "2025-12-30"); assert.equal(d("合計"), ""); assert.equal(d("115/13/40"), "");
  assert.deepEqual(["1,200", "-1,200", "(1,200)", "NT$1,200.00", "1200-", "--", ""].map(C.money), [1200, -1200, -1200, 1200, -1200, 0, 0]);
});
test("對帳單：找表頭、去重複、卡費不勾、沖應收", () => {
  const rows = C.parseCSV('某某銀行交易明細\n帳號,123\n交易日期,摘要,支出金額,存入金額,餘額,備註\n115/01/10,"全聯, 中山店",120,,900,\n115/01/10,咖啡,50,,850,\n115/01/10,咖啡,50,,800,\n115/01/11,信用卡款,"3,000",,0,\n115/01/12,薪資,,"50,000",0,\n合計,,1,2,,');
  const g = C.guessCols(rows); assert.equal(g.head, 2);
  const s = mk([{ type: "exp", amt: 50, cat: "餐飲" }]);
  const r = C.prepImport(C.toRows(rows, g.head, g.map, false, "2026-02-01"), s, "p");
  assert.deepEqual(r.map(x => x.v), [-120, -50, -50, -3000, 50000]);
  assert.deepEqual(r.map(x => x.on), [true, false, true, false, true]);
  assert.equal(r[0].cat, "日用品"); assert.equal(r[4].cat, "薪資");
  assert.equal(C.applyImport(s, r), 3);
  const again = C.prepImport(C.toRows(rows, g.head, g.map, false, "2026-02-01"), s, "p"); assert.ok(again.every(x => !x.on));
  const b = mk([B("sale", 1000, { tax: 50, settle: "later", party: "甲" })]);
  const q = C.prepImport([{ date: "2026-01-20", v: 1050, desc: "甲" }, { date: "2026-01-20", v: 1050, desc: "乙" }], b, "b");
  assert.equal(q[0].dest, "pay:t0"); assert.equal(q[1].dest, "sale");
  C.applyImport(b, q); assert.equal(b.tx[0].paid, "2026-01-20"); assert.deepEqual([b.tx[1].net, b.tx[1].tax], [1000, 50]); balanced(b);
});
test("Big5 檔案與 CSV 公式防護", () => {
  assert.equal(C.decode(new Uint8Array([0xa4, 0xe9, 0xb4, 0xc1]).buffer), "日期");
  assert.ok(C.csv([["=1+1", -5]]).includes(`"'=1+1",-5`));
});
