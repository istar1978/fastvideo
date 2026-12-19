#!/usr/bin/env bash
# Tela 多镜成片：响度统一 + 拼接（实测固化 2026-12-19）
# 用法：bash tela_loudnorm_concat.sh <shot1.mp4> <shot2.mp4> ... <输出.mp4>
# 目标 I=-16 LUFS / LRA=11 / TP=-1.5；固定 48kHz 立体声避免 concat 时 AAC 解码报错。
set -u
shots=("$@")
[ "${#shots[@]}" -lt 2 ] && echo "usage: $0 <shot1.mp4> ... <output.mp4>" && exit 1
out="${shots[${#shots[@]}-1]}"
unset 'shots[${#shots[@]}-1]'
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
idx=0
for s in "${shots[@]}"; do
  idx=$((idx+1))
  # pass1 测量
  m=$(ffmpeg -hide_banner -i "$s" -af "loudnorm=I=-16:LRA=11:TP=-1.5:print_format=json" -f null - 2>&1)
  get(){ echo "$m" | grep -m1 "\"$1\"" | sed -E 's/.*"(-?[0-9.]+).*/\1/'; }
  I=$(get input_i); LRA=$(get input_lra); TP=$(get input_tp); TH=$(get input_thresh); OFF=$(get target_offset)
  # pass2 施加 + 锁定 48kHz
  ffmpeg -hide_banner -loglevel error -i "$s" \
    -af "loudnorm=I=-16:LRA=11:TP=-1.5:measured_I=${I}:measured_LRA=${LRA}:measured_TP=${TP}:measured_thresh=${TH}:offset=${OFF}:linear=true,aformat=sample_rates=48000:channel_layouts=stereo" \
    -c:v copy -c:a aac -b:a 192k -ar 48000 "$work/n${idx}.mp4" -y
  printf "file '%s'\n" "$work/n${idx}.mp4" >> "$work/list.txt"
  echo "shot $idx normalized (I was ${I} LUFS)"
done
ffmpeg -hide_banner -loglevel error -f concat -safe 0 -i "$work/list.txt" \
  -c:v libx264 -crf 18 -preset medium -c:a aac -b:a 192k -ar 48000 -movflags +faststart "$out" -y
echo "=== final: $out ==="
ffprobe -v error -show_entries format=duration,size -of default=noprint_wrappers=1 "$out"
ffmpeg -hide_banner -i "$out" -af ebur128=peak=true -f null - 2>&1 | grep -E "I:|LRA:|Peak:" | tail -3
