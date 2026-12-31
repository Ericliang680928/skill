#!/usr/bin/env node
// 建立一支短片的專案資料夾：複製範本、下載字型、放入照片與 logo。
// 用法：node new_project.mjs <product|event> <資料夾> [--photo 照片] [--logo 圖檔]
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const HF_VERSION = "0.10.85"; // 實測過的版本
const FONT = "LXGWWenKaiTC-Bold.ttf";
const FONT_BASE = "https://raw.githubusercontent.com/google/fonts/main/ofl/lxgwwenkaitc/";
const IMAGE_TYPES = [".jpg", ".jpeg", ".png", ".webp"];

function fail(message) {
  console.error(`✗ ${message}`);
  process.exit(1);
}

const args = process.argv.slice(2);
const options = {};
const positional = [];
for (let i = 0; i < args.length; i++) {
  if (args[i] === "--photo" || args[i] === "--logo") {
    const value = args[++i];
    if (!value || value.startsWith("--")) fail(`${args[i - 1]} 後面要接檔案路徑`);
    options[args[i - 1].slice(2)] = value;
  } else if (args[i].startsWith("--")) fail(`不認得的選項：${args[i]}`);
  else positional.push(args[i]);
}
const [template, target] = positional;
if (!["product", "event"].includes(template) || !target || positional.length > 2)
  fail("用法：node new_project.mjs <product|event> <資料夾> [--photo 照片] [--logo 圖檔]");
if (template === "event" && options.photo) fail("event 範本沒有照片欄位，請拿掉 --photo");
if (fs.existsSync(target) && fs.readdirSync(target).length) fail(`資料夾不是空的：${target}`);
for (const [name, file] of Object.entries(options)) {
  if (!fs.existsSync(file)) fail(`找不到 --${name} 的檔案：${file}`);
  if (!IMAGE_TYPES.includes(path.extname(file).toLowerCase()))
    fail(`--${name} 只接受 ${IMAGE_TYPES.join("、")}（HEIC 請先轉成 JPG）`);
}

// 字型先放快取，下次不用再下載。先寫暫存檔，避免中斷後留下壞檔。
const cache = path.join(os.homedir(), ".cache", "hyperframes-tw");
fs.mkdirSync(cache, { recursive: true });
for (const [remote, local] of [[FONT, FONT], ["OFL.txt", "OFL-LXGWWenKaiTC.txt"]]) {
  const file = path.join(cache, local);
  if (fs.existsSync(file)) continue;
  console.log(`下載 ${local} …`);
  try {
    execFileSync("curl", ["-fsSL", "--retry", "2", "-o", `${file}.part`, FONT_BASE + remote], { stdio: "inherit" });
  } catch {
    fail(`字型下載失敗。可手動從 ${FONT_BASE}${remote} 下載，存成 ${file} 後重跑。`);
  }
  fs.renameSync(`${file}.part`, file);
}

const here = path.dirname(fileURLToPath(import.meta.url));
const assets = path.join(target, "assets");
fs.cpSync(path.join(here, "..", "templates", template), target, { recursive: true });
fs.mkdirSync(path.join(assets, "fonts"), { recursive: true });
for (const file of [FONT, "OFL-LXGWWenKaiTC.txt"])
  fs.copyFileSync(path.join(cache, file), path.join(assets, "fonts", file));

// 換掉範本裡的示意圖。
const page = path.join(target, "index.html");
let html = fs.readFileSync(page, "utf8");
for (const [name, file] of Object.entries(options)) {
  const local = `assets/${name}${path.extname(file).toLowerCase()}`;
  fs.copyFileSync(file, path.join(target, local));
  html = html.replaceAll(`assets/${name}.svg`, local);
  fs.rmSync(path.join(assets, `${name}.svg`), { force: true });
}
fs.writeFileSync(page, html);

const hf = `npx --yes hyperframes@${HF_VERSION}`;
fs.writeFileSync(
  path.join(target, "package.json"),
  JSON.stringify(
    {
      name: "short-video",
      private: true,
      scripts: { dev: `${hf} preview`, check: `${hf} check`, snapshot: `${hf} snapshot`, render: `${hf} render` },
    },
    null,
    2,
  ) + "\n",
);
console.log(`✓ 已建立 ${target}`);
if (!options.logo) console.log("! 沒有給 --logo，片尾只會出現店名文字");
if (template === "product" && !options.photo) console.log("! 沒有給 --photo，目前是示意圖，不能直接發布");
