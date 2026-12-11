#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SKILLS=("koubo-cut" "koubo-broll-edit" "live-vlog-cut")
TARGETS=(
  "$HOME/.agents/skills"
  "$HOME/.claude/skills"
  "$HOME/.codex/skills"
  "$HOME/.gemini/config/skills"
)

for dir in "${TARGETS[@]}"; do
  if [ -d "$dir" ]; then
    for skill in "${SKILLS[@]}"; do
      src="$REPO_ROOT/skills/$skill"
      dst="$dir/$skill"
      if [ -L "$dst" ] || [ -e "$dst" ]; then
        rm -rf "$dst"
      fi
      ln -s "$src" "$dst"
      echo "[LINKED] $dst -> $src"
    done
  fi
done
