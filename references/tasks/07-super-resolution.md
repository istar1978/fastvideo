# 07 · 视频超分处理（Super-Resolution）

## Trigger
「超分 / 放大 / 4K / 修闪烁 / 画质增强 / upscale」。

## Input
待处理的视频/图片、目标倍率或分辨率、显存预算、是否商业用途、片段来源（H3?）。

## Steps
1. 判断来源与目标，按下表选模型（完整事实见 `model-catalog.md`）：

| 情况 | 首选 | 命令/节点 |
|---|---|---|
| MiniMax H3 生成片段闪烁 | **RelayVSR** | `tela render -i clip.mp4 --upscaler relayvsr -o clip_2x.mp4` |
| 通用视频超分，显存充足 | **SeedVR2 7B** | `tela render -i clip.mp4 --upscaler seedvr2-7b -o sr.mp4`（或 ComfyUI seedvr2.json） |
| 显存仅 8GB | **SeedVR2 3B Int8 / ReCaVSR** | `--upscaler seedvr2` 或 ComfyUI ReCaVSR（1 步 4×） |
| 影视级 4K/8K 精修 | **LTX-2.5 Tiled Fusion** | `LTX-2.5_V2V_TiledFusion_Native_4K_8K.json` |
| 许可安全（MIT） | **Kandinsky Video SR 2.0** | `ComfyUI-KandinskySR` |
| 静图 4–16MP | Ostris Image VAE / H3-Image | `tela render ... --size 16.82mp` |

2. 守住超分边界：**先修伪影再放大**，超分不会修掉生成瑕疵；闪烁靠 RelayVSR 而非盲放大。
3. 低显存：`--vram-budget`、`blocks_to_swap`（SeedVR2 3B 用 16–24）、tiled VAE 512–1024px。
4. 保音轨/FPS：Tela standalone `--upscaler` 默认保留；ComfyUI SeedVR2 模板用原 fps + audio 重封装。
5. 颜色：SeedVR2 用 `lab` 颜色匹配；BF16 信息丢失时用 `:quant=bf16` 显式指定。
6. **补帧与去闪的边界**：
   - 插帧（RIFE/FILM/GIMM-VFI）是「润滑」不是「治愈」，修不了结构变形（多指/变形）；只平滑卡顿。
   - 顺序：**先超分后插帧**最稳（反过来逐帧超分会重新引入闪烁）；输出 fps 随倍率同步，保留原音轨用重封装。
   - RIFE 高频细线（发丝/衣摆）易伪影 → 开 `ensemble=True` 或降倍率；顽固闪烁可串联两次 2x 而非一次 4x。
   - 残余亮度闪烁用 deflicker（ffmpeg `tmix` 3–5 帧，强度 0.3–0.5）；**结构变形/换脸不能用滤波修**，回退重生成。
7. **长视频重生成**：单段坏几秒用 LTX Retake / mask 局部重采样 / H3 锚点重绘，不要整条重生成。

## Engine / flags
- Tela：`--upscaler relayvsr|relayvsr-x4|seedvr2|seedvr2-7b|<path>[:x2][:quant=bf16][:tile=...]`、
  `--latent-upscaler <file>:x2`。
- ComfyUI：`ComfyUI-SeedVR2_VideoUpscaler`、ReCaVSR、KandinskySR、LTXVideo Tiled Fusion。

## Output
超分后的 mp4/png（保留音频与 fps）、provenance 记录。

## Consistency rule
超分不得改变镜头时序与音画同步；输出文件名带 `_2x` / `_4k` 后缀，避免覆盖原片。

## Quality gate
见 `qa.md` Q13（闪烁/伪影）、Q14（分辨率与细节）、Q15（音轨完整）。并排看 before/after，确认无创造性重绘导致的身份漂移。
