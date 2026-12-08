"""1文ずつ撮り直したトーク動画から、選んだテイクだけをつないで1本にする。

takes.json の例:
  { "input": "../video/inbox/IMG_3032.MOV",
    "output": "../video/work/talk_edit.mp4",
    "takes": [ { "text": "…", "start": 11.95, "end": 14.7 }, ... ] }

使い方（motion フォルダで）:
  py scripts/cut-takes.py scripts/takes.json
つないだ動画を出力し、各テイクの長さを ideal-life.config.json の durationSec と text に入れる。
（テイクの長さ＝シーンの長さなので、measure-timing.py は不要になる）
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from importlib import import_module

cut = import_module("make-cutout")  # ffmpeg_bin と CONFIG を共有

MOTION = Path(__file__).resolve().parent.parent


def main() -> None:
    plan_path = Path(sys.argv[1]).resolve()
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    base = plan_path.parent.parent  # motion
    src = (base / plan["input"]).resolve()
    out = (base / plan["output"]).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    takes = plan["takes"]

    parts, labels = [], []
    for i, t in enumerate(takes):
        d = t["end"] - t["start"]
        parts.append(
            f"[0:v]trim=start={t['start']}:end={t['end']},setpts=PTS-STARTPTS,"
            f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30[v{i}];"
            f"[0:a:0]atrim=start={t['start']}:end={t['end']},asetpts=PTS-STARTPTS,"
            f"afade=t=in:d=0.02,afade=t=out:st={max(0, d - 0.03):.3f}:d=0.03[a{i}];"
        )
        labels.append(f"[v{i}][a{i}]")
    fc = "".join(parts) + "".join(labels) + f"concat=n={len(takes)}:v=1:a=1[v][a]"
    subprocess.run([cut.ffmpeg_bin("ffmpeg"), "-y", "-loglevel", "error", "-i", str(src),
                    "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
                    "-c:v", "libx264", "-crf", "18", "-preset", "fast", "-c:a", "aac", "-b:a", "192k",
                    str(out)], check=True)

    cfg = json.loads(cut.CONFIG.read_text(encoding="utf-8"))
    if len(cfg["scenes"]) != len(takes):
        sys.exit(f"シーン数({len(cfg['scenes'])})とテイク数({len(takes)})が合いません")
    for s, t in zip(cfg["scenes"], takes):
        s["durationSec"] = round(t["end"] - t["start"], 2)
        s["text"] = t["text"]
    for key in ("audio", "cutout"):
        if cfg.get(key):
            cfg[key]["startSec"] = 0
    cut.CONFIG.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    total = sum(t["end"] - t["start"] for t in takes)
    print(f"完了: {out}（{total:.2f}秒）。設定ファイルの durationSec と text を更新しました")


if __name__ == "__main__":
    main()
