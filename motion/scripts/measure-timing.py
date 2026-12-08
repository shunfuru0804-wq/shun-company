"""音声から文ごとのタイミングを測り、ideal-life.config.json の durationSec を入れる。

faster-whisper で1文字ずつの時刻を取り、台本の各文の文字数の比率で区切りを決める。
（話し言葉と台本が少しずれても、区切りが大きく外れにくい）
最初の声の0.1秒前を audio.startSec / cutout.startSec に入れて、冒頭の無音を飛ばす。
結果は目安。Remotion Studio（npm run dev）で見て、ずれたシーンの durationSec を手で直す。

使い方（motion フォルダで、make-cutout.py の後に）:
  py scripts/measure-timing.py
  py scripts/measure-timing.py --audio public/assets/talk/audio.wav --model small
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

MOTION = Path(__file__).resolve().parent.parent
CONFIG = MOTION / "src" / "IdealLifeReel" / "ideal-life.config.json"


def norm(s: str) -> str:
    return re.sub(r"[\s、。，．,.！？!?「」『』（）()・…ー〜~]", "", s)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--audio", default=str(MOTION / "public" / "assets" / "talk" / "audio.wav"))
    ap.add_argument("--model", default="small", help="tiny/base/small/medium")
    ap.add_argument("--tail", type=float, default=0.4, help="最後の文のあとに残す秒数")
    a = ap.parse_args()

    import subprocess

    import numpy as np
    from faster_whisper import WhisperModel

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from importlib import import_module

    ffmpeg = import_module("make-cutout").ffmpeg_bin("ffmpeg")
    # faster-whisperにファイルを直接渡すと av のバージョン違いで落ちることがあるため、配列で渡す
    raw = subprocess.run([ffmpeg, "-v", "error", "-i", a.audio, "-f", "s16le", "-ac", "1",
                          "-ar", "16000", "-"], capture_output=True, check=True).stdout
    audio = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0

    model = WhisperModel(a.model, device="cpu", compute_type="int8")
    segments, _ = model.transcribe(audio, language="ja", word_timestamps=True, vad_filter=True)

    # 1文字ごとの (開始, 終了) を並べる
    chars: list[tuple[float, float]] = []
    heard = []
    for seg in segments:
        for w in seg.words or []:
            t = norm(w.word)
            if not t:
                continue
            heard.append(t)
            step = (w.end - w.start) / len(t)
            for k in range(len(t)):
                chars.append((w.start + step * k, w.start + step * (k + 1)))
    if not chars:
        raise SystemExit("声が検出できませんでした")
    print("聞き取った文:", "".join(heard))

    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    scenes = cfg["scenes"]
    lens = [max(1, len(norm(s["text"]))) for s in scenes]
    total = sum(lens)

    start = max(0.0, chars[0][0] - 0.1)
    bounds = [start]
    acc = 0
    for n in lens[:-1]:
        acc += n
        idx = round(acc / total * len(chars))
        idx = min(max(idx, 1), len(chars) - 1)
        # 区切りは、前の文の最後の文字と次の文の最初の文字の間
        bounds.append((chars[idx - 1][1] + chars[idx][0]) / 2)
    bounds.append(chars[-1][1] + a.tail)

    for i, s in enumerate(scenes):
        s["durationSec"] = round(bounds[i + 1] - bounds[i], 2)
        print(f"  {i + 1:2d}. {s['durationSec']:5.2f}秒  {s['text']}")
    for key in ("audio", "cutout"):
        if cfg.get(key):
            cfg[key]["startSec"] = round(start, 2)
    CONFIG.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"合計 {bounds[-1] - start:.2f}秒。開始位置 {start:.2f}秒。設定ファイルを更新しました")


if __name__ == "__main__":
    main()
