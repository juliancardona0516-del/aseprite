#!/usr/bin/env bash
# Pixel Quest · Rumbo al desierto — render → out/viaje.mp4 (+ out/viaje-sfx.wav, out/subtitles_es.srt, out/poster.jpg)
# Needs Node + Playwright (Chromium) + ffmpeg. Frames render in parallel workers (WORKERS, default 3).
set -euo pipefail
cd "$(dirname "$0")"
W=${WORKERS:-3}; FPS=30; N=$((38 * FPS)); CAP="node ../spike-25d/capture.cjs --serve --page ../hd-2d/viaje.html --frames out/frames --fps $FPS"
mkdir -p out && rm -rf out/frames
for ((k = 0; k < W; k++)); do $CAP --from $((N * k / W)) --to $((N * (k + 1) / W)) & done; wait
$CAP --audio-only
# SFX loudness: two-pass loudnorm to -16 LUFS, true peak -1 dB
M=$(ffmpeg -hide_banner -i out/frames/audio.wav -af loudnorm=I=-16:TP=-1:LRA=11:print_format=json -f null - 2>&1 | tr -d ' \t",' | grep -E '^(input_i|input_tp|input_lra|input_thresh|target_offset):')
v() { echo "$M" | grep "^$1:" | cut -d: -f2; }
ffmpeg -hide_banner -loglevel error -y -i out/frames/audio.wav -af "loudnorm=I=-16:TP=-1:LRA=11:measured_I=$(v input_i):measured_TP=$(v input_tp):measured_LRA=$(v input_lra):measured_thresh=$(v input_thresh):offset=$(v target_offset):linear=true" -ar 48000 out/viaje-sfx.wav
cp out/viaje-sfx.wav out/frames/audio.wav
node ../spike-25d/capture.cjs --encode-only --frames out/frames --fps $FPS --out out/viaje.mp4
node srt.cjs > out/subtitles_es.srt
ffmpeg -hide_banner -loglevel error -y -ss 36 -i out/viaje.mp4 -frames:v 1 -q:v 2 out/poster.jpg
echo "listo: out/viaje.mp4"
