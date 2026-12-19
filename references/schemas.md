# 规范 JSON Schema（v1.0）

所有脚本读写这些结构。`project.py validate` 与 `selftest.py` 做简化校验（必填字段、类型、引用完整性），
不引入 jsonschema 依赖。时间统一秒（float），分辨率统一 `WxH` 字符串，种子为 int。

## 1. manifest.json（项目唯一事实源）

```json
{
  "schema_version": "1.0",
  "id": "proj_20261218_001",
  "logline": "一只猫从咖啡杯后探头，最后出现品牌 logo",
  "duration_sec": 30,
  "aspect": "16:9",
  "resolution": "1920x1080",
  "fps": 24,
  "language": "zh",
  "commercial": false,
  "delivery": { "format": "mp4", "codec": "h264", "lufs": -14 },
  "style_id": "style_001",
  "ip_assets": [
    {
      "id": "char_cat",
      "kind": "character",
      "name": "橘猫",
      "anchor_phrase": "an orange tabby with a torn left ear and green eyes",
      "seed": 42,
      "lora": "cat_v1.safetensors:0.8:fold",
      "ref_files": ["assets/refs/char_cat_front.png"]
    }
  ],
  "shots": [
    {
      "id": "s001",
      "duration_sec": 5,
      "ip_refs": ["char_cat"],
      "style_id": "style_001",
      "recipe": "establishing",
      "prompt": "close-up, ...",
      "engine_hint": "tela",
      "status": "planned",
      "action": "one single action beat",
      "start_state": "entry state of the shot",
      "end_state": "exit state of the shot",
      "negative": "extra fingers, morphing",
      "chain": false,
      "reanchor": false,
      "prev_shot": null,
      "transition": "cut",
      "scene": "cafe_interior",
      "time_of_day": "afternoon",
      "character_states": {
        "char_cat": { "emotion": "curious", "pose": "sitting", "position": "left" }
      },
      "prop_states": { "prop_jade_flute": "intact" }
    }
  ],
  "audio": { "music": null, "voice": null, "sfx": [], "target_lufs": -14 },
  "created_at": "2026-12-18T22:00:00Z"
}
```

必填：`schema_version, id, logline, duration_sec, aspect, resolution, fps, language, commercial, style_id, shots`。
约束：`shots[].ip_refs` 中每个 id 必须存在于 `ip_assets[].id`（或为空）；`shots[].style_id` 必须等于 `style_id`。

### 跨镜连续性字段（shots[] 内，声明式，由引擎原生能力执行）

| 字段 | 类型 | 说明 |
|---|---|---|
| `prev_shot` | string \| null | 前一个镜头 id；null 表示开场或场景切换 |
| `transition` | string | 衔接方式：`cut` / `dissolve` / `fade` / `wipe` / `match` / `smash` / `jump` |
| `scene` | string | 场景 id（对应 ip-lock 中 kind=scene 的资产 id） |
| `time_of_day` | string | 光照时段：`dawn` / `morning` / `noon` / `afternoon` / `dusk` / `evening` / `night` / `golden-hour` / `blue-hour` / `overcast` / `interior-neutral` / `artificial` |
| `character_states` | object | 角色状态快照：`{ char_id: { emotion, pose, position, clothing } }` |
| `prop_states` | object | 道具状态快照：`{ prop_id: state_string }`；状态单调递进（`intact` → `damaged` → `cut` → `broken` → `consumed`） |

**引擎执行方式**：
- **Tela**：`prev_shot` → 用 `--ref <prev_clip_last_frame> --ref <ip_lock_ref>` 双锚定；`transition` → `edit.json` 中 `dissolve`/`fade` 映射到 ffmpeg `xfade`；`chain` → `--extend <clip>` 尾帧续接。
- **ComfyUI**：`character_states` → IP-Adapter / Reference-only 节点注入；`scene` → ControlNet depth/pose 锁定；`prop_states` → 关键帧先行（首帧含道具状态）+ I2V。
- **edit.json**：`transition` 字段直接映射到 `edit.json` 的 `transitions[]` 数组，由 `edit_assemble.py` 生成 ffmpeg 命令。

## 2. ip-lock.json（跨镜头一致性锁文件）

```json
{
  "schema_version": "1.0",
  "assets": {
    "char_cat": {
      "kind": "character",
      "anchor_phrase": "an orange tabby with a torn left ear and green eyes",
      "seed": 42,
      "lora": "cat_v1.safetensors:0.8:fold",
      "ref_files": [{ "path": "assets/refs/char_cat_front.png", "sha256": "..." }],
      "negative_anchor": "no collar, no glasses",
      "created_at": "2026-12-18T22:05:00Z"
    },
    "prop_jade_flute": { "kind": "prop", "anchor_phrase": "...", "seed": 7, "lora": null, "ref_files": [], "created_at": "..." }
  }
}
```

