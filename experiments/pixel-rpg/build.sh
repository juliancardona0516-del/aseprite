#!/bin/sh
# One-command rebuild of «El desierto»: frames + SFX → out/desierto.mp4, out/desierto-sfx.wav (−14 LUFS),
# out/subtitles_es.srt, out/poster.jpg. Needs Node with Playwright (Chromium) and ffmpeg.
set -e
cd "$(dirname "$0")"
mkdir -p out
node ../spike-25d/capture.cjs --page ../pixel-rpg/desierto.html --out out/raw.mp4 --frames out/frames --fps 30
M=$(ffmpeg -hide_banner -i out/frames/audio.wav -af loudnorm=I=-14:TP=-1:LRA=11:print_format=json -f null - 2>&1 | tr -d ' \t",' | grep -E '^(input_i|input_tp|input_lra|input_thresh|target_offset):' | sed 's/^input_/measured_/;s/target_offset/offset/;s/:/=/' | tr '\n' ':')
ffmpeg -loglevel error -y -i out/frames/audio.wav -af "loudnorm=I=-14:TP=-1:LRA=11:${M}linear=true" -ar 48000 -c:a pcm_s16le out/desierto-sfx.wav
ffmpeg -loglevel error -y -i out/raw.mp4 -i out/desierto-sfx.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart out/desierto.mp4
node srt.cjs desierto.html > out/subtitles_es.srt
ffmpeg -loglevel error -y -ss 16.9 -i out/desierto.mp4 -frames:v 1 -q:v 2 out/poster.jpg
rm -rf out/frames out/raw.mp4
echo "out/desierto.mp4 out/desierto-sfx.wav out/subtitles_es.srt out/poster.jpg"
