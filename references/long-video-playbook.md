# 长视频生成问题与修复手册（Long-Video Playbook）

> 社区方案汇总（ComfyUI 官方文档、LTX 官方博客、MiniMax H3 RefMod 指南、跨镜连续性调研、cosmo-edge 421-clip 实测等，检索 2026-12）。
> 所有阈值/量化数字来自特定模型与作者实测，换模型/素材需在本机复测。
> 适用：多镜头 / 长片（>15s）、跨镜一致性、动作类镜头、H3/Wan/LTX/Tela。

## 0. 四条根因

1. **每次生成从噪声开始，模型不记忆上一镜** → 身份/风格只能靠每次显式注入的「锚」。
2. **误差逐段累积** → 纯尾帧链式续接约 20 段后崩坏（亮度 147→48、脸型变形）；每 2–3 段必须重新锚定。
3. **窗口/接缝** → 重叠不足或参数不一致会在接缝跳变；末帧常糊/暗/冻结。
4. **单镜任务过载** → 多动作 + 手势 + 运镜同时要求，模型解不了 → 动作失真/变形。

**三大修复原则**：分段 + 重叠窗口 · 双锚定（上一段末帧 + 原始参考）· 逐段 QA + 局部返工。

---

## 1. 风格漂移（写实 ↔ 漫画/动画跳变）

### 根因
- 每镜风格描述措辞不一致，或混用「high quality / detailed / cinematic」等模糊词 → 模型每次重新解释风格。
- 参考图同时带入了「风格」而不仅是「身份」；社区原则 **TEXT WINS**：参考图只提供身份（脸/发/衣/道具），渲染介质与调色由文字决定。
- 运动剧烈的镜头里时序注意力会优先保运动连贯、牺牲风格一致。
- LoRA 冲突（角色 LoRA + 风格 LoRA 权重打架）或蒸馏/turbo 步骤过低削弱风格/参考。

### 修复（按优先级）
1. **冻结 style block**：写一段固定风格描述（胶片/年代、镜头、光源、色板、介质），**逐字原样**拼进每个镜头；顺序固定，只改动作/机位。
   - 把 "cinematic" 换成具体：焦距、对比、阴影色调、颗粒。
   - 动画 → 写 `cel shading, clean line art, flat color tones`；写实 → 写具体镜头/光线/颗粒。
2. **风格锁负向词**（与内容/缺陷负向分开，各≤5 词）：
   - 目标写实 → 负向加 `anime, cartoon, illustration, cel shading`
   - 目标动画 → 负向加 `photorealistic, real person, photograph, 3D render`
   - 缺陷负向另放：`extra fingers, mutated hands, morphing, flickering, watermark`
3. **首帧/风格参考锚定**：风格最强的锚是第一帧；先出风格正确的静帧关键帧，再 I2V/首尾帧。
   - 参考图只给身份，不要让照片风格把动画拉回写实（TEXT WINS）。
4. **风格/角色 LoRA**：角色 LoRA 0.7–1.0；风格 LoRA 建议 dim 8–16 防过拟合；两者总权重 <1.8，冲突时次要降到 0.6–0.7。
5. **全片统一调色在剪辑**：LUT/直方图在外科后期统一做，不要每镜各调。
6. **每镜同模型**：不同模型不要在同一场景混用；必须换在场景切点换。
7. **缩短单镜**：4–8s；漂移随时长增长。长片用「多镜头/分段」而非一条长镜头。

### 验收
- 线稿粗细 / 瞳孔对称 / 发色 hex：跨镜差 >15 点或线宽变化 >20% 视为漂移 → 回炉该镜。
- `qa_video.py`：帧间亮度差标准差、亮度突变。

---

## 2. 角色/道具错误（换脸、金毛/浣熊突变）

### 根因
- **纯文字描述身份分仅 ~0.16**；一张 4 视图设定图（Character Sheet）可到 **0.67–0.70**。加了 sheet 同 prompt 同 seed 从 0.16→0.74（需脸部占画面 ≥30%）。
- 每镜描述不一致（换同义词/加形容词）；seed 只控噪声，**不锁身份**（换 prompt 脸仍变）。
- 单向尾帧链式续接 → 漂移累积；链式编辑逐段累积。
- 参考密集镜头用 4 步/turbo 会削弱参考生效（H3：4 步参考几乎不生效，用 20–25 步）。

