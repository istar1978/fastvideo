# 部署 runbook（192.168.1.19 / Claude 环境）

## 0. 当前已知状态（探测于 2026-12-18）

- `192.168.1.19:22` TCP 可达（ping 通、SSH 端口开放），**其余常用端口（80/443/8000/8188/8765/6006）均未开放**。
- 本机 `~/.ssh/known_hosts` 有该主机指纹，但 **ssh-agent 无可用密钥**，BatchMode 认证失败。
- 结论：**部署需要用户提供 SSH 用户名 + 认证方式（密钥路径或密码）**。无凭据时 skill 必须停在 recommend，
  明确索取凭据，绝不谎报部署成功。

## 1. 三档深度

| 档 | 命令 | 行为 |
|---|---|---|
| detect | `detect_env.py` | 只读探测，默认启动行为 |
| recommend（默认） | `select_models.py` / `deploy.py`（无 `--apply`） | 出计划 + 精确命令；零系统改动 |
| apply | `deploy.py --apply --confirm <token>` | 真正安装/注册；须显式确认 |

`--confirm` token = `sha256(plan JSON)[:12]`，由 `deploy.py` 在预检时打印，用户复制后回传。
多 GB 模型下载还需额外 `--download-models` 标志。

## 2. apply 七步（每步幂等、记录、有 rollback 说明）

1. **preflight** — 校验磁盘 ≥1.5× 计划体积；许可确认；SSH 认证（BatchMode）。任一项失败即中止并说明原因。
2. **transport** — `lib/remote.py` 用 `ssh -o BatchMode=yes`；无密钥则停在这里并索取凭据。**绝不硬编码/输出密码**。
3. **bootstrap** — 远端创建 `~/.claude/skills/av-studio`；确认 `ffmpeg`/`ffprobe`；按官方脚本装 Tela（若需要）；
   `mkdir -p $TELA_MODELS/{diffusion_models,text_encoders,vae,loras}`。
4. **models** — 默认只打印逐模型下载命令。加 `--download-models` 才执行 `huggingface-cli download`，
   断点续传 + sha256 校验，目标路径不存在才写，不覆盖已有文件。
5. **register** — 用 `scp -r` 把本 skill 复制到远端 `~/.claude/skills/av-studio`。
6. **verify** — 远端 `tela doctor`、`claude --version`、skill 文件存在、`python3 scripts/selftest.py`。
7. **rollback** — 写 `data/deploy-rollback.md`：装了什么、放在哪、如何删除。

## 3. 凭据处理

- 用户给密钥路径 → `--key-path <path>`；`IdentitiesOnly=yes`。
- 用户给密码 → 本 skill **不接收、不存储、不回显密码**；应指导用户先把公钥部署到远端 `authorized_keys`，
  再用密钥方式。这是安全底线。
- 任何探测都用 `BatchMode=yes` + `ConnectTimeout`，不会挂起等待输入。

## 4. 远端「Claude 环境」的含义

远端 `~/.claude/skills/` 是 Claude Code 加载 skill 的目录。注册成功 = 把整个 skill 目录复制过去，
使 `av-studio/SKILL.md` 位于 `~/.claude/skills/av-studio/SKILL.md`。
验证：远端执行 `claude` 后用 2–3 条 eval 提示词（`evals/evals.json`）确认触发。

## 5. 部署后实测建议

1. `tela doctor --json`（若装了 Tela）——确认 GPU/VRAM/CUDA/ffmpeg。
2. `python3 ~/.claude/skills/av-studio/scripts/selftest.py` ——27 项离线自检全过。
3. `python3 .../detect_env.py --refresh` ——确认远端确实识别到 GPU 与组件。
4. 在远端 Claude Code 会话里输入 eval 提示词，确认 skill 被加载并路由正确。
5. 真实生成一条 5 秒短片（需模型就位）后再判定「测试通过」。
