#!/usr/bin/env bash
# Full 12-shot SOSO/薮薮 long video — FIXED BASELINE 2026-12-20
#  Verified SOP (see av-studio references/long-video-playbook.md §8):
#   - audio VAE corrected (proper latents_mean/std) -> no hiss
#   - COLD START: only character refs (cat+owner), NO scene ref
#       (3-ref cat+owner+scene made the owner semi-transparent in kitchen, see §8.1 rule 4)
#   - CHAIN: --first-frame = previous shot's last frame + FULL character refs (cat+owner)
#       (first-frame alone caused cat identity drift + multi-clone; first-frame locks frame0,
#        refs lock identity — both required, see §8.1 rule 1)
#   - Chinese dialogue (S1)+<d>[Chinese]; cat named 薮薮; no repeated window action
set -u
TELA="/d/tela/bin/tela.exe"
BASE="C:/Users/star/projects/soso_short/full12"
ADIR="C:\\Users\\star\\projects\\soso_short\\assets\\refs"
RDIR="C:\\Users\\star\\projects\\soso_short\\full12\\renders"
CKPT="minimax_h3_hybrid_fl2va_ref2va_b25-49-int8.safetensors"
LORA="minimax_h3_fl2v_turbo_4step_v1.2_768p_comfyui_bf16.safetensors:1.0:fold"
COMMON="--checkpoint $CKPT --lora $LORA --sampler euler --cfg 1.0 --shift 12/3 --steps 4 --spark on --quant dit=int8 --quant text=int8 --vram-budget 23gb --ram-budget 40gb --cuda-graph on --frames 121 --size 1280x704 --audio generate"

# Full character reference set — used by BOTH cold starts and chains.
CHAR_REFS=(--ref "$ADIR\\soso_front.png:match" --ref "$ADIR\\owner_front.png:match")

render_cold(){  # $1=shot $2=seed — scene described in prompt, NO scene ref (prevents semi-transparent body)
  local s=$1 seed=$2
  echo "=== $s COLD START ($(date +%T)) ==="
  "$TELA" render $COMMON --seed $seed "${CHAR_REFS[@]}" \
    --prompt @"$BASE/prompts/$s.txt" -o "$RDIR\\$s.mp4" 2>&1 | grep -E "render ·|no tensor|error|clip i"
  echo "$s rc=${PIPESTATUS[0]}"
}
render_chain(){  # $1=shot $2=seed $3=prev_shot — first-frame + full char refs
  local s=$1 seed=$2 prev=$3
  echo "=== $s CHAIN from $prev ($(date +%T)) ==="
  ffmpeg -hide_banner -loglevel error -i "$BASE/renders/$prev.mp4" -vf "select='eq(n\,120)'" -frames:v 1 "$BASE/_diag/${prev}_tail.png" -y
  "$TELA" render $COMMON --seed $seed --first-frame "$BASE\\_diag\\${prev}_tail.png" "${CHAR_REFS[@]}" \
    --prompt @"$BASE/prompts/$s.txt" -o "$RDIR\\$s.mp4" 2>&1 | grep -E "render ·|no tensor|error|clip i"
  echo "$s rc=${PIPESTATUS[0]}"
}

# Chain 1: living room morning
render_cold  s001 201
render_chain s002 202 s001
render_chain s003 203 s002
render_chain s004 204 s003
render_chain s005 205 s004
# Chain 2: kitchen morning (cold start)
render_cold  s006 206
render_chain s007 207 s006
# Chain 3: living room afternoon (cold start)
render_cold  s008 208
render_chain s009 209 s008
# Chain 4: bedroom evening/night (cold start)
render_cold  s010 210
render_chain s011 211 s010
render_chain s012 212 s011

echo "=== ALL DONE $(date +%T) ==="
ls -l "$BASE/renders/"*.mp4
