#!/usr/bin/env bash
set -euo pipefail
src="$(cd "$(dirname "$0")" && pwd -P)/.agents/skills"
dest="${HOME:?}/.agents/skills"
mkdir -p "$dest"
for d in "$src"/*; do
  target="$dest/${d##*/}"
  [[ -f "$d/SKILL.md" ]] || exit 1
  if [[ -e "$target" || -L "$target" ]]; then
    [[ "$target" -ef "$d" ]] || { echo "Conflict: $target" >&2; exit 1; }
  fi
done
for d in "$src"/*; do
  target="$dest/${d##*/}"
  [[ "$target" -ef "$d" ]] || ln -sT "$d" "$target"
done
