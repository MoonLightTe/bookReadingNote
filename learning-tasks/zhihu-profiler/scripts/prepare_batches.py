#!/usr/bin/env python3
"""知乎答主回答清洗、自动抽样与 Map-Reduce 切片工具。

用法：
    python3 prepare_batches.py <exported_json_path> [--batch-size 15] [--out-dir <dir>]
"""

from __future__ import annotations

import argparse
import html
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

MAP_PROMPT_HEADER = """你是一位严谨的内容分析研究员。我将提供一位知乎答主的部分历史回答。
请严格基于给定文本进行分析，严禁脱离文本臆测或进行道德审判。
请将以下回答逐篇提取为 Markdown 表格，不要写任何开场白和总结：

| 时间 | 问题标题 | 核心评价对象 | 立场(正/中/负) | 论据级别(一手/二手/个人经历/纯情绪) | 情绪词或潜在双标原句摘录 |
| --- | --- | --- | --- | --- | --- |

---
"""

REDUCE_PROMPT_TEXT = """# Reduce 阶段：全局汇总 Prompt

> 将所有 `batch_XX.md` 产出的 Markdown 表格合并后，连同以下指令一起发给 AI：

以下是一位知乎答主全部历史回答的结构化提取表。请基于这份全量数据，输出 5 个维度的汇总报告，所有结论必须附带具体的时间与问题标题作为证据：

1. **选题与发声分布**：统计最高频的 3–5 个议题及占比；指出是否存在明显的“选择性发声”。
2. **立场与情感极性**：对高频提及的核心对象，统计正/中/负比例。
3. **证据质量画像**：统计一手证据、二手转述、个人经历与纯情绪输出的各自占比。
4. **时间线演变与矛盾点**：找出观点发生明显转向的时间节点，以及跨时间线逻辑冲突或双标的具名案例。
5. **高风险样本清单**：挑出“论据最薄弱但情绪最激烈”的 5 篇回答。
"""


def clean_html_to_text(raw_html: str) -> str:
    """将知乎回答 HTML 清洗为可读纯文本。"""
    if not raw_html:
        return ""
    text = re.sub(r"<\s*br\s*/?\s*>", "\n", raw_html, flags=re.IGNORECASE)
    text = re.sub(r"</\s*(p|div|li|blockquote|h[1-6])\s*>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text)
    text = re.sub(r"\r\n?", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def format_timestamp(ts: int | float | None) -> str:
    """将 Unix 时间戳转为 YYYY-MM-DD。"""
    if not ts:
        return "1970-01-01"
    return datetime.fromtimestamp(float(ts)).strftime("%Y-%m-%d")


def load_answers(json_path: Path) -> list[dict[str, Any]]:
    """加载并标准化导出的 JSON 数据，按时间正序排列。"""
    data = json.loads(json_path.read_text(encoding="utf-8"))
    if isinstance(data, dict):
        items = data.get("answers") or data.get("data") or []
    elif isinstance(data, list):
        items = data
    else:
        raise ValueError("不支持的 JSON 结构，期望包含 answers/data 数组或顶层数组。")

    normalized: list[dict[str, Any]] = []
    for item in items:
        raw_html = item.get("content_html") or item.get("content") or ""
        title = item.get("question_title") or (item.get("question") or {}).get("title") or "（无标题）"
        created_ts = item.get("created_time") or 0
        normalized.append(
            {
                "id": item.get("id", ""),
                "date": format_timestamp(created_ts),
                "created_time": created_ts,
                "voteup_count": int(item.get("voteup_count") or 0),
                "comment_count": int(item.get("comment_count") or 0),
                "question_title": str(title).strip(),
                "text": clean_html_to_text(str(raw_html)),
                "url": item.get("url", ""),
            }
        )

    normalized.sort(key=lambda x: x["created_time"])
    return normalized


def format_answer_block(ans: dict[str, Any]) -> str:
    """将单篇回答格式化为标准 Markdown 块。"""
    return (
        "---\n"
        f"时间：{ans['date']} | 赞同：{ans['voteup_count']} | 评论：{ans['comment_count']}\n"
        f"问题：{ans['question_title']}\n"
        f"正文：{ans['text']}\n"
        "---\n"
    )


def build_sampling_guide(answers: list[dict[str, Any]]) -> str:
    """生成 12 篇人工盲评固定抽样建议清单。"""
    top_voted = sorted(answers, key=lambda x: x["voteup_count"], reverse=True)[:4]
    latest = sorted(answers, key=lambda x: x["created_time"], reverse=True)[:4]
    controversial = sorted(
        answers,
        key=lambda x: x["comment_count"] / max(x["voteup_count"], 1),
        reverse=True,
    )[:3]

    def render_list(title: str, items: list[dict[str, Any]]) -> str:
        lines = [f"## {title}"]
        for idx, item in enumerate(items, 1):
            lines.append(
                f"{idx}. [{item['date']}] **{item['question_title']}** "
                f"(赞同 {item['voteup_count']} / 评论 {item['comment_count']})"
            )
        return "\n".join(lines)

    parts = [
        "# 人工独立盲评抽样清单（共 12 篇）",
        "",
        "> **提示：** 请先在答主知乎主页查看 **1 篇置顶回答**，再精读以下自动选出的 11 篇样本，并在看 AI 任何结论前完成 `human_blind_note.md`。",
        "",
        render_list("最高赞回答（4 篇）", top_voted),
        "",
        render_list("最新发布回答（4 篇）", latest),
        "",
        render_list("评论/赞同比值最高争议回答（3 篇）", controversial),
        "",
    ]
    return "\n".join(parts)


def process_export(json_path: Path, out_dir: Path, batch_size: int) -> dict[str, int]:
    """执行清洗、抽样清单生成与切片输出。"""
    answers = load_answers(json_path)
    out_dir.mkdir(parents=True, exist_ok=True)
    batch_dir = out_dir / "ai_batch_logs"
    batch_dir.mkdir(parents=True, exist_ok=True)

    raw_md = "\n".join(format_answer_block(a) for a in answers)
    (out_dir / "raw_answers.md").write_text(raw_md, encoding="utf-8")
    (out_dir / "sampling_guide.md").write_text(build_sampling_guide(answers), encoding="utf-8")
    (batch_dir / "reduce_prompt.md").write_text(REDUCE_PROMPT_TEXT, encoding="utf-8")

    batch_count = 0
    for i in range(0, len(answers), batch_size):
        batch_count += 1
        chunk = answers[i : i + batch_size]
        content = MAP_PROMPT_HEADER + "\n".join(format_answer_block(a) for a in chunk)
        (batch_dir / f"batch_{batch_count:02d}.md").write_text(content, encoding="utf-8")

    return {"answers": len(answers), "batches": batch_count}


def main() -> None:
    parser = argparse.ArgumentParser(description="知乎回答清洗与 Map-Reduce 切片工具")
    parser.add_argument("json_path", type=Path, help="zhihu_browser_export.js 导出的 JSON 文件路径")
    parser.add_argument("--batch-size", type=int, default=15, help="每批回答数量（默认 15）")
    parser.add_argument("--out-dir", type=Path, default=None, help="输出目录（默认与 JSON 同目录）")
    args = parser.parse_args()

    out_dir = args.out_dir if args.out_dir else args.json_path.parent
    stats = process_export(args.json_path, out_dir, args.batch_size)
    print(f"✅ 处理完成：共清洗 {stats['answers']} 篇回答，生成 {stats['batches']} 个 AI 切片（位于 {out_dir / 'ai_batch_logs'}）。")


if __name__ == "__main__":
    main()
