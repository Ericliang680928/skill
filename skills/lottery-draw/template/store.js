/* 抽獎清單儲存層（index.html 與 admin.html 共用）。
   目前存在這個瀏覽器的 localStorage；之後要改接 Supabase，只需要換掉這個檔案裡的函式。 */
var LotteryStore = (function () {
  var KEY = 'imc15.lotteries.v1';
  function readAll() {
    try { var a = JSON.parse(localStorage.getItem(KEY) || '[]'); return Array.isArray(a) ? a : []; } catch (e) { return []; }
  }
  function writeAll(a) { try { localStorage.setItem(KEY, JSON.stringify(a)); return true; } catch (e) { return false; } }
  function newId() {
    var b = new Uint8Array(5); crypto.getRandomValues(b);
    return Array.prototype.map.call(b, function (x) { return ('0' + x.toString(16)).slice(-2); }).join('');
  }
  function clean(o) {
    var names = (o.names || []).map(function (s) { return String(s).trim(); }).filter(Boolean);
    return {
      id: o.id || newId(),
      name: String(o.name || '').trim() || '未命名抽獎',
      prizeName: String(o.prizeName || '').trim() || '好禮',
      count: Math.max(1, parseInt(o.count, 10) || 1),
      note: String(o.note || '').trim(),
      names: names,
      updated: Date.now()
    };
  }
  // 完整網址：把設定放在 # 後面（不會送到任何伺服器），在別台電腦也能開
  function encode(o) {
    var json = JSON.stringify({ n: o.name, p: o.prizeName, c: o.count, t: o.note, l: o.names });
    var bytes = new TextEncoder().encode(json), s = '';
    for (var i = 0; i < bytes.length; i++) s += String.fromCharCode(bytes[i]);
    return btoa(s).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
  }
  function decode(str) {
    try {
      var b = str.replace(/-/g, '+').replace(/_/g, '/'); while (b.length % 4) b += '=';
      var bin = atob(b), bytes = new Uint8Array(bin.length);
      for (var i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
      var d = JSON.parse(new TextDecoder().decode(bytes));
      return clean({ id: 'hash', name: d.n, prizeName: d.p, count: d.c, note: d.t, names: d.l });
    } catch (e) { return null; }
  }
  return {
    list: function () { return readAll().sort(function (a, b) { return b.updated - a.updated; }); },
    get: function (id) { return readAll().filter(function (x) { return x.id === id; })[0] || null; },
    save: function (o) {
      var item = clean(o), all = readAll().filter(function (x) { return x.id !== item.id; });
      all.push(item); return writeAll(all) ? item : null;
    },
    remove: function (id) { writeAll(readAll().filter(function (x) { return x.id !== id; })); },
    replaceAll: function (arr) { return writeAll(arr.map(clean)); },
    encode: encode, decode: decode, newId: newId
  };
})();
