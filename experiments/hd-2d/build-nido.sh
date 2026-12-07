#!/usr/bin/env bash
# Pixel Quest · El nido — render → out/nido/nido.mp4 (+ nido-sfx.wav, subtitles_es.srt, poster.jpg)
# Needs Node + Playwright (Chromium) + ffmpeg. Frames render in parallel workers (WORKERS, default 3).
set -euo pipefail
cd "$(dirname "$0")"
W=${WORKERS:-3}; FPS=30; N=$((34 * FPS)); CAP="node ../spike-25d/capture.cjs --serve --page ../hd-2d/nido.html --frames out/nido/frames --fps $FPS"
mkdir -p out/nido && rm -rf out/nido/frames
for ((k = 0; k < W; k++)); do $CAP --from $((N * k / W)) --to $((N * (k + 1) / W)) & done; wait
$CAP --audio-only
# SFX loudness: two-pass loudnorm to -16 LUFS, true peak -1 dB
M=$(ffmpeg -hide_banner -i out/nido/frames/audio.wav -af loudnorm=I=-16:TP=-1:LRA=11:print_format=json -f null - 2>&1 | tr -d ' \t",' | grep -E '^(input_i|input_tp|input_lra|input_thresh|target_offset):')
v() { echo "$M" | grep "^$1:" | cut -d: -f2; }
ffmpeg -hide_banner -loglevel error -y -i out/nido/frames/audio.wav -af "loudnorm=I=-16:TP=-1:LRA=11:measured_I=$(v input_i):measured_TP=$(v input_tp):measured_LRA=$(v input_lra):measured_thresh=$(v input_thresh):offset=$(v target_offset):linear=true" -ar 48000 out/nido/nido-sfx.wav
cp out/nido/nido-sfx.wav out/nido/frames/audio.wav
node ../spike-25d/capture.cjs --encode-only --frames out/nido/frames --fps $FPS --out out/nido/nido.mp4
node srt.cjs nido_story.js > out/nido/subtitles_es.srt
ffmpeg -hide_banner -loglevel error -y -ss 18.95 -i out/nido/nido.mp4 -frames:v 1 -q:v 2 out/nido/poster.jpg
echo "listo: out/nido/nido.mp4"
