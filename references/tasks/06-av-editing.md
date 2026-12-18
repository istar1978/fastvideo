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

## Engine / flags
- Tela：`--dub video`、`--audio forced|generate|<path>[:start-end]`、`--extend`（续片）。
- ffmpeg：`concat`、`atrim/asetpts`、`volume`、`sidechaincompress`（ducking）、`subtitles`、`loudnorm`、`lut3d`。

## Output
`edit.json`、配音/配乐文件、字幕、成片 mp4。

## Consistency rule
时间线只认 `edit.json`；镜头片段路径来自 manifest 的 shot id；台词来自 shot card 的 `dialogue` 字段，逐字对齐。

## Quality gate
见 `qa.md` Q10（口型/对白对齐）、Q11（响度 -14 LUFS）、Q12（音画同步）。`--dry-run` 不改动任何文件。
