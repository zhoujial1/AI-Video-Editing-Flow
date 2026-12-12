#!/usr/bin/env python3
"""Cut a clip with frame-accurate ffmpeg re-encode, optionally vertical + burned captions.

Usage:
  .venv/bin/python scripts/clip.py projects/acme/raw/talk.mp4 01:23.4 02:10 -o projects/acme/clips/hook.mp4
  .venv/bin/python scripts/clip.py projects/acme/raw/talk.mp4 83.4 130 --vertical --captions
  .venv/bin/python scripts/clip.py projects/acme/raw/talk.mp4 83.4 130 --vertical --crop-x 0.35

Times accept seconds (83.4), mm:ss(.s) or hh:mm:ss(.s).
Without -o the clip goes to <project>/clips/.
--captions uses <project>/work/transcripts/<name>.words.json (run transcribe.py first)
and burns short word-grouped captions timed to the clip.
"""
import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from project_paths import require_project

# ffmpeg-full (keg-only) has libass/drawtext for burned captions; plain ffmpeg does not.
_FULL = Path("/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg")
FFMPEG = str(_FULL) if _FULL.exists() else "ffmpeg"


def secs(t: str) -> float:
    parts = [float(x) for x in t.split(":")]
    v = 0.0
    for x in parts:
        v = v * 60 + x
    return v


def srt_ts(t: float) -> str:
    t = max(t, 0)
    h, rem = divmod(t, 3600)
    m, s = divmod(rem, 60)
    return f"{int(h):02}:{int(m):02}:{int(s):02},{int(round((s % 1) * 1000)) % 1000:03}"


def build_srt(words_path: Path, start: float, end: float, max_words: int) -> str:
    words = [w for w in json.loads(words_path.read_text()) if "start" in w and start <= w["start"] < end]
    cues, group = [], []
    for w in words:
        group.append(w)
        if len(group) >= max_words or w["word"].rstrip().endswith((".", "?", "!", ",")):
            cues.append(group)
            group = []
    if group:
        cues.append(group)
    out = []
    for i, g in enumerate(cues, 1):
        a, b = g[0]["start"] - start, min(g[-1].get("end", g[-1]["start"] + 0.3), end) - start
        out.append(f"{i}\n{srt_ts(a)} --> {srt_ts(b)}\n{' '.join(x['word'].strip() for x in g)}\n")
    return "\n".join(out)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("input")
    p.add_argument("start")
    p.add_argument("end")
    p.add_argument("-o", "--output")
    p.add_argument("--vertical", action="store_true", help="crop to 9:16 (1080x1920)")
    p.add_argument("--crop-x", type=float, default=0.5, help="horizontal crop centre 0..1 for --vertical (default 0.5)")
    p.add_argument("--captions", action="store_true", help="burn captions from the WhisperX words file")
    p.add_argument("--words", help="words.json for --captions (default: <project>/work/transcripts/<name>.words.json)")
    p.add_argument("--words-per-caption", type=int, default=4)
    p.add_argument("--crf", type=int, default=18)
    a = p.parse_args()

    src = Path(a.input)
    start, end = secs(a.start), secs(a.end)
    if end <= start:
        sys.exit("end must be after start")
    out = Path(a.output) if a.output else require_project(src, "-o") / "clips" / f"{src.stem}_{start:.1f}-{end:.1f}{'_v' if a.vertical else ''}.mp4"
    out.parent.mkdir(parents=True, exist_ok=True)

    filters = []
    if a.vertical:
        filters.append(f"crop=ih*9/16:ih:(iw-ih*9/16)*{a.crop_x}:0,scale=1080:1920:flags=lanczos,setsar=1")

    tmp = None
    if a.captions:
        wp = Path(a.words) if a.words else require_project(src, "--words") / "work" / "transcripts" / f"{src.stem}.words.json"
        if not wp.exists():
            sys.exit(f"no transcript at {wp} — run scripts/transcribe.py {src} first")
        tmp = tempfile.NamedTemporaryFile("w", suffix=".srt", delete=False)
        tmp.write(build_srt(wp, start, end, a.words_per_caption))
        tmp.close()
        size = 14 if a.vertical else 20
        style = f"FontName=Helvetica Neue,Bold=1,FontSize={size},PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=2,Shadow=0,Alignment=2,MarginV={90 if a.vertical else 40}"
        filters.append(f"subtitles='{tmp.name}':force_style='{style}'")

    if a.captions and FFMPEG == "ffmpeg":
        sys.exit("--captions needs ffmpeg-full (brew install ffmpeg-full)")
    cmd = [FFMPEG, "-hide_banner", "-loglevel", "warning", "-y", "-ss", f"{start:.3f}", "-i", str(src), "-t", f"{end - start:.3f}"]
    if filters:
        cmd += ["-vf", ",".join(filters)]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", str(a.crf), "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)]
    subprocess.run(cmd, check=True)
    if tmp:
        Path(tmp.name).unlink(missing_ok=True)
    print(f"done → {out}")


if __name__ == "__main__":
    main()