### 修复（按可靠性）
1. **角色设定图（首选）**：1 张净底、均匀光、中性表情母版 + 3 视图（正/侧/3/4），~4 张够用（9 张反而掉到 0.53）；服装/全身另给全身图；分辨率 ≥1024、无背景杂乱。
2. **固定 50–80 词角色块**：逐字复用；身份锁放 prompt 最前；**提示词只写变化，不重描角色**；`anchor_phrase` 固定。
3. **RefMod（H3 生态）**：参考图/视频预编码为 `.safetensors`，零编码延迟；同一角色叠 2–3 个来源（1.0/1.0/0.8）强化共有特征；可与角色 LoRA 叠用。
4. **seed/采样参数锁**：seed + 采样器 + steps + CFG + 分辨率 + 帧数 + 模型版本 + 负向词全片一致；**只变一处**。
5. **LoRA 作为后手**：15–25 张多角度图，30min–2h；只锁身份不锁服装；权重 0.7–0.8 更灵活。
6. **双锚定 + 重锚定**：续接时同时给「上一段末帧」+「原始角色参考」；同来源链最多连续 2 段（硬上限 3），跨场景/漂移 → 回母版重新锚定。
7. **衔接方式按需求选**：脸/声音跨镜 → Ref2VA/R2V；必须精确接上一镜 → FL2VA（落地帧常冻结，续接前检测并绕开）；连续动作 → 尾帧接力（往前偏帧，别用字面最后一帧，删重复帧）。
8. **验收对母版，不对上一镜**（逐镜小漂移会累积）；ArcFace 身份分 ≥0.50 同一人，<0.30 换人；声音 CAM++ ≥0.70。
9. 提示词写**正面状态**（H3 cfg=1 时否定句会被当内容喂进去）；每个出声角色固定说话人 ID（S1）/（S2）。

---

## 3. 动作/变化失真（刀方向错、食物变形、手/道具融化）

### 根因
- 单镜塞多步动作（切→裹→烤）或同时要求手势+遮挡+运镜；模型解不了。
- 方向词模糊（left/right 相对相机还是屏幕），动词（running）本身多义。
- 镜头太长，手/脸错误在片尾集中出现。
- 每镜无记忆 → 道具回到旧状态。

### 修复
1. **每镜一个动作节拍（one-shot-one-beat）**：把「切→裹→油炸」拆成 3 镜；每镜只一个动作 + 至多一个运镜。
2. **写「起态→过程→终态」而不是动词目录**：
   - prompt 顺序：场景几何 → 稳定主体 → 一个动作链 → 一条相机路径 → 物理响应 → 保留约束。
   - 明确首帧/末帧状态（first frame: … / last frame: …），比方向词可靠。
   - 用时间节拍：`takes four steps, pauses, looks at…`（可加时间戳分段）。
3. **关键帧锚定（最有效）**：先出每镜首帧（可选尾帧）静帧并审核；问题在静帧阶段改，成本约是视频的 1/15–1/20。首尾帧对（FLF2V/FL2VA）能结构性消除方向歧义；关键帧宜≤3–4 张，过多会掉指令遵循。
   - 首尾帧约束：同身份、同光照色温、无极端透视跳变；两端「相关但不同」；描述中间过渡动作。
4. **运动控制**：能涂轨迹/参考姿态（DWPose/Depth/Canny）就用，文字动词最弱；提示词必须与轨迹方向一致，否则撕裂。
5. **手/道具正面描述**：`hands keep five fingers, stay in firm contact with the knife; blade moves downward slowly, cut surface clean`。能先修好首帧手部就用 I2V。
6. **缩短镜头 + 首尾留静**：4–8s；首尾各留约 0.5s 静止便于对位；接缝放场景切换/换气/视线转开，不要放句中和大幅动作中段。
7. **道具状态台账**：逐镜登记道具状态（完整/切块/成品），防止「回退」。
8. **失败上限**：同一镜失败 3 次 → 简化镜头契约（减动作/换机位/拆两条）或换素材。整体重生成预算 ≤ 段数 ~10%。

