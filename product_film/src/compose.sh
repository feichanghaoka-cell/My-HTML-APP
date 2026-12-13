#!/bin/bash
# Usage: compose.sh <frames_dir> <output_dir>   (frames f0000.png .. f0556.png; last frame is held to 20 s)
set -e
F=$1; O=$2
ffmpeg -v error -y -framerate 30 -start_number 0 -i "$F/f%04d.png" -i "$O/soundtrack.wav" \
  -vf "tpad=stop_mode=clone:stop_duration=3,scale=1080:1920:flags=lanczos,unsharp=5:5:0.35:5:5:0.0,trim=duration=20,format=yuv420p" \
  -r 30 -c:v libx264 -preset slow -crf 15 -profile:v high -pix_fmt yuv420p -color_primaries bt709 -color_trc bt709 -colorspace bt709 \
  -c:a aac -b:a 256k -ar 48000 -ac 2 -t 20 -movflags +faststart "$O/Product_Film.mp4"
ffmpeg -v error -y -i "$O/Product_Film.mp4" -vf "select='eq(n\,30)+eq(n\,80)+eq(n\,112)+eq(n\,160)+eq(n\,225)+eq(n\,262)+eq(n\,340)+eq(n\,385)+eq(n\,440)+eq(n\,470)+eq(n\,520)+eq(n\,585)',scale=540:960,tile=4x3:padding=8:margin=8:color=0x0a0a0a" -vsync 0 -frames:v 1 -q:v 2 "$O/Product_Keyframes.jpg"
