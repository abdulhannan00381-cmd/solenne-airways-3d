#!/bin/bash
# bakes cabin assets, one at a time. usage: [Q=quick] bash tools/bake_all.sh name name ...
B="/c/Program Files/Blender Foundation/Blender 4.5/blender.exe"
for a in "$@"; do bash tools/heavy.sh "$B" -b -t ${T:-6} -P tools/blender/cabin.py -- $a $Q 2>&1 | grep --line-buffered -E "FINISHED|^UV|Error|line [0-9]|EXPORT|BAKED"; done; python tools/pack.py; date +%T
