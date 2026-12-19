# MiniMax H3 社区提示词技巧（awesome-minimax-h3）

> 社区实拍提示词提炼。来源：`github.com/ZeroLu/awesome-minimax-h3`（2026-08-12 归档的 8 个 X 案例，
> 其中 7 个有完整提示词，机器可读版在 `data/community-x-minimax-h3-cases.json`）。
> 这些是**提示词工程启发式**，不是引擎保证；任何"有效/无效"结论都要在本机用 `--audio generate` 复测。
> 遇到与 `SKILL.md` Golden rules 冲突时，以 Golden rules 为准；本文只补充措辞与结构层。

## 0. 证据强度与适用边界

- 案例是**单条 15s 以内**的社区展示，不是长片/跨镜一致性实测；长片连续性问题仍看 `long-video-playbook.md`。
- 对白/音效的"能生成"判断依据是社区展示视频，不是转写对齐报告；**不要当成已验证的 ASR 准确率**。
- 时间码、硬约束、引用槽是**措辞层技巧**，与引擎/模型无关，可直接套用；对白标签/音效是否真出声必须本机复测。

---

## 1. 九种可复用技巧（速查）

| # | 技巧 | 社区写法特征 | 解决什么 | 本 skill 落点 |
|---|---|---|---|---|
| 1 | 时间码分镜块 | `0:00–0:01 | Introduction`、`0:01–0:04 | A is for Apple` | 精确节拍、杜绝"每镜同一个开头" | §2、`04-storyboard.md` beat sheet |
| 2 | 明文引号对白 | `JOEY: "Could AI replace us?"`、`The narrator says: "…"` | 让"谁说什么"无歧义 | §3、`shot-card.md` dialogue |
| 3 | 显式音效句 | `Add a quiet and friendly "meow."`、`Synchronize each bounce with a soft musical note.` | 猫叫/音效漏生成 | §3、`shot-card.md` sfx_cues |
| 4 | 表演方向注释 | `played completely straight — zero irony`、`exhausted deadpan sarcasm` | 角色音色/语气漂移 | §7、`shot-card.md` dialogue_style |
| 5 | Hard constraints 块 | 结尾 `Hard constraints: - no outfit changes - no character duplication …` | 换脸/重复/变形 | §4、`negative` 内容锁 |
| 6 | `@ref` 引用槽 | `@[char ref]`、`@[audio ref]` 声明角色/节奏参考 | 一致性 + 卡点 | §5、tela `--ref` / `--audio` |
| 7 | 重复模式公式 | `LETTER → SOUND → OBJECT → PLAYFUL ACTION → OBJECT NAME` | 多镜结构统一但内容不重复 | §6、beat sheet 模板 |
| 8 | 单一连续镜头 | `(single continuous shot)`、`Lock-on:`、`staying glued to the motion` | 运镜语义、长镜头不散 | §7、`camera` 字段 |
| 9 | 结尾 Style 块 | `STYLE: Warm 90s sitcom aesthetic, steady handheld feel …` | 风格块位置与冻结一致 | §8、与 style suffix 对齐 |

---

## 2. 时间码分镜块（timecode beats）

社区把一条片拆成**带时间码的窄块**，每块只写一个动作 + 一句台词 + 一个音效：

```
0:00–0:01 | Introduction
A small smiling star mascot bounces into the center.
Display the text: "Let's learn!"

0:04–0:07 | B is for Ball
The apple rolls and leaves a curved red trail that loops into a "B".
The narrator says: "B. B says buh. B is for Ball."
Display "BALL"; highlight B in blue.
Synchronize each bounce with a soft musical note.
```

要点：
- **每块一个动词短语**，块与块之间靠"上一块的终态"衔接（苹果滚出轨迹 → 轨迹变 B），不是靠"重新开始"。
- 这与 Golden rule 13「一镜一拍」一致：把时间码块映射到 shot card，`start_state` = 上一块终态。
- **用户明确反馈过的坑**：所有镜头都从"从窗户下来"起手 = 每块都写了同一个初始动作。修正 = 每块的 `0:00–` 只写**承接态**，不重写母版起手；起手只在全片第一块出现一次。

---

## 3. 对白与猫叫/音效（关键差异，务必区分两套写法）

用户实测反馈：`saying <d>[Chinese] 大福，早上好</d>` + soundscape 没有明确出对白/猫叫。
社区案例用的是**另一套**写法。两套并存，不要混着写：

### A. H3 社区写法（明文引号 + 说话人 + 显式音效句）
```
JOEY: "Could AI replace us?"
Chandler slowly looks up. Pauses. Looks Joey dead in the eye.
CHANDLER: "Joey, AI cannot replace you. Nothing can replace you."

The cat stretches, blinks, and gives one gentle wave.
Add a quiet and friendly "meow."
```
- 台词用**明文引号**，前面挂说话人名；语气/动作写在引号外的句子里。
- 音效是**独立祈使句**：`Add a … sound.` / `Synchronize … with …` / `… quack.`，不要只塞进 `overall_soundscape` 的罗列。
- 这正好对上用户"没有对白和猫叫声"的诉求：把对白和猫叫各写成**看得见的动作句 + 独立音效句**。

