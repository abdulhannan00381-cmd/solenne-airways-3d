#!/bin/bash
# full rebuild: short locked runs (about 2 min each), resumes from tiles on disk.  usage, from the project folder: bash tools/sky/build.sh [kinds...]
for k in ${@:-top band dome wisp}; do
  for i in $(seq 60); do
    o=$(bash tools/heavy.sh python tools/sky/render.py $k --spp 4 --budget 130 2>&1 | tail -3); echo "$k: $o"
    case "$o" in *DONE*) break;; esac; sleep 3
  done
done
