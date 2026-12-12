#!/usr/bin/env python3
"""Transcribe a video/audio file with WhisperX (word-level timestamps).

Usage:
  .venv/bin/python scripts/transcribe.py projects/acme/raw/interview.mp4
  .venv/bin/python scripts/transcribe.py projects/acme/raw/podcast.mp4 --model large-v3 --diarize

Writes to projects/<project>/work/transcripts/<name>.{json,words.json,srt,txt}
  - .json        full WhisperX result (segments + words)
  - .words.json  flat list of {word, start, end, speaker?} — use for precise cuts
  - .srt         subtitles
  - .txt         "[mm:ss.s - mm:ss.s] text" lines — easiest for skimming / picking clips
"""
import argparse
import json
import os
import sys
import warnings
from pathlib import Path

from project_paths import require_project

warnings.filterwarnings("ignore")


def ts(t: float, srt: bool = False) -> str:
    h, rem = divmod(t, 3600)
    m, s = divmod(rem, 60)
    if srt:
        return f"{int(h):02}:{int(m):02}:{int(s):02},{int(round((s % 1) * 1000)) % 1000:03}"
    return f"{int(h * 60 + m):02}:{s:04.1f}"


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("input")
    p.add_argument("--model", default="large-v3-turbo", help="tiny.en | small | medium | large-v3 | large-v3-turbo (default)")
    p.add_argument("--language", default=None, help="e.g. en; auto-detect if omitted")
    p.add_argument("--device", default="cpu")
    p.add_argument("--compute-type", default="int8")
    p.add_argument("--batch-size", type=int, default=8)
    p.add_argument("--diarize", action="store_true", help="label speakers (needs HF_TOKEN with pyannote access)")
    p.add_argument("--min-speakers", type=int)
    p.add_argument("--max-speakers", type=int)
    p.add_argument("--out-dir", help="default: <project>/work/transcripts")
    a = p.parse_args()

    import whisperx

    src = Path(a.input)
    if not src.exists():
        sys.exit(f"not found: {src}")
    out = Path(a.out_dir) if a.out_dir else require_project(src, "--out-dir") / "work" / "transcripts"
    out.mkdir(parents=True, exist_ok=True)
    stem = out / src.stem

    print(f"[1/3] transcribing {src.name} with {a.model} …", file=sys.stderr)
    audio = whisperx.load_audio(str(src))
    model = whisperx.load_model(a.model, a.device, compute_type=a.compute_type, language=a.language)
    result = model.transcribe(audio, batch_size=a.batch_size)
    lang = result["language"]

    print(f"[2/3] aligning words ({lang}) …", file=sys.stderr)
    align_model, meta = whisperx.load_align_model(language_code=lang, device=a.device)
    result = whisperx.align(result["segments"], align_model, meta, audio, a.device, return_char_alignments=False)

    if a.diarize:
        token = os.environ.get("HF_TOKEN")
        if not token:
            sys.exit("--diarize needs HF_TOKEN set (accept pyannote/speaker-diarization-community-1 on Hugging Face)")
        print("[2b] diarizing speakers …", file=sys.stderr)
        from whisperx.diarize import DiarizationPipeline

        diar = DiarizationPipeline(token=token, device=a.device)
        segs = diar(audio, min_speakers=a.min_speakers, max_speakers=a.max_speakers)
        result = whisperx.assign_word_speakers(segs, result)

    print("[3/3] writing outputs …", file=sys.stderr)
    result["language"] = lang
    stem.with_suffix(".json").write_text(json.dumps(result, indent=2, default=float))

    words = [
        {k: (round(float(w[k]), 3) if k in ("start", "end") else w[k]) for k in ("word", "start", "end", "speaker") if k in w}
        for w in result.get("word_segments", [])
    ]
    Path(f"{stem}.words.json").write_text(json.dumps(words, indent=1))

    srt, txt = [], []
    for i, s in enumerate(result["segments"], 1):
        spk = f"[{s['speaker']}] " if "speaker" in s else ""
        text = s["text"].strip()
        srt.append(f"{i}\n{ts(s['start'], True)} --> {ts(s['end'], True)}\n{spk}{text}\n")
        txt.append(f"[{ts(s['start'])} - {ts(s['end'])}] {spk}{text}")
    stem.with_suffix(".srt").write_text("\n".join(srt))
    stem.with_suffix(".txt").write_text("\n".join(txt) + "\n")

    print(f"done → {stem}.{{json,words.json,srt,txt}}  ({len(result['segments'])} segments, {len(words)} words)")


if __name__ == "__main__":
    main()
