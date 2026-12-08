#!/usr/bin/env python3
"""SHUNの会社：無料ツールだけで動画の下編集をするスクリプト。

必要なもの（すべて無料）
  - FFmpeg（ffmpeg / ffprobe コマンド）
  - Python 3.10 以上
  - 文字起こしをするときだけ：pip install faster-whisper

使い方（例。Windows の PowerShell でも同じ）
  python tools/video/video_tools.py prep      video/inbox/talk.mov  video/work/talk_prep.mp4
  python tools/video/video_tools.py cut       video/work/talk_prep.mp4 video/work/talk_cut.mp4
  python tools/video/video_tools.py transcribe video/work/talk_cut.mp4 video/work/talk_cut.srt
  python tools/video/video_tools.py subs      video/work/talk_cut.mp4 video/work/talk_cut.srt video/output/talk_final.mp4
  python tools/video/video_tools.py montage   video/output/hyrox.mp4 video/inbox/clip1.mp4 video/inbox/clip2.mp4 --each 2.5
  python tools/video/video_tools.py frames    video/output/talk_final.mp4 video/work/check.jpg

元の動画は上書きしない。出力は必ず別のファイルにする。
"""

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

W, H, FPS = 1080, 1920, 30
DEFAULT_FONT = "Meiryo" if os.name == "nt" else "Noto Sans CJK JP"


def run(cmd, cwd=None, capture=False):
    print("$ " + " ".join(str(c) for c in cmd), flush=True)
    res = subprocess.run([str(c) for c in cmd], cwd=cwd, text=True,
                         capture_output=capture, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        if capture:
            sys.stderr.write(res.stderr[-3000:])
        sys.exit(f"失敗しました（{cmd[0]}、終了コード {res.returncode}）")
    return res


def duration(path):
    out = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
               "-of", "default=nw=1:nk=1", path], capture=True).stdout.strip()
    return float(out)


def has_audio(path):
    out = run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries",
               "stream=index", "-of", "csv=p=0", path], capture=True).stdout.strip()
    return bool(out)


def check_output(inp, out):
    if Path(inp).resolve() == Path(out).resolve():
        sys.exit("入力と出力が同じファイルです。元の動画は上書きしません。")
    Path(out).parent.mkdir(parents=True, exist_ok=True)


VERTICAL = (f"scale={W}:{H}:force_original_aspect_ratio=increase,"
            f"crop={W}:{H},setsar=1,fps={FPS}")
ENCODE = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
          "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
          "-movflags", "+faststart"]


def cmd_prep(a):
    """縦型 1080x1920・30fps にそろえ、音量をSNS向け（-14 LUFS）に整える。"""
    check_output(a.input, a.output)
    cmd = ["ffmpeg", "-y", "-i", a.input, "-vf", VERTICAL]
    if has_audio(a.input):
        cmd += ["-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000"]
    run(cmd + ENCODE + [a.output])


def silences(path, noise_db, min_sil):
    res = run(["ffmpeg", "-hide_banner", "-i", path, "-af",
               f"silencedetect=noise={noise_db}dB:d={min_sil}", "-f", "null", "-"],
              capture=True)
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", res.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", res.stderr)]
    total = duration(path)
    if len(ends) < len(starts):
        ends.append(total)
    return list(zip(starts, ends)), total


