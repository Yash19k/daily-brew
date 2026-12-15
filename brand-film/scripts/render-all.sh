#!/usr/bin/env bash
# Every picture deliverable. Rendered single-tab: on software WebGL two tabs share
# one GPU process and can tear frames (python3 scripts/qa_frames.py checks for that).
set -euo pipefail
cd "$(dirname "$0")/.."
export CONCURRENCY=${CONCURRENCY:-1}
rm -rf renders/chunks renders/reel && mkdir -p renders/chunks renders/reel public/reel
node scripts/render.mjs                                                   # the film, 10 chunks
COMP=HeroLoop RANGES='[[0,239]]' node scripts/render.mjs                   # 8 s loop
# reel footage at 3840 x 2160, one segment per fresh page (keeps memory low)
i=0
for r in "[0,74]" "[75,164]" "[165,209]" "[210,284]" "[285,326]" "[327,449]"; do
  COMP=ReelSource RANGES="[$r]" SCALE=2 OUT=renders/reel/s$i node scripts/render.mjs
  echo "file '$PWD/renders/reel/s$i/ReelSource-00.mp4'" >> renders/reel/list.txt
  i=$((i+1))
done
ffmpeg -v error -y -f concat -safe 0 -i renders/reel/list.txt -c copy public/reel/reel-src.mp4
COMP=Reel RANGES='[[0,449]]' CONCURRENCY=2 node scripts/render.mjs         # DOM only: two tabs are safe
mv renders/chunks/Reel-00.mp4 renders/chunks/reel-video.mp4
COMP=Poster SCALE=2 FORMAT=png node scripts/stills.mjs renders/poster 0
python3 scripts/qa_frames.py renders/chunks/Film-*.mp4
bash scripts/finish.sh