必填：`schema_version, assets`。每个 asset 必填 `kind, anchor_phrase, seed`；`kind ∈ {character, prop, scene}`。
`ip_consistency.py check`：遍历 manifest.shots，对每个 `ip_refs` 确认 lockfile 有条目、anchor 非空、ref_files 路径存在
（若文件缺失记 warning 而非 error，便于先规划后补图）、且 prompt 含 anchor 词（可关 `--strict-anchor`）。

## 3. style.json（风格 bible 的机器可读部分）

```json
{
  "schema_version": "1.0",
  "id": "style_001",
  "name": "霓虹雨夜",
  "prompt_suffix": "neon-lit rainy night, teal and magenta practicals, shallow depth of field, 35mm anamorphic",
  "negative": "flat lighting, daylight, oversaturated skin",
  "style_lock_negative": "anime, cartoon, illustration, cel shading",
  "controlnet": "depth",
  "ref_images": ["assets/style/ref_neon.jpg"],
  "lut": null,
  "color_notes": "crush blacks, keep highlights warm"
}
```

必填：`schema_version, id, name, prompt_suffix`。单一 `style_id` 被所有 shot 引用（见 manifest 约束）。

## 4. env.json（环境探测结果）

```json
{
  "schema_version": "1.0",
  "host": "local",
  "os": "darwin",
  "arch": "arm64",
  "gpu": { "name": "NVIDIA RTX 4090", "vram_gb": 24, "sm": "89", "driver": "560.00" },
  "cuda": "12.8",
  "ram_gb": 64,
  "disk_free_gb": 900,
  "caps": { "tela": true, "comfyui": false, "ffmpeg": true, "ffprobe": true, "ssh": true },
  "models": { "tela_root": "/Users/me/.tela/models", "comfy_root": "/Users/me/ComfyUI/models" },
  "remote": { "host": "192.168.1.19", "port": 22, "reachable": true, "auth": "none|key|password-requested", "user": null, "claude_skills": null },
  "checked_at": "2026-12-18T22:00:00Z",
  "ttl_hours": 24
}
```

`gpu` 可为 `null`（无 CUDA GPU）。`checked_at` 超过 `ttl_hours` 时 `detect_env.py --cached` 自动重探。

## 5. deploy-plan.json（只出计划，不改系统）

```json
{
  "schema_version": "1.0",
  "created_at": "2026-12-18T22:10:00Z",
  "target": "local|remote",
  "commercial": false,
  "env_summary": { "vram_gb": 24, "cuda": "12.8", "disk_free_gb": 900 },
  "items": [
    {
      "task": "t2v",
      "engine": "tela",
      "model_id": "minimax_h3_int4",
      "quant": "int4",
      "approx_download_gb": 11.8,
      "source_url": "https://huggingface.co/sfumato-ai/MiniMax-H3-INT4",
      "target_path": "/Users/me/.tela/models/diffusion_models/minimax_h3_int4.safetensors",
      "license_ok": true,
      "warnings": ["BUSL-1.1: 营收 >= $1M 需商业许可"]
    }
  ],
  "total_download_gb": 11.8,
  "disk_feasible": true,
  "commands": ["curl -L -C - -o ... <url>"],
  "verdict": "recommend"
}
```

`verdict ∈ {recommend, blocked}`；`blocked` 时给出 `blockers[]`（如无 GPU / CUDA 过低 / 磁盘不足 / 许可冲突）。

## 6. edit.json（剪辑时间线，EDL 风格）

```json
{
  "schema_version": "1.0",
  "fps": 24,
  "resolution": "1920x1080",
  "video_tracks": [
    { "clip": "renders/s001.mp4", "in": 0, "out": 5 },
    { "clip": "renders/s002.mp4", "in": 0, "out": 5 }
  ],
  "audio_tracks": [
    { "clip": "audio/voice.wav", "in": 0, "out": 10, "gain_db": 0, "role": "voice" },
    { "clip": "audio/music.wav", "in": 0, "out": 10, "gain_db": -8, "role": "music", "duck_under_voice": true }
  ],
  "transitions": [{ "at": 5, "type": "cut", "duration_sec": 0 }],
  "subtitles": "subs/zh.srt",
  "loudness_target_lufs": -14,
  "output": "output/final.mp4"
}
```

必填：`schema_version, fps, resolution, video_tracks, output`。`edit_assemble.py` 据此生成 ffmpeg filter_complex。

## 7. provenance.jsonl（追加日志，非 schema 文件）

每行一条：
```json
{"ts":"...","shot_id":"s001","engine":"tela","model":"minimax_h3_int4","seed":42,"prompt_sha256":"...","refs":["..."],"manifest_id":"proj_...","cmd":"..."}
```