---

## 4. 长视频通病（速查）

| 症状 | 首先怀疑 | 首选修复 |
|---|---|---|
| 帧间闪烁/纹理抖动 | 运动过强、prompt 太杂、源图软、seed 随机、CFG 高 | 缩短简化、固定 seed、降 CFG、LTX 提 `stg_scale`、deflicker（`tmix` 3–5 帧） |
| 脸/衣服慢慢变 | 长 clip 漂移、缺参考、只用末帧链 | 双锚定 + 重锚定、FLF2V 锁脸、LoRA、缩短链、R2V |
| 第 N 段后整体崩 | 误差累积 | 每 2–3 段重锚定、从最新结果续、参数统一 |
| 接缝跳/背景变 | 重叠不足、分辨率/帧率不一致、参数不一致、末帧模糊 | 加大 overlap、统一尺寸帧率参数、裁重绘重叠、0.3–0.5s 叠化 |
| 声音越后越偏 | VFR/帧率不一致、变速 | 统一 CFR（`-fps_mode cfr -r <fps>`）、`aresample=async=1` |
| 剪辑点音频卡顿 | 两段都有瞬态、无交叉淡化 | 等功率交叉淡化 + 重叠环境声 + 声音桥 |
| 补帧后鬼影/果冻 | 倍率过高、快动作/遮挡 | 降倍率、RIFE `ensemble=True`、GIMM-VFI、先超分后插帧 |
| 单段几秒坏 | — | LTX Retake / mask 局部重采样 / H3 锚点重绘 |

### 窗口/重叠参考
- H3：`context_length`/`context_overlap` 必须 `17n+5`（默认 124/39）；长片社区配方 141 帧/段、重叠 22 帧；单次窗口约 362 帧（24fps≈15s）。
- Wan 2.2：帧数 4n+1（81 帧≈5s@16fps）；overlap 1–2 起，推荐 16–20。
- LTX-2.5：`(F-1)%8==0`；续写前 17 帧为重绘交接区，应裁掉再拼。
- 拼接：删重复帧（clip N 尾帧 = clip N+1 首帧）、首尾各留 2 帧低运动「静默区」、色温 ±200K、接缝 0.3–0.5s 叠化。

### 音频
- 对话尽量留在同一段内；环境音/BGM 重叠并短时等功率交叉淡化。
- 音画同步：开头、中段、末段各查一处；以导出文件为准。
- 原生同步音画模型（H3/LTX-2.5）优先，减少后期对的口型。
- **⚠️ 音频 VAE 归一化常量（H3 本机实测致命坑）**：若把 ComfyUI 版 `minimax_h3_audio_vae_fp32.safetensors`
  手动适配给 tela，**不要**用 `latents_mean=zeros`/`latents_std=ones` 补缺失键——会解出满屏宽带嘶声
  （实测底噪 -24dBFS、LRA 0.6、~1500 过零/秒）。正确版自带非零 `latents_mean` 与 `latents_std≈1.6~2.8`
  （如附加模型包内的版本），直接替换为 active VAE 即可。修后底噪降到 -78dBFS、语音为 -30~-45dB 离散事件。
- **跨镜响度统一**：原生生成各镜响度可能差 10–20 LUFS（实测 -17/-36/-29 LUFS）。拼接前用 ffmpeg
  `loudnorm` two-pass 统一到 I=-16/LRA=11/TP=-1.5，并固定 `-ar 48000`（否则 loudnorm 自动重采样到
  96k/32k 混杂，concat 时 AAC 解码报错）；三段统一后落在 -14.7~-16.1 LUFS 内。

### 补帧/超分顺序
- **先超分后插帧**最稳；插帧是「润滑」不是「治愈」，修不了结构变形。
- 输出 fps 需随倍率同步；保留原音轨用重封装。

---

## 5. 逐段 QA 检查点（每次生成后）