### B. tela 原生写法（`<d>` 标签 + 时间窗锁定）
- tela 支持 `--audio generate` 与 `0.4s-2.8s` / `400ms-2800ms` 的**对白时间窗锁定**（见 `engines/tela.md`）。
- `<d>…</d>` 是 tela 的结构化台词标记；`<d>[Language] text</d>` 指定语言。
- 用途：需要**精确卡在某时间窗**的台词时用 B；需要"这段里有人说话/猫叫"的语义时用 A。

### 选择建议（写进 shot card）
1. 一般叙事对白、猫叫：**A 写法为主**（明文引号 + 说话人 + 独立音效句），最稳、最易读。
2. 需要卡点/对齐某秒：**再加** `<d>[Chinese] …</d>` 或 `--audio <start>-<end>` 时间窗。
3. 两者不要在同一句上叠加；同句只用一套。
4. **开放问题**：本机 `<d>` 标签是否真触发可懂语音尚未证实；若 A 写法复测仍无对白，转 `06-av-editing.md` 用 `--dub` 后期配音，缺陷归缺陷、音轨归音轨。

---

## 4. Hard constraints 块（结尾负向块）

社区把硬约束集中写在**提示词结尾**，用短横线列表（不是混在正文里的否定句）：

```
Hard constraints:
- exactly 5 environments
- no outfit changes
- no character duplication
- no morphing
- no text or UI
- no blurry unreadable frames
- maintain strict character consistency
```

- 这与 Golden rule 14「负向词分组各 ≤5」不冲突：这里是**内容/行为约束**（不换装、不重复、不变形），风格负向仍走 `style.json.negative`。
- H3 cfg=1 时否定句会被当内容喂进去（见 `long-video-playbook.md` §2 第 9 条），所以优先写**正面状态**；Hard constraints 只放"绝不能出现的硬失败"，措辞用名词短语而非 `don't …`。

---

## 5. `@ref` 引用槽与音频同步

社区用 `@[名字]` 声明"这个位置放某个参考"，再在正文引用：

```
Use @[char ref] as the strict character reference and
    @[audio ref] as the timing, rhythm and editing reference.
AUDIO SYNC:
Synchronize the entire edit to @[audio ref]. Cuts, camera accents,
transitions and environment changes should land precisely on strong beats,
half-beats and musical accents.
```

映射到 tela / 本 skill：
- `@[char ref]` → `--ref <path>:match`（角色/场景锚点，见 Golden rule 15 双锚定）。
- `@[audio ref]` → `--audio <music-path>` 作节奏参考；卡点剪辑在 `edit.json` 里按 beat 落点。
- 写"卡点"意图时，用 `strong beats / half-beats / musical accents` 这类词，比"同步一下"更可被模型解析。

---

## 6. 重复模式公式（anti-repetition）

社区给一串镜头先定义**可复用模式**，再逐块只换内容：

```
The learning pattern for every letter must be:
LETTER → SOUND → OBJECT → PLAYFUL ACTION → OBJECT NAME
```

- 这是解决"每镜同一个开头"的**结构性办法**：把模式写一次，块内只填变量。
- 套到 SOSO 一天：定义 `承接态 → 主人一句台词 → 猫一个动作 + 一个音效 → 终态`，每镜变量不同，起手/收尾不重复。
- 注意：模式是**结构**不是**内容**；不要每镜都把"从窗户下来"当成模式里的固定第一步——那是内容重复，正是用户否掉的。

---

## 7. 运镜与表演语言

直接可抄的社区措辞（写进 `camera` / `dialogue_style`）：
- 单一连续镜头：`(single continuous shot)`、`Lock-on: …`、`staying glued to the motion`、`in one fluid line`。
- 揭示：`one final bend and sudden calm: the camera blasts outward into a reveal of …`。
- 表演方向：`played completely straight — zero irony`、`delivers every line with exhausted deadpan sarcasm`、`Hold on <角色>'s face after the final line for a full beat before cut`。
- 反重复取景：`Every cut must reveal a new angle, distance, composition or spatial relationship. Avoid repeated framing.`

这些词塑造**语气和镜头感**，与角色锚点/风格块叠加使用，不替代它们。

---

## 8. 结尾 Style 块与冻结块的关系

社区把风格写在结尾 `STYLE: …` 块；本 skill 要求 `style.json.prompt_suffix` **逐字、同位置**拼进每镜（Golden rule 14）。
- 若采用社区结构，把 `STYLE:` 块的内容**等于** `prompt_suffix`，不要另写一套同义词，否则风格漂移（见 `long-video-playbook.md` §1）。
- 位置不重要，**逐字一致**才重要；模板里放哪就固定放哪。

---

## 9. 落地检查清单（写 shot card 时逐条过）

- [ ] 每镜有时间码块，块内只有一个动作；`start_state` = 上一镜终态（不重写母版起手）。
- [ ] 对白用明文引号 + 说话人；需要卡点时另加 `<d>` 或时间窗，二者不同句叠加。
- [ ] 猫叫/音效写成独立祈使句（`Add a … "meow."`），不只塞 soundscape 罗列。
- [ ] 结尾有 Hard constraints 块（不换装/不重复/不变形/无文字 UI），措辞用名词短语。
- [ ] 角色/音频参考用 `@[…]` 语义声明，命令里落到 `--ref:match` / `--audio`。
- [ ] 起手动作只在全片第一块出现一次；后续块写承接态。
- [ ] `STYLE:` 块与 `style.json.prompt_suffix` 逐字一致。
- [ ] 本机对白/音效是否真出声：`--audio generate` 渲染后 ASR 转写复测；不过关转 `--dub` 后期。
