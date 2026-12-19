# 10 · ModelScope 视频微调效果库

> 来源：ModelScope 社区公开仓库（实测 2026-12-19，无需登录即可下载）。
> 这些是 **ComfyUI 侧** LoRA（Wan / LTX / H3），不是 Tela 的 `--lora` 加载对象；
> Tela 侧微调见 `09-fine-tunes-and-downloads.md`（`:fold`/`:branch`）。

## 1. 发现效果（无需 gated 搜索 API）

ModelScope 的公开搜索 API 需要登录，所以本 skill 用**本地目录 + 关键词过滤**：

```bash
python3 scripts/fetch_model.py --search 运镜          # 推镜 / 自然运镜
python3 scripts/fetch_model.py --search 电影感        # MoviiGen
python3 scripts/fetch_model.py --family ltx           # 全部 LTX 效果
python3 scripts/fetch_model.py --search cinemagraph --kind lora
python3 scripts/fetch_model.py --list                 # 全量
```

匹配字段：id、效果词（中英）、触发词、说明、family。忠实于 `LORA_DB`，不联网、不依赖登录。

## 2. 效果表

| 效果词 | LoRA id | 基座 | 触发词 | 强度 | 说明 |
|---|---|---|---|---|---|
| 电影感 / cinematic | `wan22_moviigen` | Wan 2.2 T2V A14B | — | 0.5 | VACE 鸡尾酒套装；CFG 2，配 CausVid/AccVid/DetailEnhancer 可 10 步 |
| 10步 / 加速 | `wan22_accvid_10step` | Wan 2.2 T2V A14B | — | 0.5 | 10 步加速；CFG 2，权重 0.5 |
| 推镜 / camera | `wan22_camera_pushin` | Wan 2.2 I2V A14B 720p | `Push-in camera` | 0.8 | 100 段航拍训练，自然推进运镜 |
| 循环动图 / cinemagraph | `ltx25_cinemagraph` | LTX 2.5 22B | `CINEMAGRAPH_MOTION` | 1.0–1.2 | 只让局部动，其余冻结；30 步、CFG 4、STG v=1.0@block29 |
| 角色控制 / 相机控制 | `h3_world_control` | MiniMax-H3 | `W/A/S/D` 角色，`I/J/K/L` 相机，`F` 快速 | 1.0 | 轻量 LoRA（0.199% 参数），文本指令控制运动 |
| Q版 / chibi | `wan22_chibi_boy_high` + `_low` | Wan 2.2 A14B | `hs_boy, a 3d rendering` | 0.4–1.0 | **高低噪双专家，必须成对加载** |
| 三国 / sanguo | `wan22_sanguo_high` + `_low` | Wan 2.2 A14B | `sanguo, 3D illustration style` | 1.0 | 同上，成对加载 |
| 自然运镜 | `ltx23_natural_camera` | LTX 2.3 | — | 0.8 | 仓库另有 st1000/st2000，本条取 st3000 |

## 3. Wan 2.2 高低噪双 LoRA（关键）

Wan 2.2 A14B 是 MoE：高噪专家管构图、低噪专家管细节。
`wan22_chibi_boy_*` / `wan22_sanguo_*` 各有 high / low 两个文件，
在 ComfyUI 里要用 **两个 `LoraLoaderModelOnly`**，分别接到 high / low 采样器。
`fetch_model.py` 只下载时不会自动配对；用 `expand_lora_set()` 或 `references/schemas.md` 记录：

```python
from lib.models import expand_lora_set
expand_lora_set(["wan22_chibi_boy_high"])
# -> ['wan22_chibi_boy_high', 'wan22_chibi_boy_low']
```

不要把 high 文件加载到 low 节点（反之亦然）——会出现色块和运动崩坏。

## 4. 下载

```bash
# 单个效果（默认 dry-run）
python3 scripts/fetch_model.py --id wan22_camera_pushin --source modelscope --root "$COMFYUI_MODELS"
python3 scripts/fetch_model.py --id wan22_camera_pushin --source modelscope --root "$COMFYUI_MODELS" --execute

# 一次下载一组（按顺序，别并发占满显存；下载本身不占 GPU）
for id in wan22_moviigen wan22_accvid_10step wan22_camera_pushin ltx25_cinemagraph h3_world_control; do
  python3 scripts/fetch_model.py --id $id --source modelscope --root "$COMFYUI_MODELS" --execute
done
```

落盘 `<root>/loras/<filename>`；已存在文件跳过，记录写入 `data/downloads.jsonl`。

远端（Windows）用密钥 SSH，路径正斜杠：
```bash
ssh -i ~/.orbstack/ssh/id_ed25519 -o IdentitiesOnly=yes zheng@192.168.1.19 \
  "cmd.exe /c \"cd /d D:\av-studio\skill && python scripts\fetch_model.py --id wan22_moviigen --source modelscope --root D:/av-studio/models/comfy --execute\""
```

## 5. 与 Tela 的边界

| 场景 | 用哪个 |
|---|---|
| H3 / Ideogram 的写实、动作、turbo、一致性 | Tela `--lora`（`LORA_DB` 中 family=h3/ideogram），`:fold`/`:branch` |
| Wan 2.2 / LTX 的社区效果（运镜、cinemagraph、角色、加速） | ComfyUI + 本文效果库，`LoraLoaderModelOnly` |
| 想把这些 Wan/LTX LoRA 塞进 Tela | **不支持**；Tela 的 LoRA 通道只认 H3/Ideogram Checkpoint |

## 6. 组合建议

- **电影感短片**：`wan22_moviigen` (0.5) + `wan22_accvid_10step` (0.5) + `wan22_camera_pushin` (0.8)，CFG 2、10 步。
  注意叠加时各自调低强度，效果会相加。
- **产品静物动态化**：`ltx25_cinemagraph` (1.1)，prompt 明确写"only the [element] moves; everything else frozen"。
- **角色一致动画**：`wan22_chibi_boy_high/low` 成对 + 统一触发词 `hs_boy`，参考图走 I2V。
- **交互式运镜**：`h3_world_control`，用文本指令 W/A/S/D、I/J/K/L 控制。

## 7. 验收

1. `--search 运镜` 命中 2 个效果；`--family ltx` 命中 2 个。
2. `expand_lora_set(["wan22_chibi_boy_high"])` 返回两个文件。
3. 下载后文件落在 `$COMFYUI_MODELS/loras/`，`downloads.jsonl` 有记录。
4. 触发词与强度写进 shot card 的 `recipe` 字段，便于复现。