1. **规格**：分辨率/帧率/时长/丢段/黑帧/水印。
2. **闪烁**：帧间亮度差标准差 > 2.5 → 回炉（`qa_video.py` 可测）。
3. **卡帧**：连续帧差≈0（freeze）→ 检查。
4. **身份**：与参考母版比对（ArcFace ≥0.50）；不要与上一镜比。
5. **颜色**：逐镜 RGB 曲线/色温 ±200K；黑场电平一致。
6. **台词**（如有人声）：ASR 转写 + 拼音级相似度 ≥0.85，否则换 seed 重跑（≤3 次）。
7. **拼接**：1/4 速回放找接缝；全片帧差检查跳变。
8. **成片**：1/4 速 + 半速 + 静音各看一遍；只重做受影响镜头。

---

## 6. 推荐最小工作流（长片）

1. 角色设定图（4 视图）+ 道具/场景参考 → 编号入 `ip-lock.json`。
2. 冻结 style block + 负向词；选一个模型/参数表，全片固定。
3. 分镜拆成 one-beat 镜头（4–8s），写起态/终态/动作/相机/负向。
4. 先出每镜关键帧并审核（构图+身份在静帧阶段改）。
5. 逐镜生成：固定 seed/参数、逐字复刻角色块与 style block；参考密集镜头关 turbo 跑 20–25 步。
6. 衔接：连续动作用尾帧接力（偏移取帧+裁重复）；换机位用 FLF2V；每 2–3 段回母版重锚定。
7. 逐段 QA，超阈值局部返工/重生成；失败 3 次简化镜头。
8. 剪辑统一调色、等功率音频交叉淡化、CFR、超分→插帧。
9. 成片复检。

---

## 7. 跨镜逻辑连续性（Tela / ComfyUI 原生执行）

> 镜头之间的因果链、角色状态演进、道具状态台账、场景/光照变化 — 全部通过 manifest 声明式字段
> 驱动引擎原生能力实现，不写独立校验逻辑。

### 7.1 数据层：shot 连续性字段

每个 shot 在 manifest.json 中声明以下字段（见 `references/schemas.md` §1）：

| 字段 | 用途 |
|---|---|
| `prev_shot` | 前一个镜头 id → 引擎据此取上一镜末帧做续接参考 |
| `transition` | 衔接方式（cut/dissolve/fade/...）→ 映射到 edit.json 的 ffmpeg xfade |
| `scene` | 场景 id → 同场景镜头共享 ControlNet depth/pose 参考 |
| `time_of_day` | 光照时段 → 同场景内必须一致；变化时需 dissolve 或换场景 |
| `character_states` | 角色状态快照（emotion/pose/position/clothing）→ 防跨镜矛盾 |
| `prop_states` | 道具状态（intact→damaged→cut→broken→consumed）→ 单调递进 |

### 7.2 Tela 执行方案

**因果续接（prev_shot → 双锚定）**：
```bash
# 取上一镜末帧 + 原始角色参考 = 双锚定
tela render --quant dit=int8 --quant text=int8 --vram-budget 8gb \
  --ref renders/s001_lastframe.png --ref assets/refs/char_cat_front.png \
  --refmod char_cat_refmod.safetensors \
  --seed 42 --frames 81 --size 640x1120 \
  --prompt @prompt_s002.txt -o renders/s002.mp4
```

**尾帧接力（chain=true）**：
```bash
# --extend 给运动上下文，自动处理窗口重叠；但【不保证首帧接续】，见 §8 警告。
tela render --extend renders/s001.mp4:20 --seed 42 --frames 81 \
  --prompt @prompt_s002.txt -o renders/s002.mp4
```
> ⚠️ **实测纠正（2026-12-19）**：`--extend` 只提供运动 context，**不能保证第 0 帧 = 上一镜尾帧**。
> 若再叠加 `--ref <front.png>:match`，首帧会被正面参考图拉回「站姿/正面」模板，导致每镜都从同一个开头
> 重启（用户明确否决的「每镜同开头」缺陷）。需要**逐帧精确接续**时用 §8 的 `--first-frame` 方案。

**场景/光照锁定**：
- 同场景镜头用同一 `--controlnet depth` + `--control <scene_depth.png>` 锁定空间几何。
- `time_of_day` 变化 → 换场景或用 `--canvas` + `--denoise 0.3` 做光照过渡。

**角色状态演进**：
- `character_states.emotion` 变化 → 先出静帧关键帧（首帧含目标表情），再 I2V。
- `character_states.clothing` 变化 → 用 `--ref outfit_change.png --snapback on` 做换装。
- 道具状态 `intact→cut` → 首帧含完整道具、尾帧含切割后状态（FLF2V）。

