#!/usr/bin/env bash
# Assembles every deliverable from the rendered chunks and the mastered audio.
# Run from brand-film/: bash scripts/finish.sh
set -euo pipefail
cd "$(dirname "$0")/.."
R=renders
mkdir -p "$R"
# Rec.709, limited range, High profile. Chunks are JPEG-sourced (full-range BT.601),
# so convert once here and tag the result.
V709="scale=in_color_matrix=bt601:in_range=pc:out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p"
TAGS=(-colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv)
X264=(-c:v libx264 -profile:v high -preset medium -crf 18 -maxrate 18M -bufsize 36M -pix_fmt yuv420p -x264-params keyint=60:min-keyint=30)
X264S=(-c:v libx264 -profile:v high -preset medium -crf 19 -maxrate 12M -bufsize 24M -pix_fmt yuv420p -x264-params keyint=60:min-keyint=30)

# 1. join the film chunks losslessly
ls "$R"/chunks/Film-*.mp4 | sort | sed "s#^#file '$PWD/#;s#\$#'#" > "$R/chunks/list.txt"
ffmpeg -v error -y -f concat -safe 0 -i "$R/chunks/list.txt" -c copy "$R/chunks/film-joined.mp4"

# 2. the extended cut with sound (--master keeps -14 LUFS and leaves AAC headroom under -1 dBTP)
python3 audio/edit.py "$R/full.wav" "0:60" --master >/dev/null
ffmpeg -v error -y -i "$R/chunks/film-joined.mp4" -i "$R/full.wav" -map 0:v -map 1:a \
  -vf "$V709" "${X264[@]}" "${TAGS[@]}" -c:a aac -b:a 320k -ar 48000 -ac 2 -movflags +faststart -t 60 \
  "$R/tmp-full.mp4" && mv "$R/tmp-full.mp4" "$R/Daily-Brew-Extended-60s.mp4"

# 3. the 30 s commercial: one edit list, every cut on a beat, shared by picture and sound
CUT="0:4,5:7,16.5:19,21:26,27.5:32,34.5:37.5,41.5:42.5,47:50,55:60"
python3 audio/edit.py "$R/cut30.wav" "$CUT" --fade-out .3 --master >/dev/null
# one select over a single decode (trim + concat would hold every later segment in memory)
SEL=$(python3 - "$CUT" <<'EOF'
import sys
parts=[tuple(map(float,s.split(':'))) for s in sys.argv[1].split(',')]
print("select='"+"+".join(f"between(n,{round(a*30)},{round(b*30)-1})" for a,b in parts)+"',setpts=N/(30*TB)")
EOF
)
ffmpeg -v error -y -i "$R/chunks/film-joined.mp4" -i "$R/cut30.wav" -map 0:v -map 1:a -vf "$SEL,$V709" \
  "${X264S[@]}" "${TAGS[@]}" -r 30 -c:a aac -b:a 320k -ar 48000 -movflags +faststart -t 30 "$R/tmp-30.mp4"
mv "$R/tmp-30.mp4" "$R/Daily-Brew-Commercial-30s.mp4"

# 4. vertical reel (Reel composition rendered to renders/chunks/reel-video.mp4)
if [ -f "$R/chunks/reel-video.mp4" ]; then
  python3 audio/edit.py "$R/reel.wav" "1.5:4,21:24,26:27.5,35:37.5,41.5:42.9,55.4:59.5" --fade-out .5 --master >/dev/null
  ffmpeg -v error -y -i "$R/chunks/reel-video.mp4" -i "$R/reel.wav" -map 0:v -map 1:a -vf "$V709" "${X264S[@]}" "${TAGS[@]}" \
    -c:a aac -b:a 320k -ar 48000 -movflags +faststart -t 15 "$R/tmp-reel.mp4" && mv "$R/tmp-reel.mp4" "$R/Daily-Brew-Reel.mp4"
fi

# 5. hero loop (HeroLoop composition rendered to renders/chunks/HeroLoop-00.mp4), silent
if [ -f "$R/chunks/HeroLoop-00.mp4" ]; then
  ffmpeg -v error -y -i "$R/chunks/HeroLoop-00.mp4" -an -vf "$V709" "${X264S[@]}" "${TAGS[@]}" -movflags +faststart "$R/tmp-loop.mp4" \
    && mv "$R/tmp-loop.mp4" "$R/Daily-Brew-Hero-Loop.mp4"
fi

# 6. silent, optimised web version of the commercial; starts at 0.5 s so its last frame
#    (film frame 1799, the drop) leads straight back into it
ffmpeg -v error -y -i "$R/Daily-Brew-Commercial-30s.mp4" -an -vf "trim=start=0.5,setpts=PTS-STARTPTS" \
  -c:v libvpx-vp9 -crf 34 -b:v 0 -row-mt 1 -cpu-used 4 -deadline good -pix_fmt yuv420p "${TAGS[@]}" "$R/tmp-web.webm" \
  && mv "$R/tmp-web.webm" "$R/Daily-Brew-Web.webm"

# 7. stems
cp audio/out/music.wav "$R/Daily-Brew-Music.wav"
cp audio/out/sfx.wav "$R/Daily-Brew-SFX.wav"
cp audio/out/mix.wav "$R/Daily-Brew-Mix.wav"
echo "done"
