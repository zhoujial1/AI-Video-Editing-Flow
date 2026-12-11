# Video editing & clipping workspace

Edit long-form footage into clips and make motion-graphics videos with HyperFrames (HTML → MP4).

## Folders

| Folder | What goes there |
|---|---|
| `raw/` | Source footage. **Never modify or delete files here.** |
| `work/transcripts/` | WhisperX output per source: `.txt` (skim), `.words.json` (cut points), `.srt`, `.json` |
| `work/proxies/` | Low-res proxies / scratch renders. Safe to delete. |
| `clips/` | Cut clips (output of `scripts/clip.py`) |
| `compositions/` | HyperFrames projects, one folder each |
| `assets/` | `music/`, `sfx/`, `fonts/`, `logos/`, `broll/` |
| `exports/` | Final deliverables only |

## Toolchain

- Python 3.12 venv in `.venv/`: always run Python as `.venv/bin/python`. Has **WhisperX** (transcription + word-level alignment + optional diarization).
- Node 24 or newer (`.nvmrc` pins 24, `package.json` engines `>=24`). HyperFrames and Playwright are local devDependencies, so run them with `npx hyperframes …` and `npx playwright …`.
- `ffmpeg` / `ffprobe` on PATH (Homebrew core). For burned captions, `drawtext`, `vidstab` and x265, use `/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg` (keg-only; `scripts/clip.py` picks it up on its own).
- HyperFrames skills are checked into `.claude/skills/` (`hyperframes`, `hyperframes-cli`, `hyperframes-registry`, `media-use`, `reverse-any-video`, `style-sampling`). Use them for any HyperFrames work. To update: `npx hyperframes skills update`, then `bash scripts/sync-skills.sh` to copy them into the repo.

## Clipping workflow

1. Probe: `ffprobe -v error -show_entries format=duration:stream=codec_name,width,height,r_frame_rate -of compact raw/<file>`
2. Transcribe: `.venv/bin/python scripts/transcribe.py raw/<file>` (default model `large-v3-turbo` on CPU; add `--language en` to skip detection, `--diarize` for speakers, which needs `HF_TOKEN`).
3. Read `work/transcripts/<name>.txt` to find moments; use `.words.json` to snap start/end to word boundaries. Pad roughly 0.15 s before the first word and 0.3 s after the last.
4. Cut: `.venv/bin/python scripts/clip.py raw/<file> <start> <end> [--vertical] [--crop-x 0.4] [--captions] -o clips/<name>.mp4`
5. Check the result: extract a frame (`ffmpeg -ss 1 -i clips/x.mp4 -frames:v 1 work/proxies/x.png`) and look at it before calling it done.

## Conventions

- Re-encode for cuts (frame-accurate); use stream copy (`-c copy`) only for rough keyframe trims.
- Delivery defaults: H.264 `yuv420p`, CRF 18, AAC 192k, `-movflags +faststart`. Vertical is 1080×1920 and horizontal 1920×1080.
- Loudness for social: `loudnorm=I=-14:TP=-1:LRA=11`.
- Name outputs `<source>_<topic>_<v|h>.mp4`; never overwrite something in `exports/` without asking.
- Media files are git-ignored; scripts, compositions and transcripts are tracked.

## HyperFrames

- New project: `npx hyperframes init compositions/<name> --skip-skills`, then `npx hyperframes preview` / `npx hyperframes render -o ../../exports/<name>.mp4` from inside it.
- `npx hyperframes doctor` diagnoses the environment.

## Health check

`bash scripts/check-setup.sh` re-verifies every tool.