### 7.3 ComfyUI 执行方案

**角色一致性（IP-Adapter / Reference-only）**：
```
[Load Image: char_sheet] → [IP-Adapter Apply] → [KSampler]
[Load Image: prev_lastframe] → [ReferenceOnly] → [KSampler]
```
- 节点：`ComfyUI_IPAdapter_plus` 的 `IPAdapterApply` + `IPAdapterCombineEmbeds`。
- 多角色：`IPAdapterCombineEmbeds` 合并多张参考图。
- 权重：角色 0.7–0.9，场景 0.3–0.5；总权重 <1.2 防冲突。

**场景空间一致性（ControlNet）**：
```
[Load Image: scene_depth] → [ControlNet Apply] → [KSampler]
```
- 节点：`comfyui_controlnet_aux` 提取 depth/pose + `ControlNetApplyAdvanced`。
- 同场景镜头共享同一 depth 参考图 → 空间几何不变。

**道具状态演进（关键帧先行 + I2V）**：
```
[Load Image: prop_intact] → [KSampler: 首帧] → [I2V / WanVideoWrapper]
```
- 先生成含目标道具状态的静帧关键帧，审核后再做 I2V 动画。
- 状态变化用 FLF2V（首尾帧对）：`[首帧: intact] + [尾帧: cut] → [FLF2VA]`。

**时间/光照过渡**：
- 同场景内 `time_of_day` 不变 → 直接用同一 ControlNet + 同一 seed 范围。
- 光照变化 → 用 `--denoise 0.3–0.5` 做 img2img 过渡，或拆场景用 dissolve。

### 7.4 状态台账规则

**道具单调递进**：
- 状态序列：`intact` → `damaged` → `cut` → `broken` → `consumed` → `destroyed`。
- 同一场景内道具状态只能前进，不能回退。
- 回退 = 新场景（重置状态）或 flashforward/flashback（用 transition 标记）。

**角色状态约束**：
- `clothing` 在同场景内不可变 → 变了 = 换场景或 costume transition（dissolve）。
- `emotion` 极端跳变（如 `calm` → `terrified`）在同场景内需中间镜头或 dissolve。
- `position` 变化需与 `transition` 一致：cut 允许跳切，dissolve 要求空间连续。

**场景/光照约束**：
- 同 `scene` + 同 `time_of_day` → 镜头间光照/色温/影子方向必须一致。
- `time_of_day` 变化 → 必须用 `dissolve`/`fade` 或换 `scene`。
- 场景切换 → `transition` 默认 `cut`；情绪段落用 `dissolve`。

### 7.5 衔接方式与 transition 映射

| transition | 引擎实现 | 适用场景 |
|---|---|---|
| `cut` | 直接拼接（edit.json 默认） | 同场景动作连续、对话切换 |
| `dissolve` | ffmpeg `xfade=transition=fade` | 时间流逝、光照变化、场景过渡 |
| `fade` | ffmpeg `xfade=transition=fade` + 黑场 | 章节结束、回忆开始 |
| `wipe` | ffmpeg `xfade=transition=wipe*` | 风格化转场 |
| `match` | 首尾帧构图匹配（FLF2V） | 动作匹配剪辑 |
| `smash` | 硬切 + 音频冲击 | 突然转折、闪回 |
| `jump` | 硬切 + 同机位微变 | 时间跳跃、重复强调 |

### 7.6 逐镜连续性工作流（推荐）

1. **登记场景/角色/道具** → `ip-lock.json`（kind=scene/character/prop）。
2. **分镜时声明连续性** → 每镜写 `prev_shot`、`transition`、`scene`、`time_of_day`、`character_states`、`prop_states`。
3. **先出关键帧** → 每镜首帧（可选尾帧）含目标角色状态 + 道具状态 + 场景光照。
4. **逐镜生成** → Tela 双锚定 / ComfyUI IP-Adapter + ControlNet；同场景共享 depth 参考。
5. **逐段 QA** → `qa_video.py` 检查闪烁/卡帧/接缝；`prompt_lint.py` 检查风格/锚点。
6. **剪辑装配** → `edit.json` 的 `transitions[]` 映射 shot 的 `transition` 字段；`edit_assemble.py` 生成 ffmpeg。
7. **成片复检** → 1/4 速回放找接缝；全片帧差检查跳变。

