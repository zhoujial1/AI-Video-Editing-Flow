#!/usr/bin/env bash
# Refresh the repo's copy of the HyperFrames skills (.claude/skills) from the
# user-level install. Run `npx hyperframes skills update` first to pull the latest.
set -euo pipefail
cd "$(dirname "$0")/.."
src="${1:-$HOME/.claude/skills}"
skills=(hyperframes hyperframes-cli hyperframes-registry media-use reverse-any-video style-sampling)
mkdir -p .claude/skills
for s in "${skills[@]}"; do
  [ -d "$src/$s" ] || { echo "missing: $src/$s (run: npx hyperframes skills update)" >&2; exit 1; }
  rsync -a --delete --exclude eval-report.html --exclude .DS_Store "$src/$s" .claude/skills/
  echo "synced $s"
done