def cmd_cut(a):
    """無音（間）を自動でカットする。話し声の前後に margin 秒の余白を残す。"""
    check_output(a.input, a.output)
    sil, total = silences(a.input, a.noise, a.min_silence)
    keep, cur = [], 0.0
    for s, e in sil:
        seg_end = s + a.margin
        if seg_end - cur > 0.05:
            keep.append((max(0.0, cur), min(total, seg_end)))
        cur = max(cur, e - a.margin)
    if total - cur > 0.05:
        keep.append((max(0.0, cur), total))
    if not keep:
        sys.exit("話している部分が見つかりませんでした。--noise を -40 などに下げて試してください。")
    cut_sec = total - sum(e - s for s, e in keep)
    expr = "+".join(f"between(t,{s:.3f},{e:.3f})" for s, e in keep)
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
        f.write(f"[0:v]select='{expr}',setpts=N/FRAME_RATE/TB[v];"
                f"[0:a]aselect='{expr}',asetpts=N/SR/TB[a]")
        script = f.name
    run(["ffmpeg", "-y", "-i", a.input, "-filter_complex_script", script,
         "-map", "[v]", "-map", "[a]"] + ENCODE + [a.output])
    os.unlink(script)
    report = {"元の長さ(秒)": round(total, 1), "カット後(秒)": round(total - cut_sec, 1),
              "カットした間(秒)": round(cut_sec, 1), "残した区間の数": len(keep)}
    print(json.dumps(report, ensure_ascii=False))


def fmt_ts(t):
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def split_line(text, n):
    text = text.strip()
    return [text[i:i + n] for i in range(0, len(text), n)] or [""]


def load_audio_16k(path):
    """ffmpegで16kHzモノラルにして numpy 配列で返す。
    faster-whisper に直接ファイルを渡すと、入っている av のバージョンによって
    open() got an unexpected keyword argument 'metadata_errors' で落ちるため。"""
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "s16le", "-ac", "1",
                          "-ar", "16000", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0