---

## 8. Tela 长视频逐镜接续 SOP（本机实测固化，2026-12-19）

> 来源：SOSO 缅因猫 3 镜测试（薮薮/中文对白/亲亲互动），解决的问题：背景嘶声 + 每镜从同一正面姿势重启。
> 这是 §7 在 **tela 0.5.23 + MiniMax H3 hybrid ckpt + 4step turbo LoRA** 上的可复制落地版。

### 8.1 三条铁律（踩坑换来）

1. **精确接续用 `--first-frame` + 完整参考集**：`--extend` 只给运动上下文，**不保证第 0 帧接续**。
   → 续接镜正确做法：取上一镜**末帧 PNG** 用 `--first-frame <tail.png>` 起手，**并同时传全部参考图**
   （角色正面 + 场景，即与冷启动镜相同的 `:match` ref 集）。
   → **关键（2026-12-19 修正）**：续接镜如果只给 `--first-frame` 而**不给/少给参考图**，身份会在 4-step
   生成中漂移——12 镜实测 s003–s005 猫从银灰缅因猫漂成虎斑猫，且 s005 抱起时出现重影/多分身。
   补齐全套 `:match` ref 后身份稳定、重影消失，且首帧仍与上一镜尾帧逐像素一致。
   → 所以「续接镜不传正面 ref」是**错**的（早期 3 镜测试中会拉回首帧，但那是因为同时用了 `--extend`；
   配合 `--first-frame` 时 ref 不会破坏首帧，反而是锁身份必需的）。首帧锁定由 `--first-frame` 负责，
   身份锁定由全套 ref 负责，两者互补。

2. **音频 VAE 必须用正确归一化常量**：见 §4 音频条；错常量 = 满屏嘶声，正确常量 = 干净离散人声/猫叫。

3. **拼接前统一响度**：见 §4 音频条；loudnorm two-pass + 固定 `-ar 48000`。

4. **冷启动镜的参考图数量要克制**：12 镜实测 s006 厨房 cold start 同时传「猫+人+场景」3 张 `:match` ref 时，
   人的米色开衫变半透明、能透出橱柜（参考特征互相竞争）。**去掉场景 ref、只留角色 ref（猫+人）后
   身体完全不透明**，场景由提示词文字描述即可正确生成。→ 冷启动优先只传角色 ref；场景靠 prompt 文字，
   除非需要严格锁场景几何才加场景 ref（加了就要留意透明/串味）。

5. **续接镜可能仍是旧产物**：改了基线后，已渲染的续接镜（如 s007）若没重渲，会保留旧缺陷（两只猫/半透明）。
   修基线后必须**重渲所有受影响镜**，不能只改脚本。12 镜实测 s007 在 s006 修好后仍显示两猫+透明开衫，
   因为它是基线修复前渲染的；重渲后正常。

6. **顽固的多主体/半透明要在提示词里正向硬约束**：仅靠 ref 有时压不住「两只猫」「身体透明」。
   实测有效写法（厨房 s007）：`EXACTLY ONE cat in the entire scene ... there is no second cat, no other animal
   anywhere` + `The woman stands in the foreground as a completely solid, fully opaque figure ... blocking the
   kitchen cabinets and tiles behind her; nothing shows through her body` + `Strong clear front-to-back depth:
   the woman fully in front, the cat behind on the counter, the cabinets farthest back, each layer solid and
   non-transparent` + 结尾 `Hard constraints: exactly one cat, no second cat, no duplicate animal, no duplicate
   person, no semi-transparent body, no see-through clothing, no ghosting, no morphing`。
   即：把「数量=1」和「前后遮挡层次 + 每层不透明」写成明确正向陈述，不要只依赖参考图。

### 8.2 快速配置（本机最快档）

