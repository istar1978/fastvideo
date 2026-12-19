# Storyboard — {project_id}

> Beat sheet + shot cards。机器可读部分在 `manifest.json` 的 `shots[]` 与 `shot-list.csv`。

## Beat sheet
| # | 时长 | 谁/在哪/做什么 | 情绪/信息 | 对应镜头 | 场景 | 衔接 |
|---|---|---|---|---|---|---|
| 1 |  |  |  | s001 |  | cut |

## 镜头总览
- 总时长：{duration_sec}s　目标：{resolution} @ {fps}fps
- 风格：`{style_id}` — {style_name}
- IP 资产：{ip_refs}

## Shot cards
（每张卡用 `templates/shot-card.md`，按 Picture 顺序排列）

### s001 — {标题}
- 时长 / 帧数：{duration_sec}s / {frames}
- ip_refs：`{...}`
- recipe：{establishing/dialogue/reveal/...}
- engine：{tela|comfyui}
- prev_shot：{s000|null}　transition：{cut/dissolve/fade}
- scene：{scene_id}　time_of_day：{afternoon/night/...}
- character_states：{ char_id: { emotion, pose, position } }
- prop_states：{ prop_id: state }
- prompt：
  ```
  {prompt}  ← 末尾拼接 style.json.prompt_suffix
  ```
- 台词：`<d>...</d>`
- 参考图 / controlnet：

## 出口检查
- [ ] `python3 scripts/project.py validate --dir <project>` 通过
- [ ] `python3 scripts/ip_consistency.py --dir <project> --strict-anchor` 通过
- [ ] 镜头时长之和 ≈ 目标时长
