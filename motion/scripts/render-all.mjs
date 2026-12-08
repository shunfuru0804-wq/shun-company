// 完成版と、CapCutで別々に編集するための3つの層をまとめて書き出す。
//   node scripts/render-all.mjs 2026-12-07_理想の生き方_v3
// 出力（video/output/）:
//   <名前>.mp4            … 完成版（音声あり）
//   <名前>_1背景.mp4       … 背景だけ（音声なし）
//   <名前>_2本人_GB.mp4    … 本人の切り抜きだけ、グリーンバック（音声あり）。CapCutの「クロマキー」で緑を抜く
//   <名前>_3文字_GB.mp4    … タイトル帯と字幕だけ、グリーンバック（音声なし）
// OneDriveのフォルダに直接書き出すと同期に邪魔されて失敗するため、一時フォルダに書き出してからコピーする。

import { execFileSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const MOTION = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const OUTPUT = path.join(MOTION, "..", "video", "output");
const TMP = fs.mkdtempSync(path.join(os.tmpdir(), "ideal-life-"));
const name = process.argv[2] ?? `ideal-life_${new Date().toISOString().slice(0, 10)}`;
const only = process.argv.slice(3); // 例：full bg cutout text のどれかだけ書き出す

const GREEN = "#00ff00";
const jobs = [
  { id: "full", suffix: "", props: {} },
  { id: "bg", suffix: "_1背景", props: { layers: { cutout: false, text: false, audio: false } }, muted: true },
  { id: "cutout", suffix: "_2本人_GB", props: { layers: { background: false, text: false }, matte: GREEN } },
  { id: "text", suffix: "_3文字_GB", props: { layers: { background: false, cutout: false, audio: false }, matte: GREEN }, muted: true },
];

for (const j of jobs) {
  if (only.length && !only.includes(j.id)) continue;
  const tmpOut = path.join(TMP, `${j.id}.mp4`);
  const propsFile = path.join(TMP, `${j.id}.json`);
  fs.writeFileSync(propsFile, JSON.stringify(j.props));
  console.log(`書き出し中: ${name}${j.suffix}.mp4`);
  const args = ["remotion", "render", "IdealLifeReel", tmpOut, `--props=${propsFile}`];
  if (j.muted) args.push("--muted");
  execFileSync("npx", args, { cwd: MOTION, stdio: ["ignore", "ignore", "inherit"], shell: true });
  fs.copyFileSync(tmpOut, path.join(OUTPUT, `${name}${j.suffix}.mp4`));
}
fs.rmSync(TMP, { recursive: true, force: true });
console.log(`完了: ${OUTPUT}`);