```bash
CKPT=minimax_h3_hybrid_fl2va_ref2va_b25-49-int8.safetensors
LORA='minimax_h3_fl2v_turbo_4step_v1.2_768p_comfyui_bf16.safetensors:1.0:fold'
COMMON="--checkpoint $CKPT --lora $LORA --sampler euler --cfg 1.0 --shift 12/3 --steps 4 \
  --spark on --quant dit=int8 --quant text=int8 --vram-budget 23gb --ram-budget 40gb \
  --cuda-graph on --frames 121 --size 1280x704 --audio generate"
# 实测 ~13 s/输出秒，1280x704，5.17s/镜
```

### 8.3 镜头链脚本骨架

```bash
# s001 冷启动：只传角色 ref（猫+人），场景靠 prompt 文字描述（避免 3-ref 竞争导致人半透明，见 §8.1 铁律4）
tela render $COMMON --seed 201 \
  --ref "$ADIR\\soso_front.png:match" --ref "$ADIR\\owner_front.png:match" \
  --prompt @prompts/s001.txt -o "$RDIR\\s001.mp4"
# 取末帧（32 的倍数帧号，121 帧视频取 n=120）
ffmpeg -i renders/s001.mp4 -vf "select='eq(n\,120)'" -frames:v 1 _diag/s001_tail.png -y

# s002 续接：--first-frame 上一镜末帧 + 全套角色 ref（锁身份，防漂移/多分身）；扁平提示词
tela render $COMMON --seed 202 --first-frame "$BASE\\_diag\\s001_tail.png" \
  --ref "$ADIR\\soso_front.png:match" --ref "$ADIR\\owner_front.png:match" \
  --prompt @prompts/s002_flat.txt -o "$RDIR\\s002.mp4"
# 重复：取 s002 末帧 → --first-frame + 全套角色 ref → s003 …
```

> ⚠️ 续接镜**必须带全套角色 ref**。12 镜实测：s003–s005 只给 first-frame 不给 ref 时猫漂成虎斑、
> s005 抱起时出现重影；补回 cat+owner ref 后身份稳定、重影消失。first-frame 锁首帧、ref 锁身份，缺一不可。

**续接镜提示词（扁平式，不用六段式 subject_definitions）**：开头写
`Continuation from the previous shot: preserve the existing motion state and pose exactly, no new jump cut,
no repeated action.` 再写新动作；中文对白仍用 `(S1)` + `<d>[Chinese]…</d>`，猫叫写独立句
`Add a soft cheerful "meow".`。六段式的 `subject_definitions` 会在续接镜里重新「摆姿势」，是同开头的诱因之一。

### 8.4 响度统一 + 拼接（成片）

```bash
# pass1 测三镜 → 拿到 input_i/tp/lra/thresh/offset
ffmpeg -i shot.mp4 -af "loudnorm=I=-16:LRA=11:TP=-1.5:print_format=json" -f null -
# pass2 施加（实测值代入），固定 48kHz 立体声
ffmpeg -i shot.mp4 -af "loudnorm=I=-16:LRA=11:TP=-1.5:measured_I=<i>:measured_LRA=<lra>:measured_TP=<tp>:measured_thresh=<th>:offset=<off>:linear=true,aformat=sample_rates=48000:channel_layouts=stereo" \
  -c:v copy -c:a aac -b:a 192k -ar 48000 shot_norm.mp4 -y
# concat（48kHz 统一后 AAC 才不会解码报错）
printf "file '%s'\n" p1.mp4 p2.mp4 p3.mp4 > list.txt
ffmpeg -f concat -safe 0 -i list.txt -c:v libx264 -crf 18 -preset medium \
  -c:a aac -b:a 192k -ar 48000 -movflags +faststart FINAL.mp4 -y
```
验收：三段落在 -16±1.5 LUFS；全片 ebur128 无爆音；`ffmpeg -v error -i FINAL.mp4 -f null -` 无报错。

### 8.5 逐镜 QA 必查

- **接续**：上一镜末帧 vs 下一镜首帧并排（应逐像素一致）；不一致 = 误用了 `--extend`/正面 ref。
- **音频**：ebur128 的 I/LRA/peak + 100ms RMS 事件窗；满底噪/LRA<1 = VAE 归一化错误或纯 ambience。
- **重复动作**：并排关键帧看起手是否重复；每镜只写「承接态 + 一个新动作」，起手动作全片只出现一次。
