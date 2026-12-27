#!/bin/bash
# 8 GB laptop: at most one Blender job and one GPU/python job at a time.  usage: bash tools/heavy.sh command args...
D="$(cd "$(dirname "$0")" && pwd)"; L="$D/.heavy.lock"; case "$1" in *python*) L="$D/.gpu.lock";; esac
until mkdir "$L" 2>/dev/null; do sleep 1; done
trap 'rmdir "$L"' EXIT
"$@"
