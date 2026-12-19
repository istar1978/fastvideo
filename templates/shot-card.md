# Shot Card — {id}

- **时长 / 帧数**：{duration_sec}s / {frames}（帧数取 4n+1）
- **ip_refs**：`{ip_refs}`　（每个必须在 ip-lock.json 中登记）
- **style_id**：`{style_id}`　（全片唯一）
- **recipe**：{establishing / dialogue / reveal / action / reaction / transition / product / talking-head}
- **engine**：{tela | comfyui | ffmpeg}
- **action**：{单一动作节拍}
- **start_state**：{入口状态} → **end_state**：{出口状态}
- **chain / reanchor**：{false / false}（chain 连续 ≤2 段，超限 reanchor）
- **prev_shot**：{s000 / null}　**transition**：{cut / dissolve / fade}
- **scene**：{scene_id}　**time_of_day**：{afternoon / night / ...}
- **character_states**：{ char_id: { emotion, pose, position } }
- **prop_states**：{ prop_id: state }
- **negative**：{extra fingers, morphing, flickering}

## Prompt（英文，逐行按切点；角色块最前，风格块逐字拼接）
```
{prompt}
```

## 风格后缀（自动拼接，勿手改）
```
{style_prompt_suffix}
```

## 台词 / 对白
```
<d>{dialogue}</d>
```

## 参考与控制
| 类型 | 路径 | 参数 |
|---|---|---|
| ref |  |  |
| controlnet |  |  |
| lora |  |  |

## 生成命令（由 tela_run.py / comfy_run.py 构造）
```bash
{command}
```

## 出口检查
- [ ] prompt 含所有 ip_refs 的 anchor_phrase
- [ ] `ip_consistency.py --strict-anchor` 通过
- [ ] 输出写 provenance
