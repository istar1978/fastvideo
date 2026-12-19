# 06 · 音视频剪辑（A/V Editing）

## Trigger
「剪辑 / 拼视频 / 配音 / 配乐 / 字幕 / 响度 / 合成成片」。

## Input
`renders/` 下的镜头片段、`audio/` 下的旁白/音乐、字幕文件、manifest。

## Steps
1. 写 `edit.json`（EDL 风格时间线，schema 见 `schemas.md`）：
   - `video_tracks`: 每段 `{clip, in, out}`
   - `audio_tracks`: 每条音轨 `{clip, in, out, gain_db, role, duck_under_voice}`
   - `transitions`, `subtitles`, `loudness_target_lufs`, `output`
2. 配音（三选一）：
   - **Tela 无损配音**：`tela render -i clip.mp4 --dub video --audio voice.wav -o dubbed.mp4`
     （`-c:v copy`，跳过视频 VAE 解码；也支持对白锁定 `--audio voice.wav:0.4s-2.8s`）
   - **MMAudio**：给无对白片段生成音效（`ComfyUI-MMAudio`）
   - **TTS**：Fish Audio Drama 3 / 其他 TTS 生成旁白 wav
3. 配乐：ACE-Step 1.5（MIT，最宽松）或 MiniMax Music 3（<$20M，须署名）生成 BGM。
4. 装配（确定性，无需 GPU）：
   ```bash
   python3 {baseDir}/scripts/edit_assemble.py --project <project> --dry-run
   python3 {baseDir}/scripts/edit_assemble.py --project <project>
   ```
   内部用 ffmpeg 生成 filter_complex：concat、音量、ducking、字幕烧录、`loudnorm` 归一化到目标 LUFS、
   套用 `style.json.lut`（若有）。
5. 输出 `<project>/<edit.output>`（默认 `output/final.mp4`）。
6. **长片拼接处理（关键）**：
   - 删重复帧：clip N 尾帧 = clip N+1 首帧时删一帧，避免停顿。
   - 裁重绘重叠（如 LTX 续写前 17 帧、H3 窗口重叠）后再拼；接缝放场景切换/换气/视线转开，别放句中和大幅动作中段。
   - 接缝 0.3–0.5s 叠化（比 1s 不明显）；首尾各留 2 帧低运动「静默区」。
   - 色温/黑场统一（逐镜 RGB 曲线，色温偏差 ±200K）；全片统一调色（同一 LUT）。
   - 运动模糊一致（真动作别一段糊一段清）。
7. **音频**：
   - 统一 CFR：`-fps_mode cfr -r <fps>`，音频 `aresample=async=1`（修渐进漂移，别靠挪音轨）。
   - 多段环境音/BGM 用**短时等功率交叉淡化** + 重叠房间声；别在两段都含强瞬态处硬切。
   - 声音桥：新场景环境音在画面切换前起，或上一段台词延续到新画面。
   - 对话尽量留同一段内；长内容按 <2 分钟分段处理。
   - 响度统一 `loudnorm` 到目标 LUFS（默认 -14）。
8. **成片复检**：1/4 速回放找接缝；半速 + 静音各看一遍；**检查导出后的文件**而非时间线预览。
   `qa_video.py --input <final> --seam-warn`。

## Engine / flags
- Tela：`--dub video`、`--audio forced|generate|<path>[:start-end]`、`--extend`（续片）。
- ffmpeg：`concat`、`atrim/asetpts`、`volume`、`sidechaincompress`（ducking）、`subtitles`、`loudnorm`、`lut3d`。

## Output
`edit.json`、配音/配乐文件、字幕、成片 mp4。

## Consistency rule
时间线只认 `edit.json`；镜头片段路径来自 manifest 的 shot id；台词来自 shot card 的 `dialogue` 字段，逐字对齐。

## Quality gate
见 `qa.md` Q10（口型/对白对齐）、Q11（响度 -14 LUFS）、Q12（音画同步）。`--dry-run` 不改动任何文件。
