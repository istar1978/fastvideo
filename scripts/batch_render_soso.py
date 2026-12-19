#!/usr/bin/env python3
"""Batch render all 12 shots for SOSO project via tela."""
import subprocess, sys, os, time, json

CKPT = "minimax_h3_hybrid_fl2va_ref2va_b25-49-int8.safetensors"
PROJ = r"C:\Users\star\projects\soso_short"
REFS = os.path.join(PROJ, "assets", "refs")
OUT = os.path.join(PROJ, "renders")
os.makedirs(OUT, exist_ok=True)

STYLE = "3D Pixar-style animation, soft subsurface scattering, expressive large eyes, warm cinematic lighting, shallow depth of field, Pixar quality rendering"
SOSO = "a fluffy smoke-gray Maine Coon cat with golden amber eyes, large tufted ears with lynx tips, bushy tail, plush coat"
OWNER = "a young Asian woman with round face, dark hair in loose bun, warm gentle expression, wearing casual home clothes"
NEG = "extra fingers, morphing, flickering, photorealistic, anime, cel shading"

shots = [
    ("s001", 42, [f"{REFS}\\soso_front.png"], f"{SOSO}, yawns and stretches on a windowsill in warm morning light, {STYLE}"),
    ("s002", 43, [f"{REFS}\\soso_front.png", f"{REFS}\\owner_front.png"], f"{SOSO}, ears perk up and turns head toward {OWNER} approaching in a cozy living room with warm morning light, {STYLE}"),
    ("s003", 44, [f"{REFS}\\soso_front.png", f"{REFS}\\owner_front.png"], f"{SOSO}, jumps down from windowsill and trots across wooden floor toward {OWNER}, tail up high, {STYLE}"),
    ("s004", 45, [f"{REFS}\\soso_front.png", f"{REFS}\\owner_front.png"], f"{SOSO}, rubs against {OWNER}'s legs in a circular motion, looks up with golden eyes, purring, {OWNER} smiles down, {STYLE}"),
    ("s005", 46, [f"{REFS}\\soso_front.png", f"{REFS}\\owner_front.png"], f"{OWNER} lifts {SOSO} up gently onto her shoulder, SOSO settles comfortably, bushy tail drapes down, {STYLE}"),
    ("s006", 47, [f"{REFS}\\soso_front.png", f"{REFS}\\owner_front.png"], f"{OWNER} cooking at the stove in a modern kitchen, {SOSO} sits on the counter edge watching intently, tail swaying, warm overhead light, {STYLE}"),
    ("s007", 48, [f"{REFS}\\soso_front.png", f"{REFS}\\owner_front.png"], f"{SOSO} on kitchen counter extends one paw toward ingredients, {OWNER} gently taps SOSO's nose with a spoon, both playful, {STYLE}"),
    ("s008", 49, [f"{REFS}\\soso_front.png", f"{REFS}\\owner_front.png"], f"{OWNER} sits on beige sofa reading a book, {SOSO} curled asleep on her lap, afternoon warm light through window, {STYLE}"),
    ("s009", 50, [f"{REFS}\\soso_front.png", f"{REFS}\\owner_front.png"], f"{SOSO} rolls over on {OWNER}'s lap showing fluffy belly, {OWNER} gently pets the belly, SOSO's paws twitch contentedly, {STYLE}"),
    ("s010", 51, [f"{REFS}\\soso_front.png", f"{REFS}\\owner_front.png"], f"{OWNER} in cozy bedroom with warm bedside lamp, {SOSO} leaps onto the soft bedding and circles before settling, evening golden light, {STYLE}"),
    ("s011", 52, [f"{REFS}\\soso_front.png", f"{REFS}\\owner_front.png"], f"{SOSO} curls up beside {OWNER}'s pillow on soft bedding, eyes half-closed, purring softly, warm bedside lamp glow, {STYLE}"),
    ("s012", 53, [f"{REFS}\\soso_front.png", f"{REFS}\\owner_front.png"], f"moonlight through window falls on {SOSO} and {OWNER} sleeping peacefully together on soft bedding, SOSO's smoke-gray fur glows silver in moonlight, serene ending, {STYLE}"),
]

# No LoRA - avoid path issues; use higher steps for quality
STEPS = "20"

for sid, seed, refs, prompt in shots:
    out_path = os.path.join(OUT, f"{sid}.mp4")
    if os.path.exists(out_path):
        print(f"[skip] {sid} already exists")
        continue

    cmd = [
        "tela", "render",
        "--checkpoint", CKPT,
        "--quant", "dit=int8",
        "--quant", "text=int8",
        "--audio", "none",
        "--seed", str(seed),
        "--frames", "81",
        "--size", "640x1120",
        "--steps", STEPS,
        "--cfg", "1.0",
        "--prompt", prompt,
        "--prompt-neg", NEG,
        "-o", out_path,
    ]
    for r in refs:
        cmd += ["--ref", r]

    print(f"\n[{sid}] rendering... (seed={seed}, refs={len(refs)})")
    t0 = time.time()
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    elapsed = time.time() - t0

    if result.returncode == 0:
        print(f"[{sid}] OK in {elapsed:.1f}s -> {out_path}")
    else:
        print(f"[{sid}] FAILED rc={result.returncode}")
        print(result.stderr[-500:] if result.stderr else result.stdout[-500:])

print(f"\n=== Batch complete ===")
for sid, _, _, _ in shots:
    p = os.path.join(OUT, f"{sid}.mp4")
    exists = os.path.exists(p)
    size = os.path.getsize(p) if exists else 0
    print(f"  {sid}: {'OK' if exists else 'MISSING'} ({size//1024}KB)")