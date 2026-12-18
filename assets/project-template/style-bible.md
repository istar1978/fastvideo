# Style Bible — {style_name} (`{style_id}`)

本文件是风格决策的人类可读记录；机器可读部分在 `style.json`。**全片所有镜头引用同一个 `style_id`。**

## 一句话风格
> 例：湿漉漉的霓虹雨夜，青品补光，浅景深，35mm 变形宽银幕。

## Prompt 后缀（所有镜头统一拼接）
```
{prompt_suffix}
```

## Negative（全局避让）
```
{negative}
```

## 机位 / 镜头感
- 焦段：
- 机位高度与角度：
- 运镜：
- 景别序列：

## 光线
- 主光 / 辅光 / 轮廓光：
- 色温与Practical：
- 硬光还是柔光：

## 色彩与 LUT
- 色板：
- LUT 文件（`lut` 字段）：
- 肤色保护：
- 对比 / 黑位 / 高光：

## 参考图（ref_images）
| 路径 | 用途 |
|---|---|
|  |  |

## ControlNet / 结构控制
- `controlnet`：
- 深度 / 姿态 / 边缘的取舍：

## 一致性校验
- [ ] `style.json` 的 `id` 与 manifest 的 `style_id` 一致
- [ ] 每个 shot 的 `style_id` 一致
- [ ] `project.py validate` 通过
