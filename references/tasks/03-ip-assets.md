# 03 · IP 资源管理（IP Asset Management）

## Trigger
「保持同一 IP / 别换脸 / 一致性检查 / 角色别变形 / 第 N 镜后崩了」。

## Input
项目目录（manifest.json + ip-lock.json + storyboard / shot cards）。

## Steps
1. 机器检查（三件套）：
   ```bash
   python3 {baseDir}/scripts/ip_consistency.py --dir <project>
   python3 {baseDir}/scripts/ip_consistency.py --dir <project> --strict-anchor
   python3 {baseDir}/scripts/prompt_lint.py --dir <project>      # 固定风格块/角色块/时长/动作/负向
   ```
2. 检查覆盖：
   - 每个 `shot.ip_refs` 在 ip-lock 中有条目；`anchor_phrase` 非空；seed 为整数；kind 合法
   - ref_files 路径存在（缺失记 warning）
   - 未被任何镜头使用的资产（warning）
3. **连续性台账（Continuity Ledger）**：每镜登记「入口状态 → 变化事件 → 出口状态」，字段至少：
   人物空间 / 持物与手部 / 造型 / 环境 / 摄影 / 声音。跨镜靠记录不靠记忆。
   - 硬连续（身份、空间方向、关键道具、动作因果、伤势阶段、台词事实）冲突 = P0 必须修。
   - 道具状态逐镜记录（完整/切块/成品），防回退。
4. **双锚定 + 重锚定**：
   - 续接（chain）时同时带「上一段末帧」+「原始角色参考」（不能只靠上一镜）。
   - 同一来源链最多连续 2 段（硬上限 3 段）；到上限 / 跨场景 / 发现漂移 → 回母版重新锚定。
   - 不要顺着一帧漂移的图继续改；从母版分支。
5. **衔接方式选择**：
   - 脸/声音跨镜延续 → R2V/Ref2VA；必须精确从上一镜结尾开始 → FL2VA（落地帧常冻结，续接前检测并绕开）。
   - 连续动作 → 尾帧接力：抽尾帧往前偏（别用字面最后一帧，末帧常糊/暗/冻结），删掉重复帧，
     同一序列只用一种衔接方式。
   - 能用 latent 续接就别解码成 MP4 再编码（像素往返掉细节/身份）。
6. **提示词纪律**：固定角色块逐字复制；只改动作/机位；不要中途改形容词/换底模/变分辨率帧数；
   负向词逐镜一致；写正面状态（H3 cfg=1 否定句会被当内容）。
7. **QA 对母版，不对上一镜**：逐镜小漂移会累积；ArcFace ≥0.50、CAM++ ≥0.70（声音）。
8. **重生成预算**：单次迭代重生成段数 ≤ 总段数 ~10%；同一镜失败 3 次 → 先停下查系统性原因（素材/提示词）。
9. 每次生成追加 `data/provenance.jsonl`（model/seed/prompt hash/ref hash/实际参数）。

## Engine / flags
本阶段不生成，纯校验 + 台账 + 锚定策略；与 01/02/04/06 配合。

## Output
通过/不通过报告（error/warning 列表）、continuity 台账、provenance 记录。

## Consistency rule
**IP 先行**：ip-lock 是唯一身份事实源；不允许在 prompt 里临时改 anchor「碰运气」。
改就改 ip-lock 并重新校验全部相关镜头。

## Quality gate
`ip_consistency.py` 退出码 0；strict 模式 anchor 全部命中；`prompt_lint.py` 0 error；无 orphan 资产。
见 `qa.md` Q2/Q4/Q19。
