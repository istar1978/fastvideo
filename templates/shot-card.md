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
- **time_beats**：{0:00–… | <承接态，只写一个动作>；起手只在全片第一镜出现}
- **hard_constraints**：{no outfit changes, no character duplication, no morphing, no text or UI}（结尾名词短语块）

## Prompt（英文，逐行按切点；角色块最前，风格块逐字拼接）
```
{prompt}
```

## 风格后缀（自动拼接，勿手改）
```
{style_prompt_suffix}
```

## 台词 / 对白 / 音效
```
# 一般叙事：明文引号 + 说话人（见 minimax-h3-prompt-techniques.md §3A）
{CHAR_ID}: "{spoken line}"
{CHAR_ID} says in {tone/performance direction}, "{spoken line}"

# 需要卡点/精确时间窗时另加（不要和明文引号写在同一句叠加）
<d>[Chinese] {spoken line}</d>

# 猫叫/音效：独立祈使句，不要只塞进 soundscape 罗列
Add a soft cheerful "meow."
{device}: "{sfx line}"
```
- **dialogue_style**：{语气/表演方向，如 deadpan sarcasm / played straight — zero irony}
- **sfx_cues**：{独立音效句列表；含对白与 cat meow 时逐条写}
- 对白/猫叫是否真出声：本机 `--audio generate` 后 ASR 转写复测；不过关转 `--dub` 后期配音。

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
