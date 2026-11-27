# 🎯 问答表达与公开写作刻意练习任务库 (`qa-expression-drills`)

> **对应方法论原件**：[`topics/qa-expression-methodology.md`](../../topics/qa-expression-methodology.md)
> **核心杠杆**：不三线割裂并行，用**“一鱼三吃”单向流水线**（思考卡片 → 短回答 → 60 秒口述）同时打通个人思考、公开写作与职场口语表达。

---

## 🗺️ 能力内化 DAG 依赖图

```mermaid
%%{init: {'flowchart': {'htmlLabels': true, 'wrappingWidth': 300, 'padding': 20}, 'themeVariables': {'fontSize': '13px', 'fontFamily': 'PingFang SC, sans-serif'}}}%%
flowchart LR
    Q1["Q1: 一鱼三吃 MVP<br/>单点微闭环"] --> Q2["Q2: 7天最小实验<br/>3轮微输出定卡点"]
    Q2 --> Q3["Q3: 即兴口语肌肉<br/>15字结论先行"]
    Q2 --> Q4["Q4: 选题过滤器<br/>10题高缺口选题池"]
    Q4 --> Q5["Q5: 答题前置协议<br/>3篇结构化公开回答"]
    Q3 --> Q6["Q6: 数据复盘与零件库<br/>单变量修复沉淀"]
    Q5 --> Q6
```

---

## 🛠️ 每日启动与状态机命令

本工作区完全接入 `mastery-planner` 状态机引擎：

```bash
# 查看当前所有节点进度与解锁状态
python3 scripts/mastery_state.py status

# 领工开始当前节点（例如 Q1）
python3 scripts/mastery_state.py start Q1

# 完成后提交验收通过（自动解锁下游节点并计算复习时间）
python3 scripts/mastery_state.py pass Q1
```

---

## 🚀 当前可执行：Q1 明日启动包（30 分钟内完成）

直接在 [`my-drills-workspace.md`](./my-drills-workspace.md) 中填写第 1 轮，从以下 3 个预置微题目中任选 1 个：

1. **【思考内化向】** 为什么收藏夹里塞满了“从零到精通”的方法论，真正用的时候还是大脑一片空白？
2. **【职场表达向】** 为什么我明明干了很多活、过程很辛苦，汇报时别人却觉得我“没重点”？
3. **【公开写作向】** 为什么大多数人写出来的东西“道理都对”，却让人看两行就想划走？

### 防拖延执行意图 (Implementation Intention)
* **启动触发：** **如果**到了每天固定空出的 30 分钟时段，**那么我就不打开任何教程**，直接打开 `my-drills-workspace.md` 选 1 题填完 3 行思考卡片。
* **卡壳兜底：** **如果**写短回答超过 15 分钟开始纠结用词，**那么我就立刻停笔**，直接进入 60 秒语音口述结束。