def cmd_transcribe(a):
    """faster-whisper（無料・パソコン内で動く）で文字起こしし、SRT字幕を作る。"""
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        sys.exit("faster-whisper が入っていません。 pip install faster-whisper を実行してください。")
    Path(a.output).parent.mkdir(parents=True, exist_ok=True)
    model = WhisperModel(a.model, device="cpu", compute_type="int8")
    segments, _ = model.transcribe(load_audio_16k(a.input), language="ja", vad_filter=True,
                                   initial_prompt=a.prompt or None)
    lines, words_out, i = [], [], 1
    for seg in segments:
        chunks = split_line(seg.text, a.chars)
        span = (seg.end - seg.start) / len(chunks)
        for k, c in enumerate(chunks):
            s = seg.start + span * k
            lines.append(f"{i}\n{fmt_ts(s)} --> {fmt_ts(s + span)}\n{c}\n")
            i += 1
        words_out.append({"start": round(seg.start, 2), "end": round(seg.end, 2), "text": seg.text})
    Path(a.output).write_text("\n".join(lines), encoding="utf-8")
    Path(a.output).with_suffix(".json").write_text(
        json.dumps(words_out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"字幕 {i - 1} 行を書き出しました：{a.output}")


def srt_to_ass(srt_text, font, size, margin_v):
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{font},{size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,0,0,1,6,0,2,60,60,{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    def conv(ts):
        h, m, rest = ts.split(":")
        s, ms = rest.split(",")
        return f"{int(h)}:{m}:{s}.{ms[:2]}"
    events = []
    for block in re.split(r"\n\s*\n", srt_text.strip()):
        rows = block.strip().splitlines()
        if len(rows) < 3 or "-->" not in rows[1]:
            continue
        s, e = [x.strip() for x in rows[1].split("-->")]
        text = r"\N".join(rows[2:])
        events.append(f"Dialogue: 0,{conv(s)},{conv(e)},Default,,0,0,0,,{text}")
    return head + "\n".join(events) + "\n"


def cmd_subs(a):
    """SRT字幕を、縦型リール向けのスタイル（白文字・黒ふち）で焼き込む。"""
    check_output(a.input, a.output)
    ass = srt_to_ass(Path(a.srt).read_text(encoding="utf-8-sig"), a.font, a.size, a.margin_v)
    workdir = Path(tempfile.mkdtemp())
    (workdir / "subs.ass").write_text(ass, encoding="utf-8")
    run(["ffmpeg", "-y", "-i", Path(a.input).resolve(), "-vf", "ass=subs.ass",
         "-c:a", "copy"] + ENCODE[:8] + ["-movflags", "+faststart", Path(a.output).resolve()],
        cwd=workdir)


def cmd_montage(a):
    """トレーニング素材をつなぐ。各クリップの先頭から --each 秒ずつ使う（--starts で開始位置を指定可）。"""
    Path(a.output).parent.mkdir(parents=True, exist_ok=True)
    starts = [float(x) for x in a.starts.split(",")] if a.starts else [0.0] * len(a.clips)
    if len(starts) != len(a.clips):
        sys.exit("--starts の数とクリップの数が合っていません。")
    cmd = ["ffmpeg", "-y"]
    for c, st in zip(a.clips, starts):
        cmd += ["-ss", f"{st}", "-t", f"{a.each}", "-i", c]
    n = len(a.clips)
    parts = [f"[{i}:v]{VERTICAL},trim=duration={a.each},setpts=PTS-STARTPTS[v{i}]" for i in range(n)]
    parts.append("".join(f"[v{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0[v]")
    total = a.each * n
    maps = ["-map", "[v]"]
    if a.bgm:
        cmd += ["-i", a.bgm]
        fade = max(0.0, total - 1.0)
        parts.append(f"[{n}:a]atrim=duration={total},afade=t=in:d=0.5,"
                     f"afade=t=out:st={fade}:d=1,loudnorm=I=-14:TP=-1.5[a]")
        maps += ["-map", "[a]"]
    run(cmd + ["-filter_complex", ";".join(parts)] + maps + ENCODE + ["-t", f"{total}", a.output])


def cmd_frames(a):
    """確認用：動画から等間隔に12コマを抜き出して1枚の画像にする（Claudeが見た目を確認するため）。"""
    Path(a.output).parent.mkdir(parents=True, exist_ok=True)
    step = max(duration(a.input) / 12, 0.1)
    run(["ffmpeg", "-y", "-i", a.input, "-vf",
         f"fps=1/{step:.3f},scale=270:-1,tile=4x3", "-frames:v", "1", a.output])


def main():
    p = argparse.ArgumentParser(description="無料ツールで動画の下編集")
    sp = p.add_subparsers(dest="cmd", required=True)

    s = sp.add_parser("prep"); s.add_argument("input"); s.add_argument("output")
    s.set_defaults(f=cmd_prep)

    s = sp.add_parser("cut"); s.add_argument("input"); s.add_argument("output")
    s.add_argument("--noise", type=float, default=-35, help="無音とみなす音量(dB)。声が小さい動画は -40")
    s.add_argument("--min-silence", type=float, default=0.5, help="この秒数以上の間をカット")
    s.add_argument("--margin", type=float, default=0.15, help="声の前後に残す余白(秒)")
    s.set_defaults(f=cmd_cut)

    s = sp.add_parser("transcribe"); s.add_argument("input"); s.add_argument("output")
    s.add_argument("--model", default="small", help="tiny/base/small/medium。大きいほど正確で遅い")
    s.add_argument("--chars", type=int, default=14, help="字幕1行の最大文字数")
    s.add_argument("--prompt", default="HYROX、NSCA、身体性認知科学、コーチング",
                   help="固有名詞のヒント")
    s.set_defaults(f=cmd_transcribe)

    s = sp.add_parser("subs"); s.add_argument("input"); s.add_argument("srt"); s.add_argument("output")
    s.add_argument("--font", default=DEFAULT_FONT)
    s.add_argument("--size", type=int, default=72)
    s.add_argument("--margin-v", type=int, default=520, help="下からの位置。リールのUIに隠れないよう高め")
    s.set_defaults(f=cmd_subs)

    s = sp.add_parser("montage"); s.add_argument("output"); s.add_argument("clips", nargs="+")
    s.add_argument("--each", type=float, default=2.0, help="1クリップあたりの秒数")
    s.add_argument("--starts", help="各クリップの開始秒をカンマ区切りで（例 0,3.5,10）")
    s.add_argument("--bgm", help="著作権フリーのBGMファイル（なしでも可）")
    s.set_defaults(f=cmd_montage)

    s = sp.add_parser("frames"); s.add_argument("input"); s.add_argument("output")
    s.set_defaults(f=cmd_frames)

    a = p.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
