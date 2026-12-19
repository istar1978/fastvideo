# 质量门（Quality Gates）

每个阶段出口都要过对应的门。失败就回到该阶段，不要带着问题往下走。
量化阈值来自社区实测（见 `long-video-playbook.md`），换模型/素材需复测。

## A. 计划/生成前（代码可校验）

| ID | 阶段 | 检查 | 工具 / 失败处理 |
|---|---|---|---|
| Q1 | 00 拆解 | manifest 字段齐全、`project.py validate` 通过、商业标志正确 | `project.py validate`；补字段 |
| Q4 | 02/03 道具场景 | 道具/场景跨镜头一致，anchor 具体 | 写入 ip-lock 并 strict 复核 |
| Q6 | 04 分镜 | 镜头时长之和≈目标时长（±1 镜头）；单镜 4–8s | `prompt_lint.py` |
| Q7 | 04 分镜 | 镜头衔接无跳轴、情绪连贯 | 调整 shot 顺序 / recipe |
| Q8 | 05 风格 | 全片 `style_id` 唯一且一致 | `project.py update-style` 全局同步 |
| Q19 | 04/05 | **每个 shot 逐字含 `style.json.prompt_suffix` 与各 ip_ref `anchor_phrase`**；一镜一拍；风格块/负向齐全 | `prompt_lint.py`；补字面块 |
| Q20 | 03/04 | 续接链 `chain` 连续 ≤2（硬上限 3）；超限标 `reanchor` | `prompt_lint.py` |
| Q21 | 04 | 关键帧先行：首帧/尾帧已出并审核（长片） | shot card `keyframes` 字段 |

## B. 生成中/逐段（每次生成后）

| ID | 阶段 | 检查 | 阈值 / 失败处理 |
|---|---|---|---|
| Q2 | 01/03 角色 | 跨镜头身份一致（**对母版**打分） | ArcFace ≥0.50 同一人 / <0.30 换人 → 补参考 sheet/重锚定/重生成 |
| Q3 | 01 角色 | 多视角（正/侧/背）一致 | turnaround sheet + 同一 ref |
| Q5 | 02 场景 | 反打与主视角空间关系自洽 | depth/线稿 controlnet 锁结构 |
| Q9 | 05 风格 | 肤色/色彩自然，不同镜头像同一部片 | 收紧 prompt_suffix，统一 LUT；线宽变化>20%/发色差>15 判漂移 |
| Q13 | 07/生成 | **闪烁**：帧间亮度差标准差 | >2.5 → 回炉（缩短/降CFG/固定seed/deflicker）；`qa_video.py` |
| Q22 | 生成 | **卡帧/黑帧** | `qa_video.py` 检测 freeze/black → 重生成该段 |
| Q23 | 生成/拼接 | **接缝**：段间跳变、重复帧、色温 | `qa_video.py --seam-warn`；裁重叠帧/0.3–0.5s 叠化/±200K |
| Q24 | 06 剪辑 | 对白逐字对齐（ASR 拼音相似度 ≥0.85，连续 3 次失败降级记录） | 重跑/对白锁定 `--audio file:start-end` |
| Q10 | 06 剪辑 | 口型匹配 | 用 `--audio <file>:start-end` 对白锁定 |
| Q11 | 06 剪辑 | 响度达目标（默认 -14 LUFS） | `loudnorm` 重跑 |
| Q12 | 06 剪辑 | 音画同步，无漂移（统一 CFR，开头/中段/末段各查一处） | `-fps_mode cfr -r <fps>`、`aresample=async=1` |
| Q14 | 07 超分 | 分辨率与细节达标，无身份漂移 | 调 tile/quant，避免创造性重绘 |
| Q15 | 07 超分 | 音轨与 fps 保留 | standalone `--upscaler` 或重封装；先超分后插帧 |
| Q16 | 08 探测 | 环境判定准确（GPU/CUDA/组件） | `tela doctor`、`--refresh` |
| Q17 | 08 选型 | 许可门控生效 | 检查 `license_ok` 与 warnings |
| Q18 | 08 部署 | 部署后组件可用、skill 可被 Claude 触发 | `tela doctor`、`/object_info`、eval 提示词 |

## C. 逐段 QA 流程（推荐）
1. 生成每段后自动跑：`python3 {baseDir}/scripts/qa_video.py --input <clip> --json`
   → 输出闪烁分数、最大帧差、freeze 段、黑帧、建议。
2. 计算身份分（人工或 ArcFace 脚本）对母版，不对上一镜。
3. 超阈值：**局部返工只重做该段**；同一镜失败 3 次 → 简化镜头契约（减动作/换机位/拆两条）。
4. 单次重生成预算 ≤ 总段数 ~10%；超了先查系统性原因（素材/提示词/参数不一致）。
5. 全片成片复检：1/4 速、半速、静音各看一遍；查导出文件而非时间线预览。

## 通用原则
- **先修生成，再超分**：超分不修瑕疵；插帧不修结构变形。
- **dry-run 先行**：会改系统/下载/覆盖的命令先 `--dry-run` 或 recommend 档。
- **provenance 必录**：model/seed/prompt hash/ref hash/实际参数。
- **诚实报告**：无 GPU 就说无 GPU；无凭据就没部署；不要因为渲染成功就宣布合格。
- **只变一处**：每次重跑只改一个变量（seed/参考/提示词/参数），否则无法归因。
