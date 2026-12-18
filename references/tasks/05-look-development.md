# 05 · 影片风格管理（Look Development）

## Trigger
「电影感 / 调色 / 质感 / 统一风格 / 王家卫那种 / 霓虹雨夜」。

## Input
风格参考（文字/图片）、品牌色调、镜头语言偏好。

## Steps
1. 建立唯一 `style_id`（全片共用，不要每镜头换）：
   ```bash
   python3 {baseDir}/scripts/project.py update-style --dir <project> \
     --id style_001 --name "霓虹雨夜" \
     --suffix "neon-lit rainy night, teal and magenta practicals, 35mm anamorphic, shallow DOF" \
     --negative "flat lighting, daylight, oversaturated skin" --controlnet depth
   ```
   该命令会把 `style_id` 同步到 manifest 与所有 shot。
2. 把风格写成三件事并各司其职：
   - **prompt 后缀**：语义风格（光线/镜头/氛围）——写进 `style.json.prompt_suffix`
   - **controlnet/参考图**：结构/构图约束（depth/pose/lineart）——`controlnet` + `ref_images`
   - **LUT/调色**：后期色彩——`lut` 字段，由 `edit_assemble.py` 在合成阶段套用
3. 风格参考图放 `assets/style/`，记入 `style.json.ref_images`。
4. 生成时把 `prompt_suffix` 拼到每个 shot prompt 末尾；避免把色彩后期写进生成 prompt（会打架）。
5. 人可读决策记入 `style-bible.md`。

## Engine / flags
- Tela：`--controlnet <file:...>` + `--control <guide>`、`--ref <style_ref>`、`--lora <style_lora:fold>`。
- ComfyUI：ControlNet 节点（comfyui_controlnet_aux 预处理）、参考图、风格 LoRA。
- 后期：ffmpeg `lut3d` filter（`edit_assemble.py` 读 `style.json.lut`）。

## Output
`style.json`、`style-bible.md`、风格参考图、LUT 文件。

## Consistency rule
**单一 style_id**：manifest.style_id == 每个 shot.style_id == style.json.id；`project.py validate` 强制检查。

## Quality gate
见 `qa.md` Q8（风格一致）、Q9（色彩/肤色）。不同镜头并排看应像同一部片子。
