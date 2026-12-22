# 原型设计 Agent 实战学习总览（Prototype Agent Lab）

> **终极交付物**：独立写出一个可运行的 **TypeScript 轻量原型生成 Agent MVP** —— 输入业务 PRD + `DESIGN.md` → 分治生成受限 JSON 布局骨架 → 确定性渲染高保真可交互原型 → 支持 Search/Replace Diff 局部修改 + Playwright 自动布局自检闭环。
>
> **学习节奏**：每日净工时 **30 分钟** ｜ 技术栈：**TypeScript (Node.js) + Zod + Playwright + axe-core** ｜ 进度真值源：[`study-state.yaml`](./study-state.yaml) ｜ 完整资料与原文索引：[`RESEARCH-AND-SOURCES.md`](./RESEARCH-AND-SOURCES.md)

---

## 一、最小骨干依赖图（DAG）

```mermaid
flowchart TD
    subgraph S1["阶段 1：Fundamentals（地基与心智模型）"]
        N1["N1: DESIGN.md 契约与双版本对照<br/>🟡 in_progress（待费曼门禁）"]
        N2["N2: Evaluator-Optimizer 状态机循环<br/>⚪ ready"]
    end

    subgraph S2["阶段 2：Building Blocks（四大工程硬骨头）"]
        N3["N3: 受限 IR 与 Zod 组件白名单<br/>🔒 locked"]
        N4["N4: 复杂页面分治规划器<br/>🔒 locked"]
        N5["N5: Search/Replace Diff 补丁引擎<br/>🔒 locked"]
        N6["N6: 确定性 DOM 布局与对比度自检<br/>🔒 locked"]
    end

    subgraph S3["阶段 3：Real Application（端到端串联落地）"]
        N7["N7: 受限 IR 渲染器 + Diff 局部更新<br/>🔒 locked"]
        N8["N8: 端到端原型 Agent MVP + 5 用例 Eval<br/>🔒 locked"]
    end

    N1 --> N3
    N1 --> N4
    N1 --> N6
    N2 --> N4
    N2 --> N5
    N3 --> N7
    N5 --> N7
    N4 --> N8
    N6 --> N8
    N7 --> N8
```

---

## 二、Explicit Cut-list（本期明确剪枝，绝不分散精力）

1. **不做模型微调（SFT/RFT）与投机解码基础设施**：直接调现成 LLM API，专注架构与工程确定性。
2. **不做 Figma Plugin API / SceneGraph 双向写回与 ELK.js 无限画布**：留待 MVP 跑通后作为二期路线 B。
3. **不引入 LangGraph / LangChain 等重型编排框架**：用纯 TypeScript 写透状态循环与工具契约。
4. **不做 WebContainer 浏览器端完整 Node 打包沙箱**：MVP 阶段用确定性 HTML 渲染器 + 本地预览即可。

---

## 三、8 个节点落地拆解与可观测验收标准

| 节点 | 阶段 | 难度 | 前置 | 预计微步 | 可观测验收标准（绿灯标志） | 对应一手原文 / 源码 |
| --- | --- | --- | --- | --- | --- | --- |
| **N1** | fundamentals | low | 无 | 1×30m | 产出 [`DESIGN.md`](./DESIGN.md) + [`day1/`](./day1/) A/B 对照原型，完成真机自检并修掉对比度缺陷；**通过费曼门禁** | [google-labs-code/design.md](https://github.com/google-labs-code/design.md) / [stitch-skills](https://github.com/google-labs-code/stitch-skills) |
| **N2** | fundamentals | medium | 无 | 2×30m | 纯 TS 实现 `plan → generate → evaluate → fix` 有界状态机（含最大重试熔断与错误上下文传递），单测全绿 | [Anthropic: Building Effective Agents](https://www.anthropic.com/research/building-effective-agents) |
| **N3** | building_blocks | high | N1 | 2–3×30m | 用 Zod 定义 EIS5 受限组件白名单与 Props 约束；单测验证非法组件/随机色值/越界圆角 100% 拦截并输出可读修复提示 | [vercel-labs/json-render](https://github.com/vercel-labs/json-render) |
| **N4** | building_blocks | high | N1, N2 | 3×30m | 将 PRD 拆分为 `Header / Sidebar / Banner / Filter / Table / Detail` 区块骨架再无损拼装；单测校验高优临床信息零遗漏 | [LayoutGPT](https://arxiv.org/abs/2305.15393) / [DCGen](https://arxiv.org/abs/2406.16386) ([WebPAI/DCGen](https://github.com/WebPAI/DCGen)) |
| **N5** | building_blocks | high | N2 | 2–3×30m | 实现原子化 Search/Replace Patch 引擎：精确匹配替换、歧义报错、部分失败整体回滚，单测全绿 | [Aider Edit Formats](https://aider.chat/docs/more/edit-formats.html) / [bolt.diy](https://github.com/stackblitz-labs/bolt.diy) |
| **N6** | building_blocks | high | N1 | 3×30m | Playwright + `axe-core` 自动检测页面水平溢出、元素重叠、文字截断、低对比度，输出带选择器与坐标的结构化报错 JSON | [Design2Code](https://arxiv.org/abs/2403.03163) / [Playwright](https://playwright.dev) / [axe-core](https://github.com/dequelabs/axe-core) |
| **N7** | real_application | medium | N3, N5 | 2–3×30m | 将 N3 的受限 JSON IR 确定性编译为符合 `DESIGN.md` 的可交互 HTML，接入 N5 实现局部定点修改，端到端测试全绿 | [Vercel v0 Composite Model](https://vercel.com/blog/v0-composite-model-family) / [screenshot-to-code](https://github.com/abi/screenshot-to-code) |
| **N8** | real_application | high | N4, N6, N7 | 3–4×30m | 串联 N2–N7 跑通 CLI：PRD → 分治规划 → IR 渲染 → Playwright 抓错自修复；5 个临床页面 Eval 回归集全绿 | 全链路综合（自建 5 用例 Eval 集） |

---

## 四、目录结构与现有资产

```text
learning-tasks/prototype-agent-lab/
├── README.md                  # 本总览文件（DAG、剪枝表、验收标准与原文索引）
├── study-state.yaml           # Mastery Planner 状态机单一事实源（SSOT）
├── DESIGN.md                  # 融合 eis5-platform & eis5-product-prototype 的 PC 端设计契约
├── day1/                      # N1 实战产物（A 版裸跑对照 vs B 版契约落地）
│   ├── catheter-baseline-no-spec.html
│   └── catheter-with-design-md.html
└── (后续按节点演进 src/ 与 tests/，以及 learning-records/)
```

---

## 五、常用指令（30 分钟微步推进）

- 查看实时进度看板：
  ```bash
  python3 scripts/mastery_state.py status --file learning-tasks/prototype-agent-lab/study-state.yaml
  ```
- 验收 N1 费曼门禁（通关后自动解锁 `N3`、`N6`）：直接对我说 **`/mastery-planner --gate N1`**
- 领取今天的 30 分钟 TDD 红灯微步任务：直接对我说 **`/mastery-planner --daily`**
- 只有 15 分钟碎片时间：直接对我说 **`/mastery-planner --daily --quick`**
