#!/bin/bash
# makes artifact/ : the same page with relative paths, so it runs from any folder
set -eo pipefail; cd "$(dirname "$0")/.."; NEXT_PUBLIC_ASSETS=./3d/ npx next build > /tmp/build.log 2>&1 || { tail -20 /tmp/build.log; exit 1; }
rm -rf artifact; cp -r out artifact; mv artifact/_next artifact/next; rm -rf artifact/404* artifact/_not-found* artifact/*.txt artifact/__next* artifact/next/static/*/_*Manifest.js
grep -rlE "/_next/" artifact --include=*.js --include=*.html --include=*.css | xargs sed -i 's#"/_next/#"./next/#g; s#\\"/_next/#\\"./next/#g; s#/_next/#./next/#g'
sed -i 's#<link rel="preconnect" href="/"[^>]*>##; s#</title>#</title><meta name="claude:search" content="Live 3D aircraft for Solenne Airways, a made-up airline. The plane opens closed and whole, the roof lifts off, then you pick a cabin and seat, sit in it, look around and look out of the window. A demo seat viewer like an airline seat map.">#' artifact/index.html; python tools/packbin.py artifact/3d; du -sh artifact; find artifact -type f | wc -l
