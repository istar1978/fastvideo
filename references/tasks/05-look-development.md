# 05 · 影片风格管理（Look Development）

## Trigger
「电影感 / 调色 / 质感 / 统一风格 / 王家卫那种 / 霓虹雨夜 / 风格漂移 / 写实变漫画」。

## Input
风格参考（文字/图片）、品牌色调、镜头语言偏好。

## Steps
1. 建立唯一 `style_id`（全片共用，不要每镜头换）并写入**冻结 style block**：
   ```bash
   python3 {baseDir}/scripts/project.py update-style --dir <project> \
     --id style_001 --name "霓虹雨夜" \
     --suffix "neon-lit rainy night, teal and magenta practicals, 35mm anamorphic, shallow DOF" \
     --negative "flat lighting, daylight, oversaturated skin" --controlnet depth
   ```
   该命令会把 `style_id` 同步到 manifest 与所有 shot。
2. **冻结风格块（最重要）**：`prompt_suffix` 要写得像「片场参数」而不是形容词：
   - 写实：焦距/对比/阴影色相/颗粒量（如 `35mm film, 5600K tungsten, natural grain, shallow DOF`）
   - 动画：介质具体化（如 `cel shading, clean line art, flat color tones, hand-painted background`）
   - **禁止模糊词**（`cinematic / high quality / detailed`），改具体；**逐字**拼到每镜，不改词序。
3. **两套负向词分开写**（各 ≤5 词，合起来别堆长列表）：
   - 风格锁 `style_lock_negative`：写实目标 → `anime, cartoon, illustration, cel shading`；
     动画目标 → `photorealistic, real person, photograph, 3D render`
   - 缺陷锁 `negative`：`extra fingers, mutated hands, morphing, flickering, watermark`
   ```bash
   python3 {baseDir}/scripts/project.py update-style --dir <project> --style-lock-negative "anime, cartoon, illustration, cel shading"
   ```
4. **TEXT WINS 原则**：参考图只提供身份（脸/发/衣/道具），**不定义渲染介质与调色**；
   照片参考配动画目标时，只取脸和衣服，风格块用文字写死。参考图会拉扯风格。
5. **首帧是最强风格锚**：先出风格正确的静帧关键帧，再 I2V/首尾帧；不要直接文生视频搏风格。
6. **风格/角色 LoRA 权重**：角色 LoRA 0.7–1.0、风格 LoRA dim 8–16 防过拟合；总权重 <1.8，
   冲突时次要降到 0.6–0.7。参考密集镜头别用 4 步 turbo（参考生效弱），改 20–25 步。
7. **全片同模型**：换模型只能放在场景切点；全片统一调色（LUT/直方图）放到剪辑后期统一做。
8. 风格参考图放 `assets/style/`，记入 `style.json.ref_images`；决策记入 `style-bible.md`。

## Engine / flags
- Tela：`--controlnet <file:...>` + `--control <guide>`、`--ref <style_ref>`、`--lora <style_lora:fold>`。
- ComfyUI：ControlNet 节点（comfyui_controlnet_aux 预处理）、参考图、风格 LoRA。
- 后期：ffmpeg `lut3d` filter（`edit_assemble.py` 读 `style.json.lut`）。

## Output
`style.json`、`style-bible.md`、风格参考图、LUT 文件。

## Consistency rule
**单一 style_id**：manifest.style_id == 每个 shot.style_id == style.json.id；`project.py validate` 强制检查。
`prompt_lint.py` 检查每个 shot 是否逐字包含 `style.json.prompt_suffix`。

## Quality gate
见 `qa.md` Q8（风格一致）、Q9（色彩/肤色）。不同镜头并排看应像同一部片子；
线宽变化 >20% 或发色 hex 差 >15 视为漂移（`qa_video.py` 辅助测亮度/闪烁）。
