# 🧭 社区提示词全景调研（最终版）—— 审计结论与「猎手方法论」

> **任务缘起**：2026-12-14 由「土豆姐爆火」起意，三轮扩线至全社区（个人爆款 / 方法论 / 官方 / 生态索引 / 教育线），逐条一手核实并判定有用性。
> **配套档案**：土豆姐专项见 [poteto-prompt-methodology.md](./poteto-prompt-methodology.md)；本文是全局最终版。
> **证据分级**：〔一手〕= 已抓原文/仓库/API 实查；〔二手〕= 仅媒体转述；所有数字类二手结论引用时须带出处。

---

## 一、最终版清单（三批合并）

### 1.1 已内化（11 件，已生效于 `~/.agents/skills/`）

pstack（土豆姐）：`bro` `in-your-own-words` `reframe` `sharpen` `unslop` `why` `delusional` `rules-audit` + 适配版 `blast-radius` `ketchup` `show-me-your-work`。来源与适配说明见专项档案第 4 节。〔一手〕

### 1.2 有用 · 待批（均一手核实）

| 条目 | 作者 | 核心内容 | 对用户的价值 | 原文 |
| :-- | :-- | :-- | :-- | :-- |
| Gauntlet Loop | Matt Shumer | 标杆三验（Named/Fetchable/Comparable）+ builder/critic 撕标签盲评 + 循环到赢不设轮数 | 补「派活后质量怎么守」；成本高需标记 | [X 原帖](https://x.com/mattshumer_/status/2081830741436928208) · [打包仓库](https://github.com/robonuggets/gauntlet-loop) |
| Ralph 循环纪律 | Geoffrey Huntley | `while :; do cat PROMPT.md \| claude ; done`；fix_plan.md 驱动；一轮一事/背压门禁/记录测试理由；greenfield 专用 | 整套不适用；三条纪律（一轮一事/背压/测试理由）通用 | [ghuntley.com/ralph](https://ghuntley.com/ralph) · [how-to 仓库](https://github.com/ghuntley/how-to-ralph-wiggum) |
| 汉语新解 0.3 | 李继刚 | Lisp 提示词：隐喻+一针见血+辛辣讽刺 → SVG 卡片；「说吧，他们又用哪个词来忽悠你了？」 | 词汇祛魅、写作调味；非思考路由类 | [作者仓库](https://github.com/lijigang/write-prompt/blob/main/claude-prompt-%E6%B1%89%E8%AF%AD%E6%96%B0%E8%A7%A3.org) |
| 宝玉翻译两步版 | 宝玉 @dotey | ①直译不遗漏 → ②基于直译意译符合中文习惯，打印两次 | 读一手资料/双语笔记高频刚需 | [一句意译](https://baoyu.io/blog/llm-translation-better-idiom) · [四步流程](https://baoyu.io/blog/prompt-engineering/three-ai-agents-and-four-steps-flow-prompt) |
| OpenAI 官方指南 | OpenAI | agentic 三提醒（持久性/工具调用/规划）；SWE-bench 满分模板 | kaz-leader 任务书校准清单；思想吸收 | [GPT-4.1](https://developers.openai.com/cookbook/examples/gpt4-1_prompting_guide) · [GPT-5](https://developers.openai.com/cookbook/examples/gpt-5/gpt-5_prompting_guide) |
| Mr. Ranedeer（★29.5k 实查） | JushBJJ | 配置化导师：深度 1-10 旋钮 + 学习/沟通/语气/推理框架 + /plan→/start→/test 闭环 | 整套被本地生态覆盖；唯一增量=「深度旋钮」 | [仓库](https://github.com/JushBJJ/Mr.-Ranedeer-AI-Tutor) · [南瓜博士拆解](https://docs.feishu.cn/v/wiki/WqwvwrWAwiv3jFkbqi4cDBJ5nhg/a2) |
| Mollick 提示词库 | Ethan Mollick | CC-BY 4.0；教师/学生/其他三类，学术教学向 | 与 book-study/teach 潜在契合，待单独深筛 | [More Useful Things](https://www.moreusefulthings.com/prompts) |

### 1.3 判定无用 / 过气（防止未来重复捡起）

| 条目 | 核实结果 | 判死理由 |
| :-- | :-- | :-- |
| Superpowers（Jesse Vincent，★33.7 万 API 实查） | 15 技能：brainstorming/TDD/debugging/plans/双 code-review/worktrees…〔一手〕 | 与已装 `tdd` `diagnosing-bugs` `mastery-planner` `quality-harness` 大面积重复，引入=双份真相源 |
| Riley 15 条规则 | 原推为图片；内容=模板/agent 模式/小步迭代等入门常识〔一手核到图，内容二手〕 | 零新信息，科普价值≠工具价值 |
| 土豆姐 interrogate/arena/swarm | 她本人现认为对抗审查 mostly token waste〔一手 poteto.fyi〕 | 作者弃用 + Cursor 深绑定 |
| 土豆姐 recall/automate-me/reflect | 原文硬编码 `~/.cursor/projects` 路径〔一手〕 | 与 ZCode memory、全局 AGENTS.md 重复 |
| f/awesome-chatgpt-prompts | GPT-3.5 时代「Act as X」合集〔未查实时星数〕 | 单句人设已被「人设+约束+交付物」三元组全面替代 |
| LangGPT（云中江树） | 结构化四件套〔仓库一手〕 | 思想已被 skill-forge/官方指南/李继刚压缩美学演进替代，无增量 |
| Karpathy vibe coding | 术语级贡献，450 万浏览〔一手原推〕 | 无提示词实体 |
| Osmani 工作流 / steipete 循环实践 / Harper Carroll | 方法论文章/叙事/科普〔一手文章、二手〕 | 无可内化单条；思想已吸收 |

### 1.4 索引型资源（进阶阅读，不内化）

- [泄露系统提示词合集 ★14.5 万实查](https://github.com/x1xhlol/system-prompts-and-models-of-ai-tools)：Cursor/Devin/Claude Code/v0 商业级 prompt 教材。
- [awesome-claude-code（~59.8k★ 二手）](https://github.com/LangGPT/awesome-claude-code)：命令/CLAUDE.md 策展库。
- [Anthropic Prompt Library（64 条）](https://code.claude.com/docs/en/prompt-library) · [Best Practices](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices)。
- [向阳乔木中文提示词集散](https://x.com/vista8/status/2012367739684319318) · [awesome-prompt（李继刚系）](https://github.com/NeekChaw/awesome-prompt)。
- 数据未核声明：土豆姐粉丝/浏览量、Superpowers 用户数、Gauntlet 阅读量均为二手。

### 1.5 三条主线（这波风潮的本质）

① **定硬标准**（土豆姐实证 = Shumer 标杆 = Osmani 验证线）② **自治循环**（Huntley Ralph → Shumer Gauntlet → steipete 护栏）③ **词汇即能力**（Karpathy 造词 = 土豆姐学词 = 李继刚压缩）。

---

## 二、待拍板项（累计 8 项）

| # | 提案 | 状态 |
| :-- | :-- | :-- |
| 1 | nyx 加 5 法宝：`reframe` `sharpen` `delusional` `gauntlet-loop` `rules-audit`（路由验证见会话记录） | 待批 |
| 2 | 宝玉两步翻译装全局技能（`/fanyi`） | 待批 |
| 3 | 汉语新解装全局技能 | 待批 |
| 4 | Ralph 三纪律（一轮一事/背压/测试理由）并入全局纪律或放弃 | 待批 |
| 5 | Mollick 库单独深筛一轮 | 待批 |
| 6 | 本档案留档（本文即定稿候选） | 待批 |
| 7 | 「深度旋钮」思想并入 `book-study` | 待批 |
| 8 | 1.4 索引资源记入阅读清单 | 待批 |

---

## 三、怎么找提示词：猎手方法论（本会话实证版）

### 3.1 追源头，不收二手
中文爆款文章只是**线索**不是**货物**。看到拆解文，第一步找一手源：作者 GitHub 仓库、X 原帖、个人官网（如 poteto.fyi 型）。
> 实证：鱼皮文章 → pstack 仓库；老金文章 → 定位到 X 原帖 2126754224843473374；@dotey 转贴 → 李继刚 write-prompt 仓库。

### 3.2 三条信号线（哪里发现新提示词）
1. **作者线**（质量最高）：盯住一个已验证的高产作者，顺藤摸瓜他的引用链。Matt Pocock → 提到土豆姐；向阳乔木 → 推荐合集站。已验证关注节点：`@poteto` `@mattshumer_` `@ghuntley` `@obra` `@steipete` `@dotey`(宝玉) `@vista8`(乔木) `@karpathy` `@emollick` `@rileybrown`。
2. **星标仓库线**：GitHub 搜 `agent skills` / `awesome-claude-code` / `system prompts` / topic:claude-skills，star 数 + 近期提交双门槛。已知锚点：superpowers ★33.7万、泄露仓库 ★14.5万、Ranedeer ★2.95万。
3. **热榜转载线**（数量最多、噪声最大）：今日热榜 / 知乎 / 阿里云开发者社区 / r/ClaudeCode / r/vibecoding。**只当线索源，不当事实源**。

### 3.3 核实三步（每条必做）
1. **实查数据**，不信文章吹的：
   ```bash
   curl -s https://api.github.com/repos/OWNER/REPO | python3 -c "import json,sys; d=json.load(sys.stdin); print(d['stargazers_count'], d.get('description'))"
   ```
   本会话实证：superpowers 33.7万 ★、泄露仓库 14.5万 ★、Ranedeer 2.95万 ★ 均以此法核实；GitHub 限流时换 WebSearch 查。
2. **下载原文**：`curl -sL https://raw.githubusercontent.com/OWNER/REPO/main/<path>`，读原文而非读拆解。
3. **双源交叉**：一条提示词至少两个独立来源互证才采信全文（实证：审计提示词 = 老金中文全译 × poteto.fyi 官方英文摘要，互证成立）。

### 3.4 五维判定（有用/没用怎么定）
1. **有交付物和强约束吗？** 只有氛围人设（「你是最专业的…」）没有输出格式与禁止事项 → 弃。
2. **生态绑定多重？** 硬编码专有路径/专有指令（如 `~/.cursor/`、`/loop`）→ 估移植成本。
3. **与库存重不重？** 入库前对照现有技能与 nyx 45 法宝矩阵查重（Superpowers 判死即此维）。
4. **作者自己还在用吗？** 找作者的最新表态，二手文可能已过时（实证：土豆姐已弃用对抗审查，而中文文章还在推）。
5. **运行成本？** 多 agent 循环/联网验证类标「额度紧勿用」。

### 3.5 分级处置（判定后去哪）
- **可执行且通用** → 全局技能 `~/.agents/skills/`
- **思考路由类**（有用户原话信号） → nyx 法宝（references 原文一字不改 + 矩阵加行）
- **只有思想** → 并入现有纪律/技能，不留实体
- **判死** → 写进「判定无用」清单，防重复捡起

### 3.6 引用纪律
每条观点标注〔一手〕/〔二手〕+ 链接；数字类二手结论永不裸引。本档案即此纪律的样板。

---

## 四、剩余未扫方向（下轮可选）

垂直领域（法律/医学/金融）、小红书运营线、即刻/私域社群件、SudoLang 细节、南瓜博士存货。信号强度与核实成本递减，优先级低。
