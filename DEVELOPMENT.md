# 读书笔记库架构与维护参考手册 (DEVELOPMENT.md)

> 日常协作硬性约束与高频命令已提炼至根目录 [AGENTS.md](./AGENTS.md)。
> 本文档聚焦**元数据规范、Mermaid 兼容规范、Skill 流水线与脚本架构**；2026-12 归档的 v1 完整历史版本留存于 [archive/docs/DEVELOPMENT-v1-2026-12.md](./archive/docs/DEVELOPMENT-v1-2026-12.md)。

---

## 1. 核心设计哲学

1. **输入阻力最小化**：阅读思考第一，随手草稿丢入 `reading/`，归档后清零（Inbox Zero）。
2. **两级扁平分类**：正式书籍归档于 `books/<category>/<book-name>/`（`tech | thinking | management | humanities`）。
3. **编译型知识库（LLM Wiki 范式）**：在归档摄入阶段由 Agent 完成提炼、溯源、跨书互链与索引更新，而非查询时临时拼凑碎片。
4. **内容与动态状态解耦**：静态笔记与 DAG 结构由 Git 追踪；全文检索索引（`.cache/vault-index.db`）与 FSRS 复习记录（`.cache/fsrs-state.db`）存于 `.cache/`，避免频繁复习污染 Git 历史。
5. **WIP 限流与仓库解耦**：同时活跃书籍 ≤ 2、活跃学习任务 ≤ 2（详见 [learning-tasks/BACKLOG.md](./learning-tasks/BACKLOG.md)）；后续重代码工程项目独立建仓，本库仅保留架构笔记与复盘。

---

## 2. 元数据规范 (YAML Frontmatter)

所有 `books/` 下的正式笔记必须通过 `python3 scripts/lint-vault.py` 检查：

### 章节笔记 (`ch0X-xxx.md`)
```yaml
---
book: "书名"
chapter: "章节序号或名称"
category: "tech | thinking | management | humanities"
date: 2026-11-10
status: "draft | reviewed"
tags:
  - 核心概念1
---
```

### 全书导读中枢 (`guide.md`)
```yaml
---
title: "书名"
author: "原作者"
category: "tech"
status: "reading | finished | abandoned"
rating: "★★★★★"
started: 2026-11-01
finished: null
mindmap: "./mindmap.xmind"
tags:
  - 架构
---
```

### 学习任务状态机 (`learning-tasks/<task>/study-state.yaml`)
```yaml
topic: "任务主题"
project_status: "active | paused | completed"
daily_budget_min: 30
final_goal: "最终可验证交付物"
nodes:
  - id: "N1"
    title: "节点标题"
    stage: "fundamentals"
    prereqs: []
    status: "locked | ready | in_progress | mastered"
    difficulty: "low | medium | high"
    observable_output: "可观测验收标准"
    weak_points: []
```

---

## 3. Mermaid 图表工业级兼容规范

全库图表必须通过 `scripts/lint-mermaid.py`（已集成进 `scripts/lint-vault.py`）：

1. **禁用实验性语法**：严禁使用 `mindmap` 与 `gitGraph`。
2. **统一图表类型**：树状/结构图用 `graph LR` / `flowchart LR`，流程图用 `flowchart TD`，状态机用 `stateDiagram-v2`。
3. **节点防御包裹铁律**：所有节点文本必须用方括号+双引号包裹，如 `n1["节点文本(说明)"]`，节点 ID 保持纯英文/数字。
4. **CJK 中文防截断**：
   - 文档层：在图表顶部注入 `%%{init: {'flowchart': {'htmlLabels': true, 'wrappingWidth': 300, 'padding': 20}, 'themeVariables': {'fontSize': '13px', 'fontFamily': 'PingFang SC, sans-serif'}}}%%`，单行控制在 8–12 个汉字以内，必要时 `<br/>` 换行。
   - 环境层：`.crossnote/style.less` 已配置 `foreignObject { overflow: visible !important; }`。

---

## 4. 核心工作流与 Skill 体系

项目专属 Skill 实体统一位于 `.agents/skills/`（`.gemini/skills/` 为相对路径软链视图）：

1. **章节启航 (`reading-coach`)**：自动感知 `books/.../references/` 电子书原文，生成 4 维靶向探照灯问题并预置草稿至 `reading/<book>-ch0X.md`。
2. **自动化归档 (`note-archiver`)**：支持 `--quick`（快速收纳）、`--deep`（深度 Socratic Q&A 与金句萃取）、`--qa`（纯追问追加）；严格标注 `[📖 原书事实]` / `[🤖 AI 推演]` / `[💡 读者洞察]`，原件存底 `archive/raw-notes/YYYY-MM/`。
3. **硬核学习规划 (`mastery-planner`)**：结合 DAG 拓扑、TDD 红灯微步与费曼反问门禁，由 `scripts/mastery_state.py` 驱动状态流转与 FSRS-5 复习调度。
4. **思考路由 (`nyx`)**：45 件精炼法宝矩阵，负责前置深度思考并精准接力至其余 Skill。
5. **质量门禁 (`quality-harness`)**：配套 `scripts/verify-harness.sh` 与 `scripts/adapters/`，提供 `--lean` / `--quick` / `--deliver` / `--self-test`（含金丝雀负向自检与 Git 测试防篡改检测），专论见 [topics/clean-architecture-harness.md](./topics/clean-architecture-harness.md)。

---

## 5. 自动化工具链 (`scripts/`)

| 脚本 | 职责 | 产物 / 退出码 |
| :--- | :--- | :--- |
| `scripts/lint-vault.py` | 全库硬门禁：断链、Frontmatter、`study-state.yaml` Schema、WIP 与 Mermaid 检查 | 全绿 `Exit 0`，违规 `Exit 1` |
| `scripts/search-vault.py` | 零依赖 SQLite FTS5 + BM25 本地全文检索（支持中英混合分词） | 索引落盘 `.cache/vault-index.db` |
| `scripts/mastery_state.py` | 学习任务状态流转、WIP 限流 (`activate`/`pause`) 与 FSRS-5 间隔重复调度 | 动态态落盘 `.cache/fsrs-state.db` |
| `scripts/review-cards.py` | 零依赖本地知识卡片复习器（解析 `cards/*.md`，直连 FSRS-5 引擎） | 本地浏览器 UI (`127.0.0.1:8765`) |
| `scripts/lint-mermaid.py` | 全库 Mermaid 语法与 CJK 防截断专项校验 | 被 `lint-vault.py` 自动调用 |
| `scripts/verify-harness.sh` | Uncle Bob 语言中立代码质量门禁调度器 | 支持 `--lean`/`--quick`/`--deliver`/`--self-test` |

---

## 6. Git 提交规范 (Conventional Commits)

- `feat(book):` 新书/新章节笔记归档
- `docs(topic):` 主题研讨卡片、导读或规范更新
- `refactor(skill):` 优化专属 Skill 或自动化脚本
- `chore:` 看板、模板、归档与配置调整
