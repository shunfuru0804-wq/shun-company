"""話者の切り抜き（背景除去）の前処理。

トーク動画1テイク（縦型・正面・上半身・通し撮り）から、
  - public/assets/cutout/talk.webm … 背景を抜いたアルファ付きWebM（VP9）
  - public/assets/talk/audio.wav   … マスター音声
を作り、ideal-life.config.json の cutout と audio を書き換える。

背景除去は rembg（u2net_human_seg）をフレームごとにかける。
（指示書の推奨はRobust Video Mattingだが、PyTorchとGitHub上のコードの実行が必要になるため、
  PyPIだけで完結する rembg を採用した）

使い方（motion フォルダで）:
  py scripts/make-cutout.py ../video/inbox/talk.mp4
  py scripts/make-cutout.py ../video/inbox/talk.mp4 --scale 0.5   # 試しに速く回す
必要なもの: FFmpeg、py -m pip install "rembg[cpu]"
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

MOTION = Path(__file__).resolve().parent.parent
PUBLIC = MOTION / "public"
CONFIG = MOTION / "src" / "IdealLifeReel" / "ideal-life.config.json"
DEFAULT_WORK = MOTION.parent / "video" / "work" / "cutout"
FPS = 30


def ffmpeg_bin(name: str) -> str:
    found = shutil.which(name)
    if found:
        return found
    # wingetで入れた直後でPATHが反映されていない場合の予備
    pattern = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "WinGet",
                           "Packages", "Gyan.FFmpeg*", "*", "bin", f"{name}.exe")
    hits = glob.glob(pattern)
    if hits:
        return hits[0]
    sys.exit(f"{name} が見つかりません。FFmpegを入れてから、新しいターミナルで実行してください")


def keep_main_body(img):
    """アルファの中で一番大きいかたまり（人物）だけを残し、椅子の端などの小さな欠片を消す。"""
    import cv2
    import numpy as np
    from PIL import Image

    rgba = np.array(img.convert("RGBA"))
    mask = (rgba[:, :, 3] > 16).astype(np.uint8)
    n, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    if n > 2:
        main = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
        rgba[:, :, 3][labels != main] = 0
    return Image.fromarray(rgba)


def bake_outline(img, px: int):
    """白フチを動画に焼き込む（アルファを px だけ膨張させた白いシルエットを本体の背後に置く）。
    Remotion側でSVGフィルターを毎フレーム計算すると書き出しが遅いため、前処理で済ませる。"""
    import cv2
    import numpy as np
    from PIL import Image

    rgba = np.array(img.convert("RGBA"))
    a = rgba[:, :, 3]
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * px + 1, 2 * px + 1))
    grown = cv2.dilate(a, k)
    out = np.zeros_like(rgba)
    out[:, :, :3] = 255
    out[:, :, 3] = grown
    alpha = a.astype(np.float32)[:, :, None] / 255.0
    out[:, :, :3] = (rgba[:, :, :3] * alpha + 255 * (1 - alpha)).astype(np.uint8)
    return Image.fromarray(out)


def run(cmd: list) -> None:
    print("  $", " ".join(str(c) for c in cmd[:6]), "...")
    subprocess.run([str(c) for c in cmd], check=True)


def main() -> None:
    ap = argparse.ArgumentParser(description="話者の切り抜き動画を作る")
    ap.add_argument("input", help="トーク動画のパス")
    ap.add_argument("--work", default=str(DEFAULT_WORK), help="途中のPNGを置く場所")
    ap.add_argument("--scale", type=float, default=1.0, help="処理する解像度の倍率（0.5で約4倍速）")
    ap.add_argument("--model", default="u2net_human_seg", help="rembgのモデル名")
    ap.add_argument("--pad", type=int, default=40, help="切り抜きの周りに残す余白(px)")
    ap.add_argument("--no-config", action="store_true", help="設定ファイルを書き換えない")
    ap.add_argument("--outline", type=int, default=7,
                    help="焼き込む白フチの太さ（1080幅の画面での見た目のpx）。0で焼き込まない")
    ap.add_argument("--reuse", action="store_true",
                    help="背景除去をやり直さず、前回の out フレームに後処理と書き出しだけかける")
    a = ap.parse_args()

    ffmpeg = ffmpeg_bin("ffmpeg")
    src = Path(a.input).resolve()
    work = Path(a.work)
    frames_in, frames_out = work / "in", work / "out"
    if not a.reuse:
        for d in (frames_in, frames_out):
            shutil.rmtree(d, ignore_errors=True)
            d.mkdir(parents=True)

    w, h = int(1080 * a.scale) // 2 * 2, int(1920 * a.scale) // 2 * 2
    if not a.reuse:
        extract(a, ffmpeg, src, w, h, frames_in)
    else:
        print("1/4 と 2/4 は前回の結果を使う")
    audio = PUBLIC / "assets" / "talk" / "audio.wav"

    print("3/4 背景を抜く（rembg）＋ 小さな欠片を消す")
    from PIL import Image

    if not a.reuse:
        from rembg import new_session, remove
        session = new_session(a.model)
    files = sorted((frames_out if a.reuse else frames_in).glob("*.png"))
    if a.reuse:
        w, h = Image.open(files[0]).size
    bbox = None
    for i, f in enumerate(files, 1):
        out = Image.open(f) if a.reuse else remove(Image.open(f), session=session, post_process_mask=True)
        out = keep_main_body(out)
        b = out.getchannel("A").point(lambda v: 255 if v > 16 else 0).getbbox()
        if b:
            bbox = b if bbox is None else (
                min(bbox[0], b[0]), min(bbox[1], b[1]), max(bbox[2], b[2]), max(bbox[3], b[3]))
        out.save(frames_out / f.name)
        if i % 30 == 0 or i == len(files):
            print(f"    {i}/{len(files)} フレーム")
    finish(a, ffmpeg, bbox, w, h, frames_out, audio)


def extract(a, ffmpeg, src, w, h, frames_in) -> None:
    print("1/4 フレームを書き出す（縦型1080x1920にcoverで合わせる、30fps）")
    run([ffmpeg, "-y", "-loglevel", "error", "-i", src, "-vf",
         f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps={FPS}",
         frames_in / "%05d.png"])

    print("2/4 音声を分離する")
    audio = PUBLIC / "assets" / "talk" / "audio.wav"
    audio.parent.mkdir(parents=True, exist_ok=True)
    run([ffmpeg, "-y", "-loglevel", "error", "-i", src, "-vn", "-ac", "2", "-ar", "48000", audio])


def finish(a, ffmpeg, bbox, w, h, frames_out, audio) -> None:
    if bbox is None:
        sys.exit("人物が検出できませんでした。正面・上半身が映った動画か確認してください")

    # 全フレームで人物が入る範囲に切り詰める（Remotion側の大きさ指定が人物の大きさになるように）
    l, t, r, btm = bbox
    l, t = max(0, l - a.pad), max(0, t - a.pad)
    r, btm = min(w, r + a.pad), min(h, btm + a.pad)
    cw, ch = (r - l) // 2 * 2, (btm - t) // 2 * 2

    src_dir = frames_out
    if a.outline > 0:
        # 切り抜きは画面の高さの約3〜4割で表示されるので、表示の大きさに合わせて太さを換算する
        from PIL import Image
        scale_px = max(1, round(a.outline * ch / (1920 * 0.34)))
        baked = frames_out.parent / "baked"
        shutil.rmtree(baked, ignore_errors=True)
        baked.mkdir(parents=True)
        for f in sorted(frames_out.glob("*.png")):
            bake_outline(Image.open(f), scale_px).save(baked / f.name)
        src_dir = baked
        print(f"    白フチ {scale_px}px を焼き込みました")

    print("4/4 アルファ付きWebM（VP9）に書き出す")
    webm = PUBLIC / "assets" / "cutout" / "talk.webm"
    webm.parent.mkdir(parents=True, exist_ok=True)
    run([ffmpeg, "-y", "-loglevel", "error", "-framerate", FPS, "-i", src_dir / "%05d.png",
         "-vf", f"crop={cw}:{ch}:{l}:{t}", "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p",
         "-b:v", "4M", "-auto-alt-ref", "0", webm])

    if not a.no_config:
        cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
        cfg["cutout"] = {"src": "assets/cutout/talk.webm", "startSec": 0,
                         "outlineBaked": a.outline > 0}
        cfg["audio"] = {"src": "assets/talk/audio.wav", "startSec": 0}
        CONFIG.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("設定ファイルの cutout と audio を更新しました")
    print(f"完了: {webm}（{cw}x{ch}） / {audio}")


if __name__ == "__main__":
    main()
