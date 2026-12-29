#!/usr/bin/env bash
# Fetch only data/ from the repository with a sparse, blob-filtered clone.
# Usage: scripts/pull_data.sh [target-dir] [git-url]
set -euo pipefail

TARGET="${1:-ytc-data}"
REPO_URL="${2:-https://github.com/halloall/youtube-trading-credibility.git}"

if [ -e "$TARGET" ] && [ -n "$(ls -A "$TARGET" 2>/dev/null)" ]; then
  echo "error: target '$TARGET' exists and is not empty" >&2
  exit 1
fi

git clone --filter=blob:none --sparse "$REPO_URL" "$TARGET"
cd "$TARGET"
git sparse-checkout set data

echo "data ready in $TARGET/data"
du -sh data
