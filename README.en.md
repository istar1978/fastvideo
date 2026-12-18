# av-studio — Local Professional A/V Production Agent Skill

A Claude Code skill that turns a one-line brief into a finished film, entirely on local/intranet GPUs — no paid cloud APIs.

## Capabilities

- **Decompose** a brief into a manifest, shot list and dependency/cost estimate.
- **Character / prop / scene design** with cross-shot identity anchors written to `ip-lock.json`.
- **IP asset management** — machine-checked refs / seeds / LoRAs / anchor phrases per shot.
- **Script & storyboard** — script → beat sheet → shot cards → board frames.
- **Look development** — one `style_id` driving prompt suffixes, ControlNet and LUTs.
- **A/V editing** — ffmpeg timeline assembly; dubbing (MMAudio / `--dub`), music (ACE-Step 1.5), subtitles, loudness norm.
- **Super-resolution** — RelayVSR (H3 flicker), SeedVR2, ReCaVSR, LTX-2.5 Tiled Fusion (4K/8K).
- **Environment awareness** — detect GPU/CUDA/RAM/disk, recommend or (with approval) deploy the right models.
- **Fine-tunes / LoRAs** — 12 effects (realism, action, turbo 4-step, consistency, style) resolved from zh/en keywords; INT8→`:fold`, INT4→`:branch`.
- **Mirror downloader** — `hf-mirror.com` / `ModelScope` (huggingface.co is blocked in CN); resumable, sha256-verified, never overwrites.
- **Extended Tela families** — Ref2VA / FL2VA / H3-Image / FastH3-Omni / pi-H3 / Viggle-Remake / Ideogram 4.6 / ControlNet / Plato Keys / TaoMate-RefVSR.

## Install

```bash
cp -r . ~/.claude/skills/av-studio
```

Remote (192.168.1.19) deployment is SSH-only on port 22; see `references/deployment.md`.
Credentials are a deployment-time input — without them the skill stops at "recommend" and says so.

## Verification

```bash
python3 scripts/selftest.py
python3 scripts/detect_env.py
python3 scripts/select_models.py
```

Orchestration code is Apache-2.0; per-model licenses are enforced at runtime.
