#!/usr/bin/env bash
# Re-check that every tool in this editing setup is installed and runs.
cd "$(dirname "$0")/.." || exit 1
export NVM_DIR="$HOME/.nvm"; [ -s "$NVM_DIR/nvm.sh" ] && . "$NVM_DIR/nvm.sh" && nvm use >/dev/null 2>&1
ok=0; bad=0
check() { local name="$1"; shift; local out; if out=$("$@" 2>/dev/null | head -1) && [ -n "$out" ]; then printf "  ✓ %-14s %s\n" "$name" "$out"; ok=$((ok+1)); else printf "  ✗ %-14s FAILED\n" "$name"; bad=$((bad+1)); fi; }
check "Python 3.12"  .venv/bin/python -c "import sys; assert sys.version_info[:2]==(3,12); print(sys.version.split()[0])"
check "Node.js 22"   bash -c 'node -v | grep -E "^v22\."'
check "ffmpeg"       bash -c 'ffmpeg -version | head -1 | cut -d" " -f1-3'
check "ffprobe"      bash -c 'ffprobe -version | head -1 | cut -d" " -f1-3'
check "git"          git --version
check "HyperFrames"  bash -c 'echo "hyperframes $(node_modules/.bin/hyperframes --version | tail -1)"'
check "Playwright"   node_modules/.bin/playwright --version
check "Chromium"     node -e "import('playwright').then(async({chromium})=>{const b=await chromium.launch();console.log('headless chromium '+b.version());await b.close()})"
check "WhisperX"     .venv/bin/python -W ignore -c "import importlib.metadata as m, whisperx; print('whisperx', m.version('whisperx'))"
check "HF skills"    bash -c 'ls -d ~/.claude/skills/hyperframes ~/.claude/skills/hyperframes-cli >/dev/null && echo "$(ls -d ~/.claude/skills/{hyperframes*,media-use,reverse-any-video,style-sampling} 2>/dev/null | wc -l | tr -d " ") HyperFrames skills in ~/.claude/skills"'
echo; echo "$ok ok, $bad failed"; [ "$bad" -eq 0 ]
