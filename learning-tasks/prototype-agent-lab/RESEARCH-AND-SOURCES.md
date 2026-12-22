# 原型设计 Agent：PDF 原文精要 + 社区最佳实践调研与一手出处总汇

> 本文件将**原始 PDF《原型Agent开发指南》**的全部核心内容、**2025–2026 社区最新调研增量**、以及**本项目（EIS5）双仓实测对照**汇总于一处，并给出所有核实过的一手原文/论文/仓库链接，以及与本实验仓 DAG 节点（`N1–N8`）的映射关系。

---

## 一、原始 PDF《原型Agent开发指南》核心精要与 DAG 映射

### 1. 两条底层技术路线
- **路线 A：代码渲染流**（v0 / Bolt / Lovable）—— 生成 HTML/React + Tailwind 实时渲染成可交互原型，目前最主流。→ **本期 MVP 主路线（`N1–N8`）**
- **路线 B：画布/工具驱动流**（Figma MCP / Plugin API / Excalidraw / tldraw）—— 直接操控设计工具生成可编辑图层。→ **记入二期（当前 Cut-list）**

### 2. 生产级原型 Agent 的 4 个“硬骨头”（PDF 第 4 页）

| 硬骨头问题 | 玩具级做法 | 生产级做法 | 对应本仓节点 | 一手参考出处 |
| --- | --- | --- | --- | --- |
| **1. 中间表示 (IR) 与 DSL** | 直接让 LLM 吐几百行 HTML/CSS | 设计受限 JSON Schema / 组件树 DSL，再由确定性渲染器转成网页或 Figma 节点，大幅降低幻觉 | **`N3` + `N7`** | [vercel-labs/json-render](https://github.com/vercel-labs/json-render) |
| **2. 局部定点修改 (Click-to-Edit)** | 改一个按钮颜色就把整个文件重写一遍 | 渲染期通过 Babel/SWC 注入 `data-source-loc="file:line:col"` 精准定位 AST，再做 Search/Replace Diff 或 Fast Apply | **`N5`**（Diff 引擎）；AST 注入留作进阶 | [Aider Edit Formats](https://aider.chat/docs/more/edit-formats.html) / [stackblitz-labs/bolt.diy](https://github.com/stackblitz-labs/bolt.diy) |
| **3. 设计系统约束 (Design Grounding)** | 在 System Prompt 里写“设计得现代美观” | 将 Design Tokens 和组件库文档（Props、变体）结构化，通过契约/Registry 按需注入，禁止自由发挥 CSS | **`N1` + `N3`** | [shadcn/ui MCP & Registry](https://ui.shadcn.com) / [Figma Developers](https://developers.figma.com) |
| **4. 确定性视觉自检 (DOM + VLM)** | 截图丢给多模态模型问“好看吗？”（模型只会瞎夸） | 代码断言 + 视觉模型混合评估：Playwright 跑 JS 抓 `getBoundingClientRect()` 重叠/截断/溢出 + `axe-core` 对比度，把具体坐标回传修复 | **`N6` + `N8`** | [Playwright](https://playwright.dev) / [dequelabs/axe-core](https://github.com/dequelabs/axe-core) |

### 3. PDF 提及的学术论文与评测基准（PDF 第 3 页）
- **《LayoutGPT》**：把大模型变成“空间规划师”，用类 CSS 结构化表示先排二维布局骨架再填肉。
  - 论文：https://arxiv.org/abs/2305.15393 ｜ 仓库：https://github.com/weixi-feng/LayoutGPT → 映射 **`N4`**
- **《DCGen》（Divide-and-Conquer Generation，ACM FSE）**：针对复杂页面“元素遗漏、比例失真、排版错乱”，采用「分块（Segmentation）→ 分块生成 → 拼装（Reassembly）」分治策略。
  - 论文：https://arxiv.org/abs/2406.16386 ｜ 仓库：https://github.com/WebPAI/DCGen → 映射 **`N4`**
- **《Design2Code》（Stanford SALT Lab）**：权威 UI 生成评测基准，拆解为视觉相似度（CLIP）、区块匹配（Block-Match）、文本还原度、位置偏移、颜色一致性等指标。
  - 论文：https://arxiv.org/abs/2403.03163 ｜ 仓库：https://github.com/NoviScl/Design2Code → 映射 **`N6` / `N8`**
- **Rico / WebSight 数据集**：用于 SFT 微调或构建 UI 组件检索库（RAG）。→ 本期不微调（Cut-list）

### 4. PDF 提及的必看开源项目与工程资料（PDF 第 1–2、4–5 页）
- **Anthropic《Building Effective Agents》**：Workflow vs Agent 边界、Evaluator-Optimizer 闭环。
  - 原文：https://www.anthropic.com/research/building-effective-agents → 映射 **`N2`**
- **Vercel 工程博客《Introducing the v0 composite model family》**：强推理规划 + 微调小模型 Fast Apply + 流式语法错误实时拦截与 Auto-fix。
  - 原文：https://vercel.com/blog/v0-composite-model-family → 映射 **`N2` / `N7`**
- **`bolt.diy`**：流式代码生成、Artifact/Action 协议、WebContainer 沙箱预览、多文件 Patch。
  - 仓库：https://github.com/stackblitz-labs/bolt.diy → 映射 **`N5` / `N7`**
- **`screenshot-to-code`**：多模态草图/截图转 Tailwind/React 的经典 System Prompt 设计。
  - 仓库：https://github.com/abi/screenshot-to-code → 映射 **`N7`**
- **`tldraw/make-real`**：无限画布 + 多模态“草图 → 实时可交互原型”标杆。
  - 仓库：https://github.com/tldraw/make-real （精简版：https://github.com/tldraw/make-real-starter）
- **路线 B 专项（二期备查）**：Figma Plugin API SceneGraph（Flexbox → Auto Layout 映射）、[ELK.js](https://github.com/kieler/elkjs) 自动流程图排布。

---

## 二、2025–2026 社区最佳实践调研增量（PDF 未覆盖的新范式）

### 1. 最大范式转向：组装优先于重造 Harness
- 2025–2026 社区在日常研发中形成共识：**除非目标是做独立商业 SaaS 或深度练手底层架构，否则不要从零重造 Agent Harness**；90% 团队实践转向 **「通用 Coding Agent + `DESIGN.md` 契约 + Skill + MCP」** 组装模式。
- 本实验仓选择**双轨兼得**：`N1` 直接用组装模式产出可落地业务价值，`N2–N8` 用纯 TS 亲手把核心引擎写透，长出可迁移的架构能力。

### 2. 社区 5 大落地实践与一手出处
1. **`DESIGN.md` 开放规范（双层契约：Markdown 语义 + YAML Tokens + Anti-Patterns 黑名单）**
   - 官方规范仓库：https://github.com/google-labs-code/design.md
   - Google Stitch 平台与官方 Skill 仓库：https://stitch.withgoogle.com ｜ https://github.com/google-labs-code/stitch-skills
2. **双 MCP 桥接（设计端 MCP + 代码端组件库 MCP）**
   - 官方 Figma MCP Server 指南：https://github.com/figma/mcp-server-guide ｜ 开发者文档：https://developers.figma.com （Remote Endpoint: `https://mcp.figma.com/mcp`，配合 Figma Auto Layout + Variables + Code Connect）
   - 官方 shadcn MCP Server：https://ui.shadcn.com （`pnpm dlx shadcn@latest mcp init`）
3. **并行发散探索（Vibe Design / Tree-Search UI）**
   - 不再单线程对话“越改越歪”，而是先并行生成 2–3 套风格/布局变体，选定后再收敛细化。
   - 代表工具：**Superdesign**（[superdesigndev/superdesign-skill](https://github.com/superdesigndev/superdesign-skill)）、**Pencil.dev**（[pencil.dev](https://pencil.dev)，Git 友好的本地 `.pen` JSON 无限画布 + MCP 直连 IDE）、**Google Stitch**。
4. **分层拆解（信息架构 → 布局骨架 → 交互与四态边界）**
   - 必须显式覆盖 `normal / loading / empty / error` 四态，防止只画“理想态假图”。
5. **浏览器真机自检闭环**
   - 挂 Playwright / Chrome DevTools MCP，用确定性 DOM 断言（溢出、重叠、报错、对比度）+ 真机截图审视双验证。

---

## 三、本地真实项目（EIS5）双仓调研沉淀

为了避免练习脱离真实业务，本实验仓的 [`DESIGN.md`](./DESIGN.md) 并非凭空编造，而是逆向融合了两个真实仓库：
1. **正式研发仓 `eis5-platform`**：以 `frontend/packages/style/src/themes/default.css`（375 行）为色板与高度数值真值源、`frontend/docs/ui-ux-spec.md`（590 行）为交互细节源（反白选中态、贴边分割线、双态表单校验、分诊 Ⅰ–Ⅴ 级色）。
2. **产品原型仓 `eis5-product-prototype`**：以 `EIS5-PC/docs/design-system.md`（203 行）为页面骨架与医疗安全基线（5 级医疗信息优先级、风险禁单色、隐私脱敏、480/640/1000/85vw 四档弹窗、白底查询区、12/8/4 响应式底线）。
3. **真实踩坑印证**：在 `eis5-platform/.superdesign/design-system.md` 中发现旧色值与 `default.css` 漂移；在 `day1/catheter-with-design-md.html` 真机自检中发现反白选中行与红色危险链接对比度冲突并完成修复。

---

## 四、深水区专题调研增量（协议层 × 定点编辑 × 护栏 × 自愈闭环）

### 1. Generative UI 协议层三足鼎立（对应 `N3` / `N7`）
PDF 里只简短提了 A2UI 与 `json-render`，2025–2026 社区已形成清晰分层：

| 协议 / 框架 | 定位与职责 | 核心机制 | 适用场景与一手出处 |
| --- | --- | --- | --- |
| **Google A2UI** | **声明式跨端 UI 规范**（解决“画什么”） | 框架无关 JSON 协议（`createSurface / updateComponents / updateDataModel`），客户端决定原生组件渲染 | 多 Agent / 跨端（Web + Flutter + SwiftUI + Compose）；[a2ui.org](https://a2ui.org) |
| **CopilotKit AG-UI** | **双向事件传输协议**（解决“怎么传”） | 基于 HTTP/SSE 的实时双向事件流，同步状态、工具调用与用户动作；**与 A2UI 互补搭档** | 连接任意 Agent 后端与前端实时交互；[copilotkit.ai](https://copilotkit.ai) |
| **Vercel `json-render`** | **应用内嵌式 GenUI 框架** | TS + Zod 组件白名单 + RFC 6902 JSON Patch 流式增量渲染 | Web 应用内嵌式生成 UI（**最契合本仓 `N3/N7` TS MVP**）；[json-render.dev](https://json-render.dev) / [vercel-labs/json-render](https://github.com/vercel-labs/json-render) |

### 2. Click-to-Edit 局部定点修改两大开源架构（对应 `N5` 进阶）
- **编译期 AST 映射流 — Onlook**：通过 AST 转换注入 `data-oid` 标识，把浏览器 DOM 精确映射回源码文件路径与行号，实现画布拖拽/改属性直写干净代码。
  - 仓库：https://github.com/onlook-dev/onlook
- **运行期代理悬浮栏流 — Stagewise**：通过 CLI 本地代理在开发页注入浏览器悬浮工具栏，零侵入源码，点击页面元素自动打包 DOM + 样式 + Console 日志回传给本地 Coding Agent。
  - 仓库：https://github.com/stagewise-io/stagewise

### 3. v0 / Lovable / Bolt 的核心 System Prompt 防错护栏（对应 `N2` / `N4`）
从开源与逆向分析总结出的 4 条生产级护栏铁律：
1. **原子可运行铁律**：严禁输出 `// TODO` 占位符或引用未定义组件，每次输出必须可编译运行。
2. **Import 完整性约束**：只能使用白名单/已安装依赖，新增包必须显式声明安装动作。
3. **澄清循环（Clarification Loop）**：面对模糊 PRD，先强制追问数据字段、角色权限与校验边界，再生成代码。
4. **垂直切片（Vertical Slice）**：按「应用壳/路由 → 状态/数据层 → 单业务模块」纵向切分，禁止单轮硬吐全站。

### 4. 确定性视觉自愈闭环的工程配方（对应 `N6` / `N8`）
社区成熟流水线遵循 **“先确定性 DOM 断言，后 VLM 语义复核”**，既省 Token 又零误报：
1. **遮挡/重叠硬检测**：用 `boundingBox()` + `document.elementFromPoint(x, y)` 精准抓出悬浮层/弹窗/错位 div 遮挡可点击元素的 Bug。
2. **对比度与无障碍扫描**：在 Playwright 中直接跑 `new AxeBuilder({ page }).analyze()`（`@axe-core/playwright`），拦截对比度不足、缺 label、重复 ID。
3. **VLM 仅作最后一道语义裁判**：只在确定性检查无法判断“视觉意图是否匹配”时，将压缩截图 + 局部 DOM 喂给多模态模型做打分与定向修复。
