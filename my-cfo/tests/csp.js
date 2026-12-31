// 依 index.html 內的程式重新產生 netlify.toml：只允許這幾段程式執行，擋掉主機商自動插入的程式。
// 改過 index.html 之後、部署之前執行：node my-cfo/tests/csp.js
const fs = require("fs"), path = require("path"), crypto = require("crypto"), dir = path.join(__dirname, "..");
const html = fs.readFileSync(path.join(dir, "index.html"), "utf8");
const hashes = [...html.matchAll(/<script(?: id="core")?>([\s\S]*?)<\/script>/g)].map(m => `'sha256-${crypto.createHash("sha256").update(m[1]).digest("base64")}'`);
if (hashes.length !== 2) throw new Error("預期有 2 段程式，找到 " + hashes.length);
const toml = `# 由 tests/csp.js 產生，請不要手動修改
[build]
  publish = "."
  command = ""
[[headers]]
  for = "/*"
  [headers.values]
    Content-Security-Policy = "default-src 'none'; script-src ${hashes.join(" ")}; style-src 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; manifest-src 'self'; worker-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
    X-Robots-Tag = "noindex, nofollow"
    X-Content-Type-Options = "nosniff"
    Referrer-Policy = "no-referrer"
`;
const f = path.join(dir, "netlify.toml");
if (process.argv[2] === "--check") { if (fs.readFileSync(f, "utf8") !== toml) { console.error("netlify.toml 過期，請執行 node my-cfo/tests/csp.js"); process.exit(1); } console.log("ok"); }
else fs.writeFileSync(f, toml);
