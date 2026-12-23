# AGENTS.md — `bookReadingNote` 协作总控入口

> 本文件为全库极简常驻上下文（Tier 1）。详细规范见 [DEVELOPMENT.md](./DEVELOPMENT.md)；2026-12 归档旧版见 [archive/docs/DEVELOPMENT-v1-2026-12.md](./archive/docs/DEVELOPMENT-v1-2026-12.md)。

## 1. 硬性红线 (Hard Rules)

1. **旧文档归档不直删**：历史文档、草稿与旧状态文件一律归档至 `archive/`（原始草稿入 `archive/raw-notes/YYYY-MM/`，旧规范/旧配置入 `archive/docs/`），严禁直接删除。
2. **WIP 硬上限**：同一时间最多保持 **2 本精读书**、**2 个 `active` 学习任务**。新想法先登记在 [learning-tasks/BACKLOG.md](./learning-tasks/BACKLOG.md) 灵感池，严禁提前建目录与拆 DAG。
3. **知识库与代码仓解耦**：本库聚焦纯文本笔记、轻练习卡片与架构复盘。后续重代码工程项目应独立建仓，本库仅保留 `ARCHITECTURE.md` / 复盘笔记与外部仓库链接。
4. **认知主权与依据溯源**：AI 输出严格区分 `[📖 原书事实]`、`[🤖 AI 推演]`、`[💡 读者洞察]`；提取的金句与任务默认为 `proposed`，经读者确认后转正。
5. **动态状态与静态内容解耦**：Markdown 笔记与 DAG 结构进 Git；本地全文索引（`.cache/vault-index.db`）与 FSRS 复习态（`.cache/fsrs-state.db`）仅存 `.cache/`（已 `.gitignore`），绝不污染 Git 提交。
6. **Mermaid 兼容铁律**：禁用 `mindmap`/`gitGraph`，统一用 `flowchart LR/TD` 或 `stateDiagram-v2`，节点文本必须 `id["文本"]` 双引号包裹，严控单行字数防 CJK 截断。

## 2. 目录职责

| 目录 | 职责 |
| :--- | :--- |
| `reading/` | 临时输入缓冲区，归档后清零 (Inbox Zero) |
| `books/<category>/<book>/` | 正式书籍库（`guide.md` + `ch0X-*.md` + `mindmap.xmind` + 本地 `references/`） |
| `topics/` | 跨书主题阅读卡片与全局金句矩阵 (`quotes-matrix.md`) |
| `cards/` | 主动回忆知识卡片库（基础→进阶→易混，规范见 [cards/README.md](./cards/README.md)） |
| `learning-tasks/` | 刻意练习与历史实战任务库，总控见 [BACKLOG.md](./learning-tasks/BACKLOG.md) |
| `archive/` | 不可逆存底库（`raw-notes/` 原始草稿、`docs/` 归档旧规范） |
| `.agents/skills/` | 本库专属 Skill 实体目录（`.gemini/skills/` 为相对软链镜像） |
| `scripts/` | 自动化体检、检索、状态机与质量门禁脚本 |

## 3. 核心 CLI 命令

```bash
# 全库健康体检（断链 + Frontmatter + study-state Schema + Mermaid）
python3 scripts/lint-vault.py

# 本地全文检索（SQLite FTS5 + BM25，零外部依赖）
python3 scripts/search-vault.py index
python3 scripts/search-vault.py query "关键词" --scope all --top 8

# 学习任务状态机（WIP 限流 + FSRS-5 复习调度）
python3 scripts/mastery_state.py status [--all | --due]
python3 scripts/mastery_state.py activate <task-name>
python3 scripts/mastery_state.py pause <task-name>
python3 scripts/mastery_state.py review <node-id> --file <task-name> --rating good

# 知识卡片本地 FSRS-5 复习器（读取 cards/*.md，复用 .cache/fsrs-state.db）
python3 scripts/review-cards.py [--port 8765] [--no-open]

# Uncle Bob 代码质量门禁
./scripts/verify-harness.sh --lean | --quick | --deliver | --self-test
```

## 4. 项目专属 Skill 路由

- **`reading-coach`**：新章启航、读前透视、分析阅读与跨书主题研讨。
- **`note-archiver`**：`reading/` 草稿归档（`--quick` / `--deep` / `--qa`）、金句萃取与原件存底。
- **`mastery-planner`**：DAG 学习规划、TDD 微步拆解与费曼门禁验收。
- **`quality-harness`**：代码工程门禁与红灯自愈总督。
- **`nyx`**：深度思考与 45 件提示语路由总督。
