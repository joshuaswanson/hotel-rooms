#!/bin/bash
# Compress build/*.glb into public/world. Usage: pack.sh corridor space ...
cd "$(dirname "$0")/.."
G=node_modules/.bin/gltf-transform
FRESH=build/fresh
mkdir -p "$FRESH"
set -o pipefail
pack() {
  local t; t=$(mktemp -d)
  local size=2048
  case "$1" in reef|street|filling|rue) size=1024 ;; escher) size=4096 ;; dead_*) size=512 ;; esac
  local from="build/$1.glb"
  [ "$1" = heaven ] && { node pipeline/part_far.mjs "$from" "$t/parted.glb" 60 >/dev/null || return 1; from="$t/parted.glb"; }
  $G resize "$from" "$t/a.glb" --width $size --height $size >/dev/null &&
  $G webp "$t/a.glb" "$t/b.glb" --quality 86 >/dev/null &&
  $G meshopt "$t/b.glb" "$FRESH/$1.glb" --level medium --quantize-position 16 --quantize-texcoord 16 --quantize-normal 12 >/dev/null &&
  ls -la "$FRESH/$1.glb" | awk '{print $5, $9}'
}
jobs=()
for n in "$@"; do pack "$n" & jobs+=($!); done
for job in "${jobs[@]}"; do wait "$job" || exit 1; done
# A model and its light maps only fit each other, so they go live together.
mv "$FRESH"/* public/world/
node pipeline/phone.mjs "$@"
