# 01 · 角色设计（Character Design）

## Trigger
「设计主角 / 人物设定 / 角色形象 / 让它每张图都是同一张脸」。

## Input
角色描述、性格、服装、出现的镜头列表；manifest（若已初始化）。

## Steps
1. 确认已在 `ip-lock.json` 有条目：
   ```bash
   python3 {baseDir}/scripts/project.py add-asset --dir <project> \
     --id <char_id> --kind character --anchor "<逐字锚点英文短语>" \
     --seed 42 [--lora <file:0.8:fold>] [--ref <正面图>] --name "<中文名>"
   ```
   `anchor_phrase` 是**身份契约**：外貌不可变细节（伤疤/瞳色/发色/标志配饰）。写得越具体越稳。
2. 生成设定图与关键帧：
   - Tela 路径（首选）：`tela render --checkpoint ideogram_4.6_int8_convrot.safetensors \
       --prompt "<anchor> + turnaround sheet, front/side/back" --seed 42 -o assets/refs/<id>_sheet.png`
     或 MiniMax H3 图像（`--frames 1 --size ...`）。
   - ComfyUI 路径：FLUX 3 Klein 或 Qwen-Image 2.1（**非商用**；商用换 Qwen-Image-2512 / FLUX.2 Klein 4B）。
3. 把实际使用的 seed / lora / ref hash 回填 `ip-lock.json`（`project.py add-asset` 或手改后 validate）。
4. 需要多视角一致时用 `--ref <正面图>` + `--snapback on`（Ideogram）或 `:fold` LoRA。
5. 生成后写 provenance：`tela_run.py --project <project> --shot <id> ...`（见 `tela_run.py`）。

## Engine / flags
- Tela：`--ref`、`--seed`、`--lora ...:fold|branch`、`--snapback on|off`、`--size`、`--frames 1`。
- ComfyUI：FLUX 3 Klein / Qwen-Image 2.1 image-edit 模板；多参考 ≤10 张。

## Output
`assets/refs/<id>_sheet.png`、正面/侧面/背面关键帧、`ip-lock.json` 锚点条目。

## Consistency rule
每个出现该角色的 shot：`ip_refs` 含 `<char_id>`，prompt 含逐字 `anchor_phrase`，seed 与 lora 与 ip-lock 一致。
`ip_consistency.py --strict-anchor` 机器复核。

## Quality gate
见 `qa.md` Q2（跨镜头身份一致）、Q3（多视角一致）。不一致优先固定 seed+lora，其次补参考图。
