#!/bin/bash
# makes release.zip for normal web hosting (site at the root of its own domain)
set -eo pipefail; cd "$(dirname "$0")/.."; export NEXT_PUBLIC_V=$(date +%y%m%d%H%M); npx tsc --noEmit; npx next build > /tmp/build.log 2>&1 || { tail -20 /tmp/build.log; exit 1; }
rm -rf release release.zip; cp -r out release; rm -rf release/3d/cmp release/3d/gfloor_*; python tools/packbin.py release/3d
python -c "
import zipfile,os
z=zipfile.ZipFile('release.zip','w',zipfile.ZIP_DEFLATED)
for d,_,fs in os.walk('release'):
    for f in fs: p=os.path.join(d,f); z.write(p,os.path.relpath(p,'release').replace(os.sep,'/'))
print(len(z.namelist()),'files'); z.close(); print(round(os.path.getsize('release.zip')/1e6,1),'MB')"
ls -a release
