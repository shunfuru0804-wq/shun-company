// 背景（B-roll）のフリー素材を Pixabay Videos（または Pexels Videos）から集める。
// PIXABAY_API_KEY があればPixabay、なければ PEXELS_API_KEY でPexelsを使う。
// （Pexelsは2026-12-07時点で新しいAPIキーの発行を一時停止していた）
//
// 1) 候補を探す（動画はまだ落とさず、サムネイルだけ保存。OneDriveの容量を節約するため）
//      $env:PIXABAY_API_KEY="（SHUNが取得したキー）"; node scripts/fetch-broll.mjs search
//    → public/assets/broll/candidates/<枠>/<番号>.jpg と candidates.md / candidates.json
// 2) 本採用を決めて、その1本だけ動画を落とす（設定ファイルも書き換える）
//      node scripts/fetch-broll.mjs adopt scene2 1
//
// 条件：縦型、幅1080以上、2秒以上
// Pixabay Content License（商用利用可・クレジット不要）https://pixabay.com/service/license-summary/
// Pexels License（商用利用可・クレジット不要）https://www.pexels.com/license/

import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const MOTION = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const BROLL = path.join(MOTION, "public", "assets", "broll");
const CAND = path.join(BROLL, "candidates");
const CAND_JSON = path.join(CAND, "candidates.json");
const CAND_MD = path.join(BROLL, "candidates.md");
const CONFIG = path.join(MOTION, "src", "IdealLifeReel", "ideal-life.config.json");
const PLAN = JSON.parse(fs.readFileSync(path.join(MOTION, "scripts", "broll-plan.json"), "utf8"));
const PER_SLOT = 3;

const bestFile = (v) =>
  v.video_files
    .filter((f) => f.file_type === "video/mp4" && f.height > f.width && f.width >= 1080)
    .sort((a, b) => Math.abs(a.width - 1080) - Math.abs(b.width - 1080))[0];

async function download(url, dest) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`${res.status} ${url}`);
  fs.mkdirSync(path.dirname(dest), { recursive: true });
  fs.writeFileSync(dest, Buffer.from(await res.arrayBuffer()));
}

const PROVIDERS = {
  pixabay: {
    name: "Pixabay Videos（https://pixabay.com/videos/ ）",
    license: "Pixabay Content License。商用利用可、クレジット表記は不要（https://pixabay.com/service/license-summary/ ）",
    async find(key, kw) {
      const u = `https://pixabay.com/api/videos/?key=${encodeURIComponent(key)}&q=${encodeURIComponent(kw)}&per_page=50&safesearch=true`;
      const res = await fetch(u);
      if (!res.ok) throw new Error(`Pixabay API ${res.status}`);
      const data = await res.json();
      return data.hits.map((v) => {
        const f = Object.values(v.videos)
          .filter((x) => x.url && x.height > x.width && x.width >= 1080)
          .sort((a, b) => Math.abs(a.width - 1080) - Math.abs(b.width - 1080))[0];
        const anyThumb = Object.values(v.videos).find((x) => x.thumbnail)?.thumbnail;
        return f && { id: v.id, page: v.pageURL, thumb: f.thumbnail || anyThumb, author: v.user,
          duration: v.duration, width: f.width, height: f.height, file: f.url };
      });
    },
  },
  pexels: {
    name: "Pexels Videos（https://www.pexels.com/videos/ ）",
    license: "Pexels License。商用利用可、クレジット表記は不要（https://www.pexels.com/license/ ）",
    async find(key, kw) {
      const u = `https://api.pexels.com/videos/search?query=${encodeURIComponent(kw)}&orientation=portrait&per_page=10`;
      const res = await fetch(u, { headers: { Authorization: key } });
      if (!res.ok) throw new Error(`Pexels API ${res.status}`);
      const data = await res.json();
      return data.videos.map((v) => {
        const f = bestFile(v);
        return f && { id: v.id, page: v.url, thumb: v.image, author: v.user?.name,
          duration: v.duration, width: f.width, height: f.height, file: f.link };
      });
    },
  },
};

