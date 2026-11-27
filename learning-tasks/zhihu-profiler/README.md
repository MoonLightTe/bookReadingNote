# 知乎答主客观分析与认知训练工作区 (`zhihu-profiler`)

> 完整方法论与训练体系见：[客观人物分析与认知训练完整手册](../../topics/character-profiling-handbook.md)

---

## 📁 目录结构

```text
zhihu-profiler/
├── README.md                    # 本指南
├── study-state.yaml             # 边读边练 + 读后复盘进度跟踪
├── templates/
│   ├── dehydration_card.md      # 阶段一：单篇回答三步脱水卡
│   ├── human_blind_note.md      # 阶段二：人工独立盲评记录（含知乎后台信号）
│   └── final_verdict.md         # 阶段四：人机对账终稿
├── scripts/
│   ├── zhihu_browser_export.js  # 浏览器控制台低频接口导出脚本
│   └── prepare_batches.py       # Python 清洗、抽样建议与 Map-Reduce 切片脚本
└── workspace/                   # 个人练习与答主分析实例目录（默认 gitignore 原始数据）
```

---

## 🚀 快速上手（人机双盲流水线）

### 1. 前置热身（强烈建议）
在跑全量答主分析前，先用 `templates/dehydration_card.md` 拆解 3–9 篇高赞争议单篇回答，同时边读《学会提问》核心章节，读完后回头复盘自己写过的脱水卡。

### 2. 导出某位答主的历史回答
1. 在浏览器登录知乎，打开目标答主的个人主页（例如 `https://www.zhihu.com/people/<url_token>/answers`）。
2. 按 `F12` 打开开发者工具 → **Console（控制台）**。
3. 复制 `scripts/zhihu_browser_export.js` 的内容粘贴运行，脚本会以每页 1.5–2 秒的低频间隔拉取公开接口数据，完成后自动下载 `<url_token>_answers.json`。

### 3. 本地清洗与生成 AI 切片
将下载的 JSON 放到 `workspace/<答主ID>/` 下，运行：
```bash
python3 scripts/prepare_batches.py workspace/<答主ID>/<url_token>_answers.json
```
脚本会自动在 `workspace/<答主ID>/` 下生成：
* `raw_answers.md`：去除 HTML 后的纯文本全量回答（按时间正序）
* `sampling_guide.md`：自动筛选出的 **12 篇建议盲评样本**（最高赞 / 最新 / 评论赞同比最高）
* `ai_batch_logs/batch_01.md`, `batch_02.md` ...：每批 15 篇、**自带 Map Prompt** 的切片文件（可直接粘贴给任意网页 AI，或在 IDE 里直接让助手批量跑）
* `ai_batch_logs/reduce_prompt.md`：合并所有 Map 表格后的全局汇总 Prompt

### 4. 人机双盲执行顺序
1. **先人工盲评**：对照 `sampling_guide.md` 精读 12 篇 + 查后台信号，填写 `human_blind_note.md`（**严禁提前看 AI 结论**）。
2. **再跑 AI 批处理**：逐批跑 `batch_XX.md` 得表格，最后用 `reduce_prompt.md` 汇总。
3. **人机对账终稿**：左右分屏对比，按 `final_verdict.md` 模板输出最终判定。
