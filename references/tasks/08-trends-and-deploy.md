# 08 · 热点获取与部署（Trends & Deploy）

## Trigger
「检测设备 / 能跑什么 / 部署到某机器 / 最新模型 / 社区热点 / 有什么新工具」。

## Input
目标主机（默认 192.168.1.19）、是否需要真正安装、是否商用、关注的工具/平台。

## Steps

### A. 环境探测（每次先做）
```bash
python3 {baseDir}/scripts/detect_env.py --cached     # 或 --refresh
```
读 `data/env.json`。无 GPU 就明确说「只能规划/剪辑/热点，不能本地生成」。

### B. 选型建议（零系统改动，默认档）
```bash
python3 {baseDir}/scripts/select_models.py [--manifest <project>/manifest.json] \
  [--commercial] [--tasks t2v,upscale] [--target local|remote]
```
产出 `data/deploy-plan.json`：逐任务模型/量化/体积/许可警告 + 磁盘可行性。
**这一步不下载、不 SSH 写、不改系统。**

### C. 热点获取（本地做，远端很可能无外网）
- 一次性「现在流行什么」：用原生 `WebSearch`/`WebFetch`，带 `freshness`（d/m）对
  `references/trends.md` 里的源注册表查询，综合成摘要。
- 可复现摘要：
  ```bash
  python3 {baseDir}/scripts/trend_fetch.py --refresh
  ```
  产出 `data/trends-cache.json`（TTL 72h），并用 `lib/models.py` 做 VRAM/许可缺口分析
  （「新模型要 40GB，你只有 24GB → 跳过」）。
- **热点仅作建议**：不因摘要替换进行中项目已 pin 的模型，除非用户同意。

### D. 部署（需显式确认 + 凭据）
三档：detect / recommend（默认）/ apply。
```bash
python3 {baseDir}/scripts/deploy.py --plan data/deploy-plan.json    # 只预检 + 打印命令
python3 {baseDir}/scripts/deploy.py --plan data/deploy-plan.json \
  --apply --confirm <token> --remote-user <user>                     # 真正部署
```
apply 七步：preflight → transport → bootstrap → models → register → verify → rollback 说明。
每一步幂等并记录；断点续传 + sha256；不覆盖已有模型。
**无 SSH 凭据时停在 transport，明确索取凭据，绝不谎报成功。** 详见 `references/deployment.md`。

## Engine / flags
`detect_env.py` / `select_models.py` / `trend_fetch.py` / `deploy.py` / `lib/remote.py`。

## Output
`env.json`、`deploy-plan.json`、`trends-cache.json`、远端 `~/.claude/skills/av-studio`（apply 后）。

## Consistency rule
部署计划与实际安装一一对应；安装后 `tela doctor` / ComfyUI `/object_info` 验证；写 rollback 说明。

## Quality gate
见 `qa.md` Q16（环境判定准确）、Q17（许可门控）、Q18（部署后可用）。
