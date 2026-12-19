# 01 · 角色设计（Character Design）

## Trigger
「设计主角 / 人物设定 / 角色形象 / 让它每张图都是同一张脸 / 角色中途变样」。

## Input
角色描述、性格、服装、出现的镜头列表；manifest（若已初始化）。

## Steps
1. 先做**角色设定图（Character Sheet）**，这是身份一致性的第一杠杆（实测纯文字身份分 ~0.16 → 一张 4 视图 sheet ~0.67–0.70）：
   - 母版：正面或 3/4、柔和均匀光、中性表情、清晰服装、分辨率 ≥1024、无杂乱背景、无滤镜；**脸部占画面 ≥30%**。
   - 视图：正面 + 侧面 + 3/4 + 全身/服装（**4 张左右够**；9 张反而掉到 0.53）。服装/全身单独给全身图。
   - 生成后逐张对比，挑一张当母版，入 `assets/refs/<id>_sheet.png`；之后不再改母版（改母版=改角色）。
2. 注册 IP（`anchor_phrase` 写**最小可辨识名词短语**，只锁跨镜不变事实：颜色/材质/形制/标志配饰）：
   ```bash
   python3 {baseDir}/scripts/project.py add-asset --dir <project> \
     --id <char_id> --kind character --anchor "<逐字锚点英文短语>" \
     --seed 42 [--lora <file:0.8:fold>] [--ref assets/refs/<id>_sheet.png] --name "<中文名>"
   ```
3. 写一段**固定 50–80 词角色块**（外观/服装/配饰/体态），逐字复用；**身份锁放 prompt 最前**，配饰锁排在面部锁之前；提示词只写变化，不重描角色。
4. H3 生态优先用 **RefMod**（预编码参考适配器）：把设定图一次编码成 `.safetensors`，生成时零编码延迟注入；
   同一角色可叠 2–3 个来源（1.0/1.0/0.8）强化共有特征。命令：
   ```bash
   tela refmod --ref assets/refs/<id>_sheet.png -o <id>_refmod
   ```
   （或在 Tela `render --ref <sheet>` / ComfyUI RefMod 节点加载。）
5. 参数锁表（全片一致，逐镜复用）：seed / 采样器 / steps / CFG / 分辨率 / 帧数 / 模型版本 / 负向词。
   **seed 只控噪声不锁脸**；换 prompt 脸会变；同一 seed 必须同参数才有意义。
6. LoRA 是后手（15–25 张多角度图，30min–2h；权重 0.7–0.8 更灵活；只锁身份不锁服装）；
   参考密集镜头别用 4 步/turbo，用 20–25 步。
7. 生成后回填实际 seed/lora/ref hash 到 `ip-lock.json`，写 provenance。

## Engine / flags
- Tela：`--ref`、`--seed`、`--lora ...:fold|branch`、`--snapback on|off`、`--size`、`--frames 1`、
  `tela refmod --ref <sheet> -o <name>`。
- ComfyUI：FLUX 3 Klein / Qwen-Image 2.1 image-edit（**非商用**，商用换 Qwen-Image-2512 / FLUX.2 Klein 4B）；
  H3 R2V/Ref2VA 多参考；RefMod 节点。

## Output
`assets/refs/<id>_sheet.png`（母版 + 多视图）、`ip-lock.json` 条目、固定角色块文本。

## Consistency rule
每个出现该角色的 shot：`ip_refs` 含 `<char_id>`，prompt **逐字**含 `anchor_phrase`（放最前）与固定角色块；
seed/lora 与 ip-lock 一致。`ip_consistency.py --strict-anchor` + `prompt_lint.py` 机器复核。

## Quality gate
见 `qa.md` Q2（跨镜头身份一致，对母版打分：ArcFace ≥0.50 同一人 / <0.30 换人）、Q3（多视角一致）。
不一致的修复顺序：加参考图/sheet → 固定参数 → RefMod/多参考 → 回母版重生成 → 最后才考虑 LoRA。
