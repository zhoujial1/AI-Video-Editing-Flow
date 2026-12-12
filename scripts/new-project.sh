#!/usr/bin/env bash
# Create a new editing project from projects/_template.
#   bash scripts/new-project.sh my-client-podcast
set -euo pipefail
cd "$(dirname "$0")/.."
name="${1:-}"
if [[ ! "$name" =~ ^[a-z0-9][a-z0-9-]*$ ]]; then
  echo "usage: bash scripts/new-project.sh <name>   (lowercase letters, digits and dashes)" >&2
  exit 1
fi
dest="projects/$name"
[ -e "$dest" ] && { echo "already exists: $dest" >&2; exit 1; }
cp -R projects/_template "$dest"
sed -i '' "s/{{name}}/$name/" "$dest/CLAUDE.md"
echo "created $dest"
echo "  put source footage in   $dest/raw/"
echo "  put reference videos in $dest/reference/"
echo "  fill in the brief in    $dest/CLAUDE.md"
