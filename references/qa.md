# 质量门（Quality Gates）

每个阶段出口都要过对应的门。失败就回到该阶段，不要带着问题往下走。

| ID | 阶段 | 检查 | 失败处理 |
|---|---|---|---|
| Q1 | 00 拆解 | manifest 字段齐全、`project.py validate` 通过、商业标志正确 | 补齐必填字段 |
| Q2 | 01/03 角色 | 跨镜头身份一致（脸/标志特征） | 固定 seed+lora，补参考图，重生成 |
| Q3 | 01 角色 | 多视角（正/侧/背）一致 | 用 turnaround sheet 与同一 ref |
| Q4 | 02/03 道具场景 | 道具/场景跨镜头一致，anchor 具体 | 写入 ip-lock 并 strict 复核 |
| Q5 | 02 场景 | 反打与主视角空间关系自洽 | 用深度/线稿 controlnet 锁结构 |
| Q6 | 04 分镜 | 镜头时长之和≈目标时长（±1 镜头） | 调整 beat 或 duration_sec |
| Q7 | 04 分镜 | 镜头衔接无跳轴、情绪连贯 | 调整 shot 顺序 / recipe |
| Q8 | 05 风格 | 全片 `style_id` 唯一且一致 | `project.py update-style` 全局同步 |
| Q9 | 05 风格 | 肤色/色彩自然，不同镜头像同一部片 | 收紧 prompt_suffix，统一 LUT |
| Q10 | 06 剪辑 | 对白逐字对齐、口型匹配 | 用 `--audio <file>:start-end` 对白锁定 |
| Q11 | 06 剪辑 | 响度达目标（默认 -14 LUFS） | `loudnorm` 重跑 |
| Q12 | 06 剪辑 | 音画同步，无漂移 | 检查 fps 一致、重封装 |
| Q13 | 07 超分 | 无闪烁/伪影放大 | H3 片段改用 RelayVSR |
| Q14 | 07 超分 | 分辨率与细节达标，无身份漂移 | 调 tile/quant，避免创造性重绘 |
| Q15 | 07 超分 | 音轨与 fps 保留 | 用 Tela standalone 或重封装音轨 |
| Q16 | 08 探测 | 环境判定准确（GPU/CUDA/组件） | `tela doctor`、重跑 `--refresh` |
| Q17 | 08 选型 | 许可门控生效（非商用不用于商用） | 检查 `license_ok` 与 warnings |
| Q18 | 08 部署 | 部署后组件可用、skill 可被 Claude 触发 | `tela doctor`、`/object_info`、eval 提示词 |

## 通用原则
- **先修生成，再超分**：超分不修瑕疵。
- **dry-run 先行**：任何会改系统/下载/覆盖的命令先 `--dry-run` 或 recommend 档。
- **provenance 必录**：每次生成写 model/seed/prompt hash/ref hash，才能复现与回滚。
- **诚实报告**：无 GPU 就说无 GPU；无凭据就没部署。
