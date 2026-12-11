# AI-Video-Editing-Flow

This repo explores making video editing with AI easier: point Claude Code at long-form footage and get transcripts, frame-accurate clips, vertical shorts with burned-in captions, and code-driven motion graphics.

The flow:

```
raw footage ──► WhisperX transcript (word-level timestamps)
            ──► pick moments (you or Claude reads the transcript)
            ──► ffmpeg cut ──► vertical 9:16 + captions ──► clips/
            ──► HyperFrames (HTML → MP4) for titles, overlays, explainers ──► exports/
```

## Technologies

| Tool | Version | Used for |
|---|---|---|
| [Claude Code](https://claude.com/claude-code) | latest | The editor's agent: reads transcripts, picks clips, runs the scripts. Project rules live in [`CLAUDE.md`](CLAUDE.md). |
| [Python](https://www.python.org/) | **3.12** | Runs the WhisperX transcription script, in a local `.venv`. WhisperX needs < 3.14. |
| [WhisperX](https://github.com/m-bain/whisperX) | 3.8.x | Speech-to-text with **word-level alignment** (wav2vec2) and optional speaker diarization. Word timings are what make precise cuts and captions possible. Built on faster-whisper. |
| [Node.js](https://nodejs.org/) | **24+** | Runtime for HyperFrames and Playwright. [`.nvmrc`](.nvmrc) pins 24 (LTS); newer versions work too. |
| [HyperFrames](https://github.com/heygen-com/hyperframes) | 0.10.x | Make videos with HTML/CSS/JS and render them to MP4: titles, captions, overlays, explainers. |
| HyperFrames skills | 0.10.x | Claude Code skills (`hyperframes`, `hyperframes-cli`, `hyperframes-registry`, `media-use`, `reverse-any-video`, `style-sampling`) that teach Claude how to use HyperFrames. Bundled in [`.claude/skills/`](.claude/skills). |
| [Playwright](https://playwright.dev/) | 1.66 | Headless Chromium for rendering and screenshotting HTML. |
| [FFmpeg](https://ffmpeg.org/) | 9.x | Cutting, cropping, encoding, loudness. Install **`ffmpeg-full`** too: the standard Homebrew build has no `subtitles`/`drawtext` filters, so it can't burn captions. |
| [git](https://git-scm.com/) | any | Version control. Media files are git-ignored. |

Tested on macOS (Apple Silicon, M2 Pro, 16 GB).

## Setup

### 1. System tools (Homebrew)

```bash
brew install python@3.12 ffmpeg ffmpeg-full git nvm
```

`ffmpeg-full` is keg-only: it doesn't replace `ffmpeg` on your PATH. `scripts/clip.py` finds it at `/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg` without any setup. If you installed nvm another way, skip it here and follow the [nvm instructions](https://github.com/nvm-sh/nvm#installing-and-updating).

### 2. Node 24+ and JS dependencies

```bash
nvm install 24
nvm use              # reads .nvmrc
npm install          # installs hyperframes + playwright locally
npx playwright install chromium
```

### 3. Python 3.12 venv + WhisperX

```bash
/opt/homebrew/bin/python3.12 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt
```

This pulls PyTorch (~1 GB). The first transcription also downloads the Whisper model (`large-v3-turbo`, ~1.6 GB) and the alignment model (~360 MB).

### 4. HyperFrames skills for Claude Code

The skills come with the repo in [`.claude/skills/`](.claude/skills), so Claude Code picks them up as soon as you open this folder. Nothing to install.

To update them to the latest HyperFrames release:

```bash
npx hyperframes skills update     # refreshes ~/.claude/skills
bash scripts/sync-skills.sh       # copies them into .claude/skills
```

Add on-demand skills by name (for example `npx hyperframes skills update figma slideshow`), then add their names to `scripts/sync-skills.sh` if you want them in the repo too.

### 5. Verify

```bash
bash scripts/check-setup.sh     # each tool must actually run, not just exist
npx hyperframes doctor          # HyperFrames' own environment check
```

Expected: `10 ok, 0 failed`.

## Usage

Put source footage in `raw/`, then:

```bash
# 1. Transcribe → work/transcripts/<name>.{txt,words.json,srt,json}
.venv/bin/python scripts/transcribe.py raw/interview.mp4 --language en

# 2. Read work/transcripts/interview.txt and pick a moment, then cut it
.venv/bin/python scripts/clip.py raw/interview.mp4 01:23.4 02:10 -o clips/hook.mp4

# Vertical 9:16 short with burned-in, word-timed captions
.venv/bin/python scripts/clip.py raw/interview.mp4 83.4 130 --vertical --captions

# Shift the vertical crop off-centre (0 = left edge, 1 = right edge)
.venv/bin/python scripts/clip.py raw/interview.mp4 83.4 130 --vertical --crop-x 0.35
```

Or just ask Claude Code from this folder: *"transcribe raw/interview.mp4 and cut the three best 30–60 s moments as vertical shorts with captions"*. [`CLAUDE.md`](CLAUDE.md) gives it the workflow and conventions.

**`transcribe.py` options:** `--model` (`tiny.en` … `large-v3`, default `large-v3-turbo`), `--language`, `--diarize` (speaker labels), `--min-speakers/--max-speakers`, `--device`, `--batch-size`.

**HyperFrames compositions:**

```bash
npx hyperframes init compositions/my-intro --skip-skills
cd compositions/my-intro
npx hyperframes preview
npx hyperframes render -o ../../exports/my-intro.mp4
```

## Folder layout

```
raw/                 source footage (never modified)
work/transcripts/    WhisperX output
work/proxies/        scratch renders, frame grabs (disposable)
clips/               cut clips
compositions/        HyperFrames projects
assets/              music/ sfx/ fonts/ logos/ broll/
exports/             final deliverables
scripts/             transcribe.py, clip.py, check-setup.sh, sync-skills.sh
.claude/skills/      HyperFrames skills for Claude Code
```

## Optional extras

- **Speaker diarization (`--diarize`)**: create a Hugging Face token, accept the terms for `pyannote/speaker-diarization-community-1`, then `export HF_TOKEN=...`.
- **HyperFrames local voice/music fallbacks**: `pip install kokoro-onnx soundfile` (TTS) and `pip install transformers torch soundfile numpy` (MusicGen). `npx hyperframes doctor` lists these.
- **Docker**: optional for HyperFrames; only needed for containerised renders.

## Troubleshooting

- **`torchcodec is not installed correctly…` during transcription**: harmless. pyannote probes for FFmpeg 4–7 libraries; WhisperX hands it audio already in memory, so results aren't affected.
- **`--captions needs ffmpeg-full`**: run `brew install ffmpeg-full`.
- **Wrong Node version / `hyperframes` errors about engines**: you need Node 24 or newer. Run `nvm use` in this folder (or `nvm install 24` first).
- **Slow transcription**: try `--model small` or `--model tiny.en` for drafts. Everything runs on CPU by default.
