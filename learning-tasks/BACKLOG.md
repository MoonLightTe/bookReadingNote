# 🗂️ 学习任务待做清单 (Learning Tasks Backlog)

> **WIP 硬上限原则**：同一时间最多保持 **2 个 `active`** 任务（当前活跃数：**1/2**）。
>
> **仓库解耦原则**：
> - 本知识库优先保留**轻文档、刻意练习卡片、架构笔记与复盘沉淀**。
> - 标注为「重代码（建议重启时独立建仓）」的项目，历史目录完整保留不删除；日后重启开发时建议用 `git subtree split` 或新建独立代码仓承载工程代码，本库仅保留 `ARCHITECTURE.md` / 复盘笔记与外部仓库链接。

---

## 🔥 当前活跃任务 (Active · 1/2)

| 任务代号 | 主题 | 类型与仓库建议 | 当前进度 | 入口 |
| :--- | :--- | :--- | :--- | :--- |
| `science-visual-animator` | 科普可视化动画师实战（TS + Motion Canvas · 人体机制方向） | 🎬 规划/脚本文档留本库（动画代码独立建仓） | 0/7 (`V1` 就绪 · 30m/天) | [README](./science-visual-animator/README.md) |

---

## ⏸️ 待做与休眠任务总表 (Paused / Backlog)

| 任务代号 | 主题 | 类型与仓库建议 | 当前进度 | 入口 |
| :--- | :--- | :--- | :--- | :--- |
| `prototype-agent-lab` | 原型设计 Agent 从 0 到 1 工程实战 (TypeScript) | 🛠️ 重代码（建议重启时独立建仓） | 0/8 (`in_progress: 1`) | [README](./prototype-agent-lab/README.md) |
| `video-security-lab` | 视频加密与防盗录攻防实战（三阶红蓝对抗） | 🛠️ 重代码（建议重启时独立建仓） | 1/7 (`P1-L1` 已通关) | [README](./video-security-lab/README.md) |
| `eva-blog` | EVA 风格个人技术博客实战 (Astro 7) | 🛠️ 重代码（建议重启时独立建仓） | 0/8 | [README](./eva-blog/README.md) |
| `webgl-fps-engine` | Web 3D 游戏引擎与极客单文件开发 | 🛠️ 重代码（建议重启时独立建仓） | 0/5 | [README](./webgl-fps-engine/README.md) |
| `learnhub-engine` | LearnHub 核心引擎轻量造轮子实战 | 🛠️ 重代码（建议重启时独立建仓） | 0/7 (`in_progress: 1`) | [README](./learnhub-engine/README.md) |
| `clean-architecture-harness` | Uncle Bob 质量门禁体系与 AI 协同实战 | 🛠️ 工程门禁实战 | 0/7 (`in_progress: 1`) | [README](./clean-architecture-harness/README.md) |
| `presenter-drills` | 表达与讲书人刻意练习任务库 | 🎙️ 轻量刻意练习（留在本库） | 0/3 (`in_progress: 1`) | [README](./presenter-drills/README.md) |
| `qa-expression-drills` | 问答表达与公开写作内化刻意练习 | ✍️ 轻量刻意练习（留在本库） | 0/6 | [README](./qa-expression-drills/README.md) |
| `zhihu-profiler` | 知乎答主客观分析与认知训练工作区 | 🔍 认知分析训练（留在本库） | 0/4 (`in_progress: 1`) | [README](./zhihu-profiler/README.md) |
| `guitar-edm-production` | 木吉他 + FL Studio 跨平台编曲实战 | 🎸 兴趣技能练习（留在本库） | 0/9 | [PLAN](./guitar-edm-production/PLAN.md) |
| `memory-number-pegs` | 记忆法数字意象编码表定稿任务 | 🧠 轻量专项（无状态机） | 进行中 | [README](./memory-number-pegs/README.md) |

---

## 🔄 如何激活或暂停一个任务？

1. **激活任务**（确保当前 `active` 总数 ≤ 2）：
   将目标任务 `study-state.yaml` 顶层的 `project_status: "paused"` 改为 `"active"`（或运行 `python3 scripts/mastery_state.py activate <task-name>`）。
2. **暂停任务**：
   将 `project_status` 改回 `"paused"`（或运行 `python3 scripts/mastery_state.py pause <task-name>`）。
3. **新增想法**：
   **严禁提前建目录和拆 8 个节点 DAG**——先在本页底部追加一行单行备忘，决定开工后再由 `mastery-planner` 初始化。

## 💡 灵感池（未立项）
- *(空)*
