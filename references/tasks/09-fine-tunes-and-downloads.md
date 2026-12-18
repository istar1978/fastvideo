# 09 · 微调效果与模型下载

## A. 微调 / LoRA 效果

用户说「写实一点」「动作再猛」「加速」「别换脸」「做成电影质感」时，不要只改 prompt——
先查 `scripts/lib/models.py:LORA_DB` 是否有对应效果，用 `--lora-effect` 挂载。

### 1. 解析效果词

```bash
python3 -c "import sys;sys.path.insert(0,'scripts');from lib.models import lora_for_effect,lora_flag;print(lora_for_effect('写实'));print(lora_flag('mmh3_realism_slider',quant='dit=int8'))"
```

支持中英文别名：`写实/realism`、`动作/打斗/combat`、`速度/镜头/motion`、`修复/repair`、
`turbo/4步`、`加速/distill`、`一致性/参考/reference`、`编辑/image-edit`、`风格/质感/style`。

### 2. 生成命令（精度自动匹配 fold/branch）

```bash
# INT8 检查点 -> :fold
python3 scripts/tela_run.py --project <proj> --shot s001 \
  --checkpoint minimax_h3_ref2va_pruned_int8_convrot.safetensors \
  --quant dit=int8 --quant text=int8 \
  --lora-effect 写实 --lora-effect 一致性 --lora-strength 0.85 \
  --spark on --audio forced --execute

# INT4 检查点 -> 自动 :branch
python3 scripts/tela_run.py --project <proj> --shot s001 \
  --checkpoint minimax_h3_int4.safetensors --quant dit=int4 \
  --lora-effect turbo --sampler lcm --knots 1.0,0.8,0.0 --execute
```

`--lora` 可传原始值（如 `adapter.safetensors:1.0:fold`）与 `--lora-effect` 叠加。可重复。
`--lora-strength` 覆盖所有 effect 的默认强度。

### 3. 常见效果组合

| 目标 | 组合 |
|---|---|
| 写实人物短片 | `--lora-effect 写实 --lora-effect 一致性`，`--quant dit=int8`，`--spark on` |
| 动作/打斗 | `--lora-effect 动作 --lora-effect 速度`，帧数 73–107 |
| 快速草图/首尾帧 | `--lora-effect turbo --sampler lcm --knots ...` 或 `--sampler piflow --steps 4 --shift 12/3 --dwd-adapter` |
| 消除闪烁 | 生成后 `tela render -i clip.mp4 --upscaler relayvsr`（不是靠 LoRA） |
| 角色跨镜头一致 | 先 `ip-lock.json` 锁 seed/anchor，再 `--lora-effect 一致性 --ref sheet.png:0.92mp` |

### 4. 本机已有微调（无需下载）

`H3_speed_slider_1.1`、`H3_Combat_V2`、`Motion_Repair_V2`、
`minimax_h3_fl2v_turbo_4step_v1.2`、`minimax_h3_turbo_v4_step600_ema`、
`minimax_h3_dmad_full_dareties_v4`、`moss_image_edit_lora_rank_64_bf16`
均在 `D:\av-studio\models\comfy\loras\`。

## B. 切换模型家族

`--checkpoint` 直接指定新家族的 checkpoint 文件名（裸名从 `diffusion_models/` 解析）：

| 想要 | checkpoint | 备注 |
|---|---|---|
| 文生图 + 排版 | `ideogram_4.6_int8_convrot.safetensors` | `--snapback on` 零掩码换装 |
| 文生图（H3 家族） | `minimax_h3_image_pruned_int8_convrot.safetensors` | 可串 `--upscaler relayvsr` 到 2K |
| 首尾帧生视频 | `minimax_h3_hybrid_fl2va_ref2va_b25.safetensors` | 配 4-step turbo |
| 极速/省 VAE | `pi_h3_1_5.safetensors` | `--sampler piflow --steps 4 --shift 12/3 --dwd-adapter` |
| Blackwell 最高画质 | `minimax_h3_nvfp4.safetensors` | 仅 sm_120/121，`--quant attn=fp4` |
| Viggle 风格 | `viggle_remake_int4.safetensors` | 与 H3 INT4 同引擎 |

加 ControlNet：`--controlnet <file>:1.0:0.0:1.0 --control <image|video>`（文件放 `model_patches/`）。
小编码器：`--text-encoder Qwen3-VL-2B-Instruct --plato-key <key>`（裸名从 `plato_keys/` 解析）。

## C. 下载模型

### 1. 永远先探测镜像

```bash
python3 scripts/fetch_model.py --probe   # hf-mirror / modelscope 应 200；hf 常 000
python3 scripts/fetch_model.py --list    # 32 个模型 + 12 个 LoRA
```

### 2. 下载（默认 dry-run）

```bash
python3 scripts/fetch_model.py --id <id> --source hf-mirror --root "$TELA_MODELS"
python3 scripts/fetch_model.py --id <id> --source hf-mirror --root "$TELA_MODELS" --execute
```

- 默认 `hf-mirror`，备选 `--source modelscope`，必要时 `--modelscope-repo owner/name` 覆盖。
- 落盘 `<root>/<target>/<filename>`；已存在文件跳过，不覆盖。
-  `--sha256 <hex>` 校验；`--force` 才覆盖。
- 记录写入 `data/downloads.jsonl`。
- 批量：`deploy.py --apply --confirm <token> --download-models --source hf-mirror`。

### 3. 远端注意事项

远端是 Windows / cmd.exe。SSH 用密钥：
```bash
ssh -i ~/.orbstack/ssh/id_ed25519 -o IdentitiesOnly=yes zheng@192.168.1.19 "<命令>"
```
路径用正斜杠；含 `|` 或引号的 PowerShell 用 base64 `-EncodedCommand` 避免被 cmd 吞掉。
远端 Python 3.12 与 `huggingface-cli`、`modelscope` 均已安装。

### 4. 质量门

- 下载前 `select_models.py` 已按显存/许可筛过；商用项目自动屏蔽非商用模型。
- 磁盘 ≥ 1.5× 体积；`--offline` 可验证不依赖远程下载。
- 下载后 `tela doctor --json` 确认模型被识别，再 `tela_run.py --execute`。

## D. 验收

1. `--lora-effect 写实` 在 INT8 出 `:fold`、INT4 出 `:branch`。
2. `--steps` + `--knots` 同传被拦截（rc=2）。
3. 非 32 倍数的 `--size` 被拦截。
4. `fetch_model.py --probe` 显示 hf-mirror / modelscope 为 200。
5. `fetch_model.py --id <id> --execute` 后文件落在 `<root>/<target>/` 且 `downloads.jsonl` 有记录。
