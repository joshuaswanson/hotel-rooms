#!/bin/bash
# Rebuild everything the browser loads. Usage: build.sh [corridor lift stairs first lobby space ocean creatures reef treehouse canopy station plants shelf mouse villa beach palms cabin street dead hideout train wizard dragon ryokan garden lodging saloon town scrub hanok madang lighthouse skerry lattice escher alp chalet herd bunker wasteland cablecar gondola disco heaven lair traffic diner filling castle carpathia gingerbread clearing france rue voiture pigeon]
cd "$(dirname "$0")/.."
set -e
[ $# -gt 0 ] || set -- corridor lift stairs first lobby space ocean creatures reef treehouse canopy station plants shelf mouse villa beach palms cabin street dead hideout train wizard dragon ryokan garden lodging saloon town scrub hanok madang lighthouse skerry lattice escher alp chalet herd bunker wasteland cablecar gondola disco heaven lair traffic diner filling castle carpathia gingerbread clearing france rue voiture pigeon
for n in "$@"; do
  [ "$n" = dragon ] && node_modules/.bin/gltf-transform metalrough assets/dragon/dragon.glb build/dragon.glb >/dev/null && continue
  [ "$n" = voiture ] && cp assets/france/renault.glb build/voiture.glb && continue
  [ "$n" = pigeon ] && cp assets/france/pigeon.glb build/pigeon.glb && continue
  blender -b --python "pipeline/$n.py" 2>&1 | grep --line-buffered -E "@@|Error|line " || true
done
packs=()
for n in "$@"; do
  case "$n" in dead) packs+=(dead_brute dead_woman dead_gaunt dead_stooped) ;; *) packs+=("$n") ;; esac
done
pipeline/pack.sh "${packs[@]}"
