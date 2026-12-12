# Video editing & clipping workspace

Edit long-form footage into clips and make motion-graphics videos with HyperFrames (HTML → MP4).

The repo root holds what every project shares: these rules, the skills, the scripts and the shared asset library. Footage, references and outputs live per project in `projects/<name>/`.

## Guardrails (apply to every project)

- **`raw/` and `reference/` are read-only.** Never modify, re-encode in place, move, rename or delete anything in a project's `raw/` or `reference/`. Write derived files elsewhere.
- **Reference videos are for style only.** Study them for pacing, captions, look and music; never cut them into a deliverable unless the user says so.
- **Stay inside the project.** Work for project X reads from and writes to `projects/X/` only (plus the shared `assets/`). Don't touch another project's files.
- **Never overwrite in `exports/` without asking.** Pick a new name (`_v2`) or ask.
- **Look before calling it done.** Extract a frame from every clip/render and check it.
- **Read the project's `CLAUDE.md` first** (`projects/<name>/CLAUDE.md`): goal, deliverables, style. If it's empty and the task needs those answers, ask.
- If no project is named and it isn't clear from context, ask which one; don't guess.

## Layout

```
CLAUDE.md                 this file: global rules
.claude/skills/           HyperFrames skills (shared)
scripts/                  transcribe.py, clip.py, new-project.sh, check-setup.sh, sync-skills.sh
assets/                   shared library: music/ sfx/ fonts/ logos/
projects/
  _template/              copied by new-project.sh, don't put work here
  <name>/
    CLAUDE.md             project brief: goal, deliverables, style, notes
    raw/                  source footage (read-only)
    reference/            reference/inspiration videos (read-only)
    work/transcripts/     WhisperX output: .txt (skim), .words.json (cut points), .srt, .json
    work/proxies/         low-res proxies, frame grabs, scratch renders (disposable)
    clips/                cut clips (scripts/clip.py)
    compositions/         HyperFrames projects, one folder each
    assets/               project-only assets (b-roll, images, client logos)
    exports/              final deliverables only
```

New project: `bash scripts/new-project.sh <name>` (lowercase, dashes).

## Toolchain

- Python 3.12 venv in `.venv/`: always run Python as `.venv/bin/python`. Has **WhisperX** (transcription + word-level alignment + optional diarization).
- Node 24 or newer (`.nvmrc` pins 24, `package.json` engines `>=24`). HyperFrames and Playwright are local devDependencies, so run them with `npx hyperframes …` and `npx playwright …`.
- `ffmpeg` / `ffprobe` on PATH (Homebrew core). For burned captions, `drawtext`, `vidstab` and x265, use `/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg` (keg-only; `scripts/clip.py` picks it up on its own).
- HyperFrames skills are checked into `.claude/skills/` (`hyperframes`, `hyperframes-cli`, `hyperframes-registry`, `media-use`, `reverse-any-video`, `style-sampling`). Use them for any HyperFrames work. To update: `npx hyperframes skills update`, then `bash scripts/sync-skills.sh` to copy them into the repo.

## Clipping workflow

`P=projects/<name>` below. The scripts work out the project from the input path, so transcripts and clips land in that project automatically.

1. Probe: `ffprobe -v error -show_entries format=duration:stream=codec_name,width,height,r_frame_rate -of compact $P/raw/<file>`
2. Transcribe: `.venv/bin/python scripts/transcribe.py $P/raw/<file>` → `$P/work/transcripts/` (default model `large-v3-turbo` on CPU; add `--language en` to skip detection, `--diarize` for speakers, which needs `HF_TOKEN`).
3. Read `$P/work/transcripts/<name>.txt` to find moments; use `.words.json` to snap start/end to word boundaries. Pad roughly 0.15 s before the first word and 0.3 s after the last.
4. Cut: `.venv/bin/python scripts/clip.py $P/raw/<file> <start> <end> [--vertical] [--crop-x 0.4] [--captions] -o $P/clips/<name>.mp4`
5. Check the result: `ffmpeg -ss 1 -i $P/clips/x.mp4 -frames:v 1 $P/work/proxies/x.png` and look at it before calling it done.

## Reference videos

To match a reference: probe it, grab frames into `$P/work/proxies/` and transcribe it if the words matter (`transcribe.py $P/reference/<file>`). Note what to take from it in the project `CLAUDE.md` under References. To rebuild one as a HyperFrames project, use the `reverse-any-video` skill with the output under `$P/compositions/`.

## Conventions

- Re-encode for cuts (frame-accurate); use stream copy (`-c copy`) only for rough keyframe trims.
- Delivery defaults: H.264 `yuv420p`, CRF 18, AAC 192k, `-movflags +faststart`. Vertical is 1080×1920 and horizontal 1920×1080.
- Loudness for social: `loudnorm=I=-14:TP=-1:LRA=11`.
- Name outputs `<source>_<topic>_<v|h>.mp4`.
- Media files are git-ignored; scripts, compositions, transcripts and project `CLAUDE.md` briefs are tracked.

## HyperFrames

- New composition: `npx hyperframes init projects/<name>/compositions/<comp> --skip-skills`, then from inside it `npx hyperframes preview` / `npx hyperframes render -o ../../exports/<comp>.mp4` (lands in the project's `exports/`).
- `npx hyperframes doctor` diagnoses the environment.

## Health check

`bash scripts/check-setup.sh` re-verifies every tool.
