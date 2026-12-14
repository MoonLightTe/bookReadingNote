# 🗣️ 土豆姐（Lauren Tan）AI 协作提示词方法论 —— 调研记录与技能内化

> **任务记录**：2026-12-14，因「土豆姐」近期爆火，执行一次事实复核型调研：定位一手源头 → 逐条核实观点 → 将可用部分内化为本地技能。本文是该任务的完整留档，**每个观点均标注引用与证据等级**。
> **执行环境**：ZCode（bigmodel GLM）· 调研产物：11 个技能已写入 `~/.agents/skills/`（全局，跨项目生效）。

---

## 1. 她是谁（多源一致，未一手核实）

**土豆姐 = Lauren Tan，X 账号 [@poteto](https://x.com/poteto)**，官方提示词库见 [poteto.fyi/en/prompts](https://poteto.fyi/en/prompts)（174 条推文整理为 39 篇教程，页面自带点赞数据）〔一手〕。

- 履历：前 Meta React Compiler 核心成员 → 现 SpaceX 旗下 xAI 团队负责 Grok Bot。来源：[鱼皮/知乎](https://zhuanlan.zhihu.com/p/2113656584433948219)〔二手〕与 [远见 GVM](https://www.gvm.com.tw/article/135000)〔二手〕相互印证；GitHub API 当时限流未能直接核验 bio。
- 爆火数据（**全部二手未核实**，转述须标注出处）：4 个月 X 粉丝 3 万→约 40 万、马斯克转发 20+ 次、半月总浏览破 1200 万（[鱼皮](https://zhuanlan.zhihu.com/p/2113656584433948219)）；单月合并上万个 PR（[鱼皮](https://zhuanlan.zhihu.com/p/2113656584433948219)、[xiaohu.ai 访谈精译](https://xiaohu.ai/article/poteto-agent-engineering)）。
- Matt Pocock 将她列为最值得学习的 Skill 作者之一：仅见于搜索摘要转述〔二手，最弱〕，未核到原帖。

## 2. 核心方法论（观点 → 引用）

### 2.1 先对齐目标：让 AI 复述
她最常用的提示词原句：「*restate in your own words what you think my goals are and what the problem i'm trying to solve is*」（约 13.6K likes）。〔一手：[poteto.fyi](https://poteto.fyi/en/prompts)；已内化为 [in-your-own-words](https://github.com/cursor/plugins/tree/main/pstack/skills/in-your-own-words)〕
配套习惯：语音倾倒 10 分钟碎片想法，再让 AI 复述纠偏。〔二手：[鱼皮](https://zhuanlan.zhihu.com/p/2113656584433948219)〕

### 2.2 词汇即能力（`/reframe`）
原句：「*learn new words. you can only ask for what you can imagine*」（约 140 万浏览〔二手：[老金/阿里云](https://developer.aliyun.com/article/1794993)〕）；官方页以 "Vocabulary is capability" 收录，例词：coyote time、hitstop、optimistic UI 等。〔一手：[poteto.fyi](https://poteto.fyi/en/prompts)〕
可执行版本是 pstack 的 [`reframe`](https://github.com/cursor/plugins/tree/main/pstack/skills/reframe)：给 8-12 个术语并从邻近学科借词，最后用新词重写需求。〔一手：SKILL.md 原文〕

### 2.3 痴人说梦（`/delusional`）
X 原帖（38.2K likes）：「*your prompts should feel a little delusional*」，共**四句**：`make this 100x faster` / `delete half the codebase without breaking anything` / `turn every bug we've ever fixed into a property test` / `find all implicit invariants, formally prove them or find counterexamples`。〔一手：[x.com/poteto/status/2126754224843473374](https://x.com/poteto/status/2126754224843473374)〕
⚠️ 中文圈只传了前两句，后两句（性质测试、形式化证明）被漏掉。机制解释（大数字逼你换路线而非更快走老路）见 [老金](https://developer.aliyun.com/article/1794993)〔二手〕。

### 2.4 实证验收
「验证是 agentic loop 的入口」：Agent 必须跑自己的产出并交出截图/视频等 artifact。〔一手：[poteto.fyi](https://poteto.fyi/en/prompts)〕
她不接受「我修好了」式汇报，要求录屏、性能基线对比、并行多原型。〔二手：[鱼皮](https://zhuanlan.zhihu.com/p/2113656584433948219)〕
其团队绩效数据（Grok Bot 冷启动 -31%、长对话打字延迟 -61%）**二手未核实**。〔[鱼皮](https://zhuanlan.zhihu.com/p/2113656584433948219)〕
可执行原则原文：pstack [`principle-prove-it-works`](https://github.com/cursor/plugins/tree/main/pstack/skills/principle-prove-it-works)——只认真实工件（跑 feature、读真实值、看 diff），自报/「能编译」不算数。〔一手〕

### 2.5 规则大扫除（`/rules-audit`）
观点：仓库里面向 AI 的非结构化文本（AGENTS.md、skills、规则文档）多数是负资产，要用对照实验证明哪段文字配占上下文窗口。〔一手：[poteto.fyi](https://poteto.fyi/en/prompts) "Unstructured text in your codebase is a liability"〕
四步审计提示词（盘点分类 → 转入 CI/lint/测试 → A/B/C 三组盲测消融+预登记淘汰线 → 报告并删除）：中文全译见 [老金](https://developer.aliyun.com/article/1794993)〔二手翻译〕，结构与官方页英文摘要互证〔一手〕；X 原帖全文未直接抓取。社区瘦身案例（Token 省 43%、提速 30%）**二手未核实**。〔[老金](https://developer.aliyun.com/article/1794993)〕

### 2.6 纠错倒金字塔
信任优先级：代码架构 > 静态检查（类型/lint/测试）> 实证验证 > 文字规则（AGENTS.md）> 人工 review。〔一手：[poteto.fyi](https://poteto.fyi/en/prompts) "Inverse pyramid of trusting agents"；二手详解：[Redreamality](https://redreamality.com/cn/blog/lauren-tan-poteto-trust-before-parallel)〕
可执行原则：[`principle-encode-lessons-in-structure`](https://github.com/cursor/plugins/tree/main/pstack/skills/principle-encode-lessons-in-structure)——「若修复是结构性的，就只能用结构性修复；文字指令只是症状」。〔一手〕

### 2.7 修 Bug 别糊弄
观点：别让 AI「尽量少改、先糊过去」——AI 留下的每行凑合写法，接手的 AI 都会当成团队标准复制到满仓库。〔二手：[鱼皮](https://zhuanlan.zhihu.com/p/2113656584433948219)〕
可执行原则原文：[`principle-fix-root-causes`](https://github.com/cursor/plugins/tree/main/pstack/skills/principle-fix-root-causes)——守卫、重试、吞错误、钳值都是藏 bug 的方式；修模式不修单例。〔一手〕

### 2.8 从零开始（start with nothing）
原帖（[status/2069824386283319343](https://x.com/poteto/status/2069824386283319343)）：「*start with nothing. don't download any plugins or skills. no AGENTS.md either. just prompt and observe the failure modes.*」〔一手链接 + 搜索摘要确认引文〕
另一条修正性事实：她本人现在认为**对抗性审查 mostly token waste**，偏好实证 + 形式化验证。〔一手：[poteto.fyi](https://poteto.fyi/en/prompts)〕

## 3. 证据分级总表

| 等级 | 内容 | 依据 |
| :-- | :-- | :-- |
| 一手已证实 | pstack 60 技能存在及全部引用原文；poteto.fyi 提示词库；两条 X 原帖；本机技能库格式惯例 | GitHub API 直查、raw 文件下载、页面抓取 |
| 多源一致未一手核实 | 身份履历、马斯克多次转发 | ≥2 独立中文源互证 |
| 二手未核实 | 粉丝/浏览量、万级 PR、-31%/-61%、Token 省 43%、Matt Pocock 评价 | 仅中文自媒体与搜索摘要 |

## 4. 已内化的 11 个技能（`~/.agents/skills/`）

| 技能 | 处理 | 上游 |
| :-- | :-- | :-- |
| `bro` / `in-your-own-words` / `reframe` / `sharpen` / `unslop` / `why` | 原文照搬 | [pstack](https://github.com/cursor/plugins/tree/main/pstack) 对应目录 |
| `delusional` | 新建：四句原帖 + 四锚点骨架（目标/保住/基线/实证） | [X 原帖](https://x.com/poteto/status/2126754224843473374) + [老金](https://developer.aliyun.com/article/1794993) |
| `rules-audit` | 新建：四步审计 + 防「测歪」提醒 | 同上两源互证 |
| `blast-radius` | 适配：删 arena 多模型步 | [pstack/blast-radius](https://github.com/cursor/plugins/tree/main/pstack/skills/blast-radius) |
| `ketchup` | 适配：删 `/visualize` 引用 | [pstack/ketchup](https://github.com/cursor/plugins/tree/main/pstack/skills/ketchup) |
| `show-me-your-work` | 适配最大：内联 TSV 模板、会话历史替代 Cursor 路径、跨模型评审走 ListModels | [pstack/show-me-your-work](https://github.com/cursor/plugins/tree/main/pstack/skills/show-me-your-work) |

**未内化及理由**：`interrogate`/`swarm`/`arena`（她本人弃用对抗审查 + Cursor 深度绑定）〔一手〕；`recall`/`automate-me`/`reflect`（ZCode memory 与全局 AGENTS.md 已覆盖）〔本地实查〕；25 个 `principle-*`（思想已吸收，无可执行内容）〔一手目录核验〕。

## 5. 使用指南

| 场景 | 技能 | 触发 |
| :-- | :-- | :-- |
| 需求开始，怕理解偏 | `in-your-own-words` | `/in-your-own-words` |
| AI 说黑话/太啰嗦，并行窗口切换回来 | `bro` | `/bro` |
| 长任务跑完回来，要汇报+决策清单 | `ketchup` | `/ketchup` |
| 说不清想要什么（缺词汇） | `reframe` | `/reframe` |
| 任务太浅、要深不要大 | `sharpen` | `/sharpen` |
| 优化类需求定高目标 | `delusional` | `/delusional`（痴人说梦） |
| 写完笔记/书评/README 去 AI 味 | `unslop` | `/unslop` |
| 问「为什么这样设计」 | `why` | `/why` |
| 改公共资产前查 grep 之外的影响面 | `blast-radius` | `blast radius of X` |
| 规范/技能库大扫除（先只读盘点） | `rules-audit` | `/rules-audit`（规则大扫除） |
| 长程无人值守任务留决策日志 | `show-me-your-work` | `/show-me-your-work` |

**组合套路**：
- 新需求全流程：`in-your-own-words` 复述对齐 →（词穷）`reframe` 学术语 →（太浅）`sharpen` 深化 → 执行
- 优化需求：`delusional` 定四锚点目标 → 执行 → 按实证交付（对应全局纪律「无实跑证据绝不交付」）
- 收尾：单窗口 `ketchup`，长程任务叠加 `show-me-your-work` 决策日志
- 维护循环：`rules-audit` 定期只读盘点 → 反复出现的失败模式转测试（倒金字塔第 2 层），不加文字规则

## 6. 遗留事项

- [ ] 自测：新会话触发 `/bro`、`/sharpen`、`/delusional`
- [ ] 自测：拿真实任务跑一次 `/sharpen` 看重写质量
- [ ] 待办：对 `~/.agents/skills` 跑 `/rules-audit` 只读盘点步
- 11 个技能目前全局生效；若某项目要覆盖，可在该项目 `.agents/skills/` 放同名版本。
