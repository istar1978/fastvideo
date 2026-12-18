# 03 · IP 资源管理（IP Asset Management）

## Trigger
「保持同一 IP / 别换脸 / 一致性检查 / 角色别变形」。

## Input
项目目录（manifest.json + ip-lock.json）。

## Steps
1. 机器检查：
   ```bash
   python3 {baseDir}/scripts/ip_consistency.py --dir <project>
   # 强制镜头 prompt 逐字包含 anchor：
   python3 {baseDir}/scripts/ip_consistency.py --dir <project> --strict-anchor
   ```
2. 检查覆盖：
   - 每个 `shot.ip_refs` 在 ip-lock 中有对应条目
   - `anchor_phrase` 非空、seed 为整数、kind 合法
   - ref_files 路径存在性（缺失记 warning，不阻断规划）
   - 未被任何镜头使用的资产（warning）
3. 生成前拦截：若某镜头引用了未登记资产，**不得生成**；先 `project.py add-asset` 补齐。
4. 生成后对比：用校验脚本或人工对照关键帧与设定图；漂移时固定 seed+lora 并补参考图后重生成。
5. 所有生成写入 `data/provenance.jsonl`（model/seed/prompt hash/ref hash），便于追溯。

## Engine / flags
本阶段不生成，纯校验；与 01/02/04 配合。

## Output
通过/不通过报告（含 error 与 warning 列表）、provenance 记录。

## Consistency rule
**IP 先行**：ip-lock 是唯一身份事实源。不允许在 prompt 里临时改 anchor 来「碰运气」，
要改就改 ip-lock 并重新校验全部相关镜头。

## Quality gate
`ip_consistency.py` 退出码 0；strict 模式下 anchor 全部命中；无 orphan 资产。见 `qa.md` Q2/Q4。