async function search() {
  const pk = process.env.PIXABAY_API_KEY;
  const xk = process.env.PEXELS_API_KEY;
  if (!pk && !xk) {
    console.error("APIキーがありません。https://pixabay.com/api/docs/ で無料のキーを取り、$env:PIXABAY_API_KEY に入れてください");
    process.exit(1);
  }
  const providerId = pk ? "pixabay" : "pexels";
  const provider = PROVIDERS[providerId];
  const key = pk || xk;
  const result = { _provider: providerId };
  for (const slot of PLAN.slots) {
    const picks = [];
    const seen = new Set();
    for (const kw of slot.keywords) {
      const found = (await provider.find(key, kw)).filter(Boolean);
      let n = 0;
      for (const p of found) {
        if (p.duration < 2 || !p.thumb || seen.has(p.id)) continue;
        seen.add(p.id);
        picks.push({ keyword: kw, ...p });
        // キーワードごとに偏らないよう、1語につき最大2本
        if (++n >= 2) break;
      }
    }
    result[slot.id] = picks.slice(0, Math.max(PER_SLOT, slot.keywords.length));
    for (const [i, p] of result[slot.id].entries()) {
      await download(p.thumb, path.join(CAND, slot.id, `${i + 1}.jpg`));
    }
    console.log(`${slot.id}: 候補 ${result[slot.id].length} 本`);
  }
  fs.writeFileSync(CAND_JSON, JSON.stringify(result, null, 2));
  writeMd(result, readAdopted());
}

function readAdopted() {
  const p = path.join(CAND, "adopted.json");
  return fs.existsSync(p) ? JSON.parse(fs.readFileSync(p, "utf8")) : {};
}

function writeMd(result, adopted) {
  const lines = [
    "# 背景（B-roll）の候補と出典",
    "",
    `取得元：${PROVIDERS[result._provider ?? "pexels"].name}`,
    `ライセンス：${PROVIDERS[result._provider ?? "pexels"].license}`,
    "生成AI画像：使っていない（使った場合は、ここに「生成画像」とプロンプトを書く）",
    "サムネイル：candidates/<枠>/<番号>.jpg　本採用：<枠>.mp4",
    "",
  ];
  for (const slot of PLAN.slots) {
    lines.push(`## ${slot.id}（${slot.meaning}）`, "");
    lines.push("| 番号 | 本採用 | キーワード | 取得元URL | 作者 | 解像度 | 尺 |", "|---|---|---|---|---|---|---|");
    for (const [i, p] of (result[slot.id] ?? []).entries()) {
      const mark = adopted[slot.id] === i + 1 ? "◎" : "";
      lines.push(`| ${i + 1} | ${mark} | ${p.keyword} | ${p.page} | ${p.author ?? ""} | ${p.width}×${p.height} | ${p.duration}秒 |`);
    }
    lines.push("");
  }
  fs.writeFileSync(CAND_MD, lines.join("\n"));
}

async function adopt(slotId, nStr) {
  const n = Number(nStr);
  const result = JSON.parse(fs.readFileSync(CAND_JSON, "utf8"));
  const p = result[slotId]?.[n - 1];
  if (!p) throw new Error(`${slotId} の ${n} 番が見つかりません`);
  const rel = `assets/broll/${slotId}.mp4`;
  const dest = path.join(MOTION, "public", rel);
  await download(p.file, dest + ".download.mp4");
  // Remotionで「No frame found」にならないよう、縦型1080x1920・30fps・H.264にそろえる
  execFileSync("ffmpeg", ["-v", "error", "-y", "-i", dest + ".download.mp4", "-an", "-vf",
    "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,format=yuv420p",
    "-c:v", "libx264", "-crf", "20", "-preset", "fast", "-movflags", "+faststart", dest]);
  fs.unlinkSync(dest + ".download.mp4");

  const cfg = JSON.parse(fs.readFileSync(CONFIG, "utf8"));
  const media = { type: "video", src: rel };
  const m = slotId.match(/^(collage|scene)(\d+)$/);
  if (m[1] === "scene") {
    cfg.scenes[Number(m[2]) - 1].background = media;
  } else {
    // 冒頭と締めは同じコラージュ（ループ構造）
    for (const s of [cfg.scenes[0], cfg.scenes[cfg.scenes.length - 1]]) {
      if (s.background.type === "collage") s.background.items[Number(m[2]) - 1] = media;
    }
  }
  fs.writeFileSync(CONFIG, JSON.stringify(cfg, null, 2) + "\n");

  const adopted = readAdopted();
  adopted[slotId] = n;
  fs.writeFileSync(path.join(CAND, "adopted.json"), JSON.stringify(adopted, null, 2));
  writeMd(result, adopted);
  console.log(`${slotId} に ${n} 番を採用しました（${p.page}）`);
}

const [cmd, ...args] = process.argv.slice(2);
if (cmd === "search") await search();
else if (cmd === "adopt") await adopt(...args);
else console.log("使い方: node scripts/fetch-broll.mjs search | adopt <枠> <番号>");
