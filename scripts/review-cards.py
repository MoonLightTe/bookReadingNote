#!/usr/bin/env python3
"""
review-cards.py - 零依赖本地知识卡片复习器 (Markdown 唯一事实源 + FSRS-5)

架构原则:
  - 唯一事实源: cards/*.md (纯文本进 Git，随时编辑热重载)
  - 调度引擎: 直接复用 scripts/mastery_state.py 的 FSRS-5 算法与 .cache/fsrs-state.db
  - 视图层: Python 标准库本地 HTTP 服务 + 单文件桌面端键盘流 UI

用法:
  python3 scripts/review-cards.py
  python3 scripts/review-cards.py --port 8765 --no-open
"""

from __future__ import annotations

import argparse
import datetime
import json
import pathlib
import re
import sys
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

try:
    import yaml
except ImportError:
    print("错误: 缺少 PyYAML 库，请运行 pip3 install pyyaml", file=sys.stderr)
    sys.exit(1)

SCRIPTS_DIR = pathlib.Path(__file__).resolve().parent
ROOT = SCRIPTS_DIR.parent
CARDS_DIR = ROOT / "cards"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import mastery_state as ms  # noqa: E402

LEVEL_H2_RE = re.compile(r"^##\s+(.+?)\s*$")
CARD_H3_RE = re.compile(r"^###\s+\[([A-Za-z0-9_-]+)\]\s*(.+?)\s*$")
FIELD_RE = re.compile(r"^-\s+\*\*(.+?)\*\*\s*[：:]\s*(.*)$")

FIELD_ALIAS = {
    "一句话定义": "definition",
    "定义": "definition",
    "关键机制/公式": "mechanism",
    "关键机制": "mechanism",
    "机制/公式": "mechanism",
    "公式": "mechanism",
    "具体例子": "example",
    "一个具体例子": "example",
    "例子": "example",
    "常见误用": "misuse",
    "误用": "misuse",
    "关联概念": "related",
    "复习题": "question",
    "题目": "question",
    "答案": "answer",
}


def parse_frontmatter(text: str) -> tuple[dict, str]:
    if not text.startswith("---\n") and not text.startswith("---\r\n"):
        return {}, text
    parts = re.split(r"^---\s*$", text, maxsplit=2, flags=re.MULTILINE)
    if len(parts) < 3:
        return {}, text
    try:
        meta = yaml.safe_load(parts[1]) or {}
        if not isinstance(meta, dict):
            meta = {}
    except yaml.YAMLError:
        meta = {}
    return meta, parts[2]


def normalize_level(raw: str) -> str:
    clean = raw.strip()
    for std in ("基础", "进阶", "易混"):
        if std in clean:
            return std
    return clean or "未分组"


def parse_deck_file(path: pathlib.Path) -> tuple[dict, list[dict]]:
    raw = path.read_text(encoding="utf-8")
    meta, body = parse_frontmatter(raw)
    deck_slug = path.stem
    deck_title = str(meta.get("deck") or deck_slug)
    source = str(meta.get("source") or "")
    updated = str(meta.get("updated") or "")

    cards: list[dict] = []
    current_level = "未分组"
    current_card: dict | None = None
    current_field: str | None = None

    def finalize_card(card: dict | None) -> None:
        if not card:
            return
        related_raw = card.get("related", "").strip()
        if related_raw:
            card["related_list"] = [
                x.strip() for x in re.split(r"[、,，;；/]+", related_raw) if x.strip()
            ]
        else:
            card["related_list"] = []
        cards.append(card)

    for line in body.splitlines():
        m_h2 = LEVEL_H2_RE.match(line)
        if m_h2:
            finalize_card(current_card)
            current_card = None
            current_field = None
            current_level = normalize_level(m_h2.group(1))
            continue

        m_h3 = CARD_H3_RE.match(line)
        if m_h3:
            finalize_card(current_card)
            current_field = None
            current_card = {
                "deck_slug": deck_slug,
                "deck_title": deck_title,
                "source": source,
                "file": str(path.relative_to(ROOT)),
                "id": m_h3.group(1).strip(),
                "term": m_h3.group(2).strip(),
                "level": current_level,
                "definition": "",
                "mechanism": "",
                "example": "",
                "misuse": "",
                "related": "",
                "question": "",
                "answer": "",
            }
            continue

        if current_card is None:
            continue

        m_field = FIELD_RE.match(line)
        if m_field:
            label = m_field.group(1).strip()
            value = m_field.group(2).strip()
            mapped = FIELD_ALIAS.get(label)
            current_field = mapped
            if mapped:
                current_card[mapped] = value
            continue

        # 支持多行缩进续行
        if current_field and line.strip():
            sep = "\n" if current_card[current_field] else ""
            current_card[current_field] += sep + line.strip()

    finalize_card(current_card)

    deck_info = {
        "slug": deck_slug,
        "title": deck_title,
        "source": source,
        "updated": updated,
        "count": len(cards),
    }
    return deck_info, cards


def preview_intervals(row: dict | None, today: datetime.date) -> dict[str, int]:
    previews: dict[str, int] = {}
    if row is None:
        for rating in ("again", "hard", "good", "easy"):
            _, _, ivl = ms.fsrs_schedule(rating)
            previews[rating] = ivl
    else:
        last_dt = datetime.date.fromisoformat(row["last_review"])
        elapsed = max(0, (today - last_dt).days)
        for rating in ("again", "hard", "good", "easy"):
            _, _, ivl = ms.fsrs_schedule(rating, row["stability"], row["difficulty"], elapsed)
            previews[rating] = ivl
    return previews


def attach_fsrs_state(card: dict, conn, today: datetime.date) -> dict:
    task_name = f"card:{card['deck_slug']}"
    row = ms.get_card_state(conn, task_name, card["id"])
    row_dict = dict(row) if row is not None else None
    previews = preview_intervals(row_dict, today)

    if row_dict is None:
        card["fsrs"] = {
            "status": "new",
            "due": True,
            "reps": 0,
            "lapses": 0,
            "stability": None,
            "difficulty": None,
            "last_review": None,
            "next_review": None,
            "previews": previews,
        }
    else:
        is_due = row_dict["next_review"] <= today.isoformat()
        card["fsrs"] = {
            "status": "due" if is_due else "scheduled",
            "due": is_due,
            "reps": row_dict["reps"],
            "lapses": row_dict["lapses"],
            "stability": row_dict["stability"],
            "difficulty": row_dict["difficulty"],
            "last_review": row_dict["last_review"],
            "next_review": row_dict["next_review"],
            "previews": previews,
        }
    return card


def load_all_payload() -> dict:
    CARDS_DIR.mkdir(parents=True, exist_ok=True)
    today = datetime.date.today()
    conn = ms.get_fsrs_conn()

    decks: list[dict] = []
    all_cards: list[dict] = []

    try:
        for md_path in sorted(CARDS_DIR.glob("*.md")):
            if md_path.name.lower() == "readme.md":
                continue
            deck_info, cards = parse_deck_file(md_path)
            if not cards:
                continue
            due_count = 0
            for card in cards:
                attach_fsrs_state(card, conn, today)
                if card["fsrs"]["due"]:
                    due_count += 1
                all_cards.append(card)
            deck_info["due_count"] = due_count
            decks.append(deck_info)
    finally:
        conn.close()

    summary = {
        "total": len(all_cards),
        "new": sum(1 for c in all_cards if c["fsrs"]["status"] == "new"),
        "due": sum(1 for c in all_cards if c["fsrs"]["status"] == "due"),
        "due_total": sum(1 for c in all_cards if c["fsrs"]["due"]),
        "scheduled": sum(1 for c in all_cards if c["fsrs"]["status"] == "scheduled"),
    }

    return {
        "today": today.isoformat(),
        "decks": decks,
        "cards": all_cards,
        "summary": summary,
    }


HTML_PAGE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>知识卡片复习器 · FSRS-5</title>
<style>
  :root {
    --bg: #f6f7f9;
    --surface: #ffffff;
    --surface-subtle: #f1f3f6;
    --text: #181c24;
    --text-muted: #5c6675;
    --border: #e2e6ed;
    --accent: #2563eb;
    --accent-soft: #eff6ff;
    --danger-bg: #fef2f2;
    --danger-border: #ef4444;
    --danger-text: #991b1b;
    --success-bg: #f0fdf4;
    --success-border: #22c55e;
    --success-text: #166534;
    --lv-basic-bg: #eff6ff; --lv-basic-fg: #1d4ed8;
    --lv-adv-bg: #f5f3ff;   --lv-adv-fg: #6d28d9;
    --lv-conf-bg: #fffbeb;  --lv-conf-fg: #b45309;
    --shadow: 0 8px 28px rgba(15, 23, 42, 0.06);
  }
  @media (prefers-color-scheme: dark) {
    :root:not([data-theme="light"]) {
      --bg: #111318;
      --surface: #181c23;
      --surface-subtle: #20252f;
      --text: #edf0f5;
      --text-muted: #98a2b3;
      --border: #2a313e;
      --accent: #60a5fa;
      --accent-soft: #172554;
      --danger-bg: #2a1517;
      --danger-border: #f87171;
      --danger-text: #fecaca;
      --success-bg: #11261a;
      --success-border: #4ade80;
      --success-text: #bbf7d0;
      --lv-basic-bg: #172554; --lv-basic-fg: #93c5fd;
      --lv-adv-bg: #2e1065;   --lv-adv-fg: #c4b5fd;
      --lv-conf-bg: #451a03;  --lv-conf-fg: #fcd34d;
      --shadow: 0 10px 30px rgba(0, 0, 0, 0.35);
    }
  }
  :root[data-theme="dark"] {
    --bg: #111318;
    --surface: #181c23;
    --surface-subtle: #20252f;
    --text: #edf0f5;
    --text-muted: #98a2b3;
    --border: #2a313e;
    --accent: #60a5fa;
    --accent-soft: #172554;
    --danger-bg: #2a1517;
    --danger-border: #f87171;
    --danger-text: #fecaca;
    --success-bg: #11261a;
    --success-border: #4ade80;
    --success-text: #bbf7d0;
    --lv-basic-bg: #172554; --lv-basic-fg: #93c5fd;
    --lv-adv-bg: #2e1065;   --lv-adv-fg: #c4b5fd;
    --lv-conf-bg: #451a03;  --lv-conf-fg: #fcd34d;
    --shadow: 0 10px 30px rgba(0, 0, 0, 0.35);
  }

  * { box-sizing: border-box; }
  body {
    margin: 0;
    font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Segoe UI", Roboto, sans-serif;
    background: var(--bg);
    color: var(--text);
    line-height: 1.65;
    min-height: 100vh;
    display: flex;
    flex-direction: column;
  }

  header {
    position: sticky;
    top: 0;
    z-index: 10;
    background: var(--surface);
    border-bottom: 1px solid var(--border);
    padding: 12px 24px;
  }
  .header-inner {
    max-width: 920px;
    margin: 0 auto;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 12px;
    justify-content: space-between;
  }
  .brand {
    display: flex;
    align-items: center;
    gap: 10px;
    font-weight: 700;
    font-size: 16px;
  }
  .brand-tag {
    font-size: 11px;
    font-weight: 600;
    padding: 2px 8px;
    border-radius: 999px;
    background: var(--accent-soft);
    color: var(--accent);
  }
  .controls {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
  }
  select, button.ctrl-btn {
    background: var(--surface-subtle);
    color: var(--text);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 6px 10px;
    font-size: 13px;
    cursor: pointer;
  }
  button.ctrl-btn:hover, select:hover { border-color: var(--accent); }
  .pill-group {
    display: inline-flex;
    background: var(--surface-subtle);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 2px;
  }
  .pill-group button {
    border: none;
    background: transparent;
    color: var(--text-muted);
    padding: 4px 10px;
    font-size: 13px;
    border-radius: 6px;
    cursor: pointer;
  }
  .pill-group button.active {
    background: var(--surface);
    color: var(--text);
    font-weight: 600;
    box-shadow: 0 1px 2px rgba(0,0,0,0.08);
  }

  main {
    flex: 1;
    width: 100%;
    max-width: 780px;
    margin: 24px auto 32px;
    padding: 0 20px;
  }

  .status-bar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 13px;
    color: var(--text-muted);
    margin-bottom: 10px;
  }
  .progress-track {
    height: 4px;
    background: var(--border);
    border-radius: 999px;
    overflow: hidden;
    margin-bottom: 20px;
  }
  .progress-fill {
    height: 100%;
    background: var(--accent);
    transition: width 0.25s ease;
  }

  .card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 16px;
    box-shadow: var(--shadow);
    padding: 28px 32px;
  }
  .card-meta {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    margin-bottom: 20px;
    font-size: 13px;
  }
  .meta-left { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
  .badge {
    display: inline-block;
    padding: 2px 9px;
    border-radius: 6px;
    font-size: 12px;
    font-weight: 600;
  }
  .badge-id { background: var(--surface-subtle); color: var(--text-muted); font-family: ui-monospace, SFMono-Regular, monospace; }
  .badge-basic { background: var(--lv-basic-bg); color: var(--lv-basic-fg); }
  .badge-adv { background: var(--lv-adv-bg); color: var(--lv-adv-fg); }
  .badge-conf { background: var(--lv-conf-bg); color: var(--lv-conf-fg); }
  .meta-right { color: var(--text-muted); font-size: 12px; }

  .question-label {
    font-size: 12px;
    font-weight: 600;
    letter-spacing: 0.04em;
    color: var(--text-muted);
    text-transform: uppercase;
    margin-bottom: 8px;
  }
  .question-box {
    font-size: 19px;
    font-weight: 500;
    line-height: 1.7;
    padding: 18px 20px;
    background: var(--surface-subtle);
    border-radius: 12px;
    margin-bottom: 24px;
  }
  .blank-slot {
    display: inline-block;
    min-width: 72px;
    border-bottom: 2px solid var(--accent);
    color: var(--accent);
    text-align: center;
    font-weight: 700;
    padding: 0 6px;
    margin: 0 2px;
  }

  .reveal-btn {
    width: 100%;
    padding: 14px 18px;
    border-radius: 10px;
    border: 1px solid var(--accent);
    background: var(--accent);
    color: #fff;
    font-size: 15px;
    font-weight: 600;
    cursor: pointer;
    transition: opacity 0.15s ease;
  }
  .reveal-btn:hover { opacity: 0.92; }

  .back-section { margin-top: 22px; border-top: 1px dashed var(--border); padding-top: 22px; }
  .answer-box {
    background: var(--success-bg);
    border-left: 4px solid var(--success-border);
    color: var(--success-text);
    padding: 14px 16px;
    border-radius: 8px;
    margin-bottom: 20px;
    font-size: 15px;
  }
  .answer-box .field-title { color: var(--success-text); margin-bottom: 4px; }

  .term-heading {
    font-size: 20px;
    font-weight: 700;
    margin: 0 0 14px;
  }
  .field-grid { display: flex; flex-direction: column; gap: 12px; }
  .field-item {
    padding: 12px 14px;
    border-radius: 10px;
    background: var(--surface-subtle);
    font-size: 14px;
  }
  .field-title {
    font-size: 12px;
    font-weight: 700;
    color: var(--text-muted);
    margin-bottom: 4px;
  }
  .field-misuse {
    background: var(--danger-bg);
    border-left: 4px solid var(--danger-border);
    color: var(--danger-text);
  }
  .field-misuse .field-title { color: var(--danger-text); }

  .tags { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 4px; }
  .tag {
    font-size: 12px;
    padding: 2px 9px;
    border-radius: 999px;
    background: var(--surface);
    border: 1px solid var(--border);
    color: var(--text);
  }

  .rating-bar {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 10px;
    margin-top: 24px;
  }
  .rate-btn {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 2px;
    padding: 11px 8px;
    border-radius: 10px;
    border: 1px solid var(--border);
    background: var(--surface-subtle);
    color: var(--text);
    cursor: pointer;
    transition: transform 0.08s ease, border-color 0.15s ease;
  }
  .rate-btn:hover { transform: translateY(-1px); border-color: var(--accent); }
  .rate-btn .r-label { font-size: 14px; font-weight: 700; }
  .rate-btn .r-ivl { font-size: 12px; color: var(--text-muted); }
  .rate-again:hover { border-color: #ef4444; }
  .rate-hard:hover  { border-color: #f59e0b; }
  .rate-good:hover  { border-color: #22c55e; }
  .rate-easy:hover  { border-color: #3b82f6; }

  .browse-nav {
    display: flex;
    justify-content: space-between;
    margin-top: 18px;
    gap: 10px;
  }

  .empty-state {
    text-align: center;
    padding: 56px 24px;
  }
  .empty-state h2 { margin: 0 0 8px; font-size: 22px; }
  .empty-state p { margin: 0 0 20px; color: var(--text-muted); font-size: 14px; }

  code {
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 0.9em;
    padding: 1px 5px;
    border-radius: 4px;
    background: rgba(127, 127, 127, 0.14);
  }

  footer {
    text-align: center;
    padding: 12px 16px 20px;
    font-size: 12px;
    color: var(--text-muted);
  }
  kbd {
    display: inline-block;
    padding: 1px 5px;
    font-size: 11px;
    font-family: ui-monospace, SFMono-Regular, monospace;
    border: 1px solid var(--border);
    border-radius: 4px;
    background: var(--surface);
    color: var(--text);
  }
  .toast {
    position: fixed;
    bottom: 24px;
    right: 24px;
    background: var(--text);
    color: var(--surface);
    padding: 8px 14px;
    border-radius: 8px;
    font-size: 13px;
    opacity: 0;
    pointer-events: none;
    transition: opacity 0.2s ease;
  }
  .toast.show { opacity: 0.92; }
</style>
</head>
<body>
<header>
  <div class="header-inner">
    <div class="brand">
      <span>知识卡片复习器</span>
      <span class="brand-tag">FSRS-5</span>
    </div>
    <div class="controls">
      <select id="deckFilter" title="按卡组筛选"></select>
      <div class="pill-group" id="levelFilter">
        <button data-level="all" class="active">全部</button>
        <button data-level="基础">基础</button>
        <button data-level="进阶">进阶</button>
        <button data-level="易混">易混</button>
      </div>
      <div class="pill-group" id="modeFilter">
        <button data-mode="due" class="active">今日到期</button>
        <button data-mode="all">全量浏览</button>
      </div>
      <button class="ctrl-btn" id="reloadBtn" title="热重载 cards/*.md (R)">刷新</button>
      <button class="ctrl-btn" id="themeBtn" title="切换明暗主题">明/暗</button>
    </div>
  </div>
</header>

<main>
  <div class="status-bar">
    <span id="statusLeft">加载中...</span>
    <span id="statusRight"></span>
  </div>
  <div class="progress-track"><div class="progress-fill" id="progressFill" style="width:0%"></div></div>
  <div id="cardStage"></div>
</main>

<footer>
  快捷键：<kbd>Space</kbd> 翻面 &nbsp;·&nbsp; <kbd>1</kbd> 重来 <kbd>2</kbd> 困难 <kbd>3</kbd> 良好 <kbd>4</kbd> 简单 &nbsp;·&nbsp; <kbd>←</kbd>/<kbd>→</kbd> 浏览切换 &nbsp;·&nbsp; <kbd>R</kbd> 热重载 Markdown
</footer>
<div class="toast" id="toast"></div>

<script>
const state = {
  payload: null,
  deck: "all",
  level: "all",
  mode: "due",
  queue: [],
  index: 0,
  flipped: false,
  reviewedThisSession: 0,
  submitting: false,
};

function escapeHtml(str) {
  return (str || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function renderInline(str, highlightBlanks = false) {
  let html = escapeHtml(str);
  if (highlightBlanks) {
    html = html.replace(/`_{3,}`|_{3,}/g, '<span class="blank-slot">____</span>');
  }
  html = html.replace(/`([^`]+)`/g, "<code>$1</code>");
  html = html.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
  html = html.replace(/\n/g, "<br/>");
  return html;
}

function showToast(msg) {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.classList.add("show");
  clearTimeout(el._timer);
  el._timer = setTimeout(() => el.classList.remove("show"), 1800);
}

function levelBadgeClass(level) {
  if (level === "基础") return "badge-basic";
  if (level === "进阶") return "badge-adv";
  if (level === "易混") return "badge-conf";
  return "badge-id";
}

function buildQueue() {
  if (!state.payload) return;
  const filtered = state.payload.cards.filter((c) => {
    if (state.deck !== "all" && c.deck_slug !== state.deck) return false;
    if (state.level !== "all" && c.level !== state.level) return false;
    if (state.mode === "due" && !c.fsrs.due) return false;
    return true;
  });
  state.queue = filtered;
  if (state.index >= state.queue.length) state.index = 0;
  state.flipped = false;
  render();
}

function renderDeckOptions() {
  const sel = document.getElementById("deckFilter");
  const current = state.deck;
  sel.innerHTML = `<option value="all">全部卡组 (${state.payload.summary.total})</option>`;
  for (const d of state.payload.decks) {
    const opt = document.createElement("option");
    opt.value = d.slug;
    opt.textContent = `${d.title} (${d.due_count}/${d.count})`;
    sel.appendChild(opt);
  }
  sel.value = [...sel.options].some((o) => o.value === current) ? current : "all";
  state.deck = sel.value;
}

function render() {
  const stage = document.getElementById("cardStage");
  const s = state.payload.summary;
  const totalInQueue = state.queue.length;

  document.getElementById("statusLeft").textContent =
    state.mode === "due"
      ? `当前队列待复习：${totalInQueue} 张（新卡 ${s.new} · 到期 ${s.due} · 本次已完成 ${state.reviewedThisSession}）`
      : `全量浏览模式：第 ${totalInQueue ? state.index + 1 : 0} / ${totalInQueue} 张`;

  document.getElementById("statusRight").textContent = `日期 ${state.payload.today}`;

  const denom = state.mode === "due" ? (totalInQueue + state.reviewedThisSession) : totalInQueue;
  const pct = denom === 0 ? 100 : Math.round(((state.mode === "due" ? state.reviewedThisSession : state.index + 1) / denom) * 100);
  document.getElementById("progressFill").style.width = `${Math.min(100, pct)}%`;

  if (totalInQueue === 0) {
    stage.innerHTML = `
      <div class="card empty-state">
        <h2>${state.mode === "due" ? "今日到期卡片已全部清空" : "当前筛选条件下暂无卡片"}</h2>
        <p>${state.mode === "due" ? "所有到期与新卡片均已由 FSRS-5 排入下次复习周期。" : "可以切换其他卡组或分层，或在 cards/ 下新增 Markdown 卡组。"}</p>
        ${state.mode === "due" ? '<button class="ctrl-btn" onclick="switchMode(\'all\')">切换到全量浏览</button>' : ""}
      </div>`;
    return;
  }

  const card = state.queue[state.index];
  const f = card.fsrs;
  const fsrsMeta = f.status === "new"
    ? "新卡 · 未复习"
    : `已复习 ${f.reps} 次 · 下次 ${f.next_review} · S=${f.stability}`;

  const relatedHtml = (card.related_list || [])
    .map((t) => `<span class="tag">${escapeHtml(t)}</span>`)
    .join("");

  const backHtml = state.flipped ? `
    <div class="back-section">
      <div class="answer-box">
        <div class="field-title">参考答案</div>
        <div>${renderInline(card.answer || "（未填写答案）")}</div>
      </div>

      <h2 class="term-heading">${escapeHtml(card.term)}</h2>
      <div class="field-grid">
        <div class="field-item">
          <div class="field-title">一句话定义</div>
          <div>${renderInline(card.definition)}</div>
        </div>
        <div class="field-item">
          <div class="field-title">关键机制 / 公式</div>
          <div>${renderInline(card.mechanism)}</div>
        </div>
        <div class="field-item">
          <div class="field-title">具体例子</div>
          <div>${renderInline(card.example)}</div>
        </div>
        <div class="field-item field-misuse">
          <div class="field-title">常见误用（避坑边界）</div>
          <div>${renderInline(card.misuse)}</div>
        </div>
        ${relatedHtml ? `
        <div class="field-item">
          <div class="field-title">关联概念</div>
          <div class="tags">${relatedHtml}</div>
        </div>` : ""}
      </div>

      <div class="rating-bar">
        <button class="rate-btn rate-again" onclick="submitReview('again')">
          <span class="r-label">1 · 重来</span>
          <span class="r-ivl">${f.previews.again} 天后</span>
        </button>
        <button class="rate-btn rate-hard" onclick="submitReview('hard')">
          <span class="r-label">2 · 困难</span>
          <span class="r-ivl">${f.previews.hard} 天后</span>
        </button>
        <button class="rate-btn rate-good" onclick="submitReview('good')">
          <span class="r-label">3 · 良好</span>
          <span class="r-ivl">${f.previews.good} 天后</span>
        </button>
        <button class="rate-btn rate-easy" onclick="submitReview('easy')">
          <span class="r-label">4 · 简单</span>
          <span class="r-ivl">${f.previews.easy} 天后</span>
        </button>
      </div>
    </div>
  ` : `<button class="reveal-btn" onclick="flipCard()">显示答案与卡片详情（Space）</button>`;

  const navHtml = state.mode === "all" && totalInQueue > 1 ? `
    <div class="browse-nav">
      <button class="ctrl-btn" onclick="stepCard(-1)">← 上一张</button>
      <button class="ctrl-btn" onclick="stepCard(1)">下一张 →</button>
    </div>` : "";

  stage.innerHTML = `
    <div class="card">
      <div class="card-meta">
        <div class="meta-left">
          <span class="badge badge-id">${escapeHtml(card.id)}</span>
          <span class="badge ${levelBadgeClass(card.level)}">${escapeHtml(card.level)}</span>
          <span style="color:var(--text-muted)">${escapeHtml(card.deck_title)}</span>
        </div>
        <div class="meta-right">${escapeHtml(fsrsMeta)}</div>
      </div>

      <div class="question-label">主动回忆自测</div>
      <div class="question-box">${renderInline(card.question || card.term, true)}</div>
      ${backHtml}
      ${navHtml}
    </div>`;
}

function flipCard() {
  if (!state.queue.length || state.flipped) return;
  state.flipped = true;
  render();
}

function stepCard(delta) {
  if (!state.queue.length) return;
  state.index = (state.index + delta + state.queue.length) % state.queue.length;
  state.flipped = false;
  render();
}

function switchMode(mode) {
  state.mode = mode;
  document.querySelectorAll("#modeFilter button").forEach((b) => {
    b.classList.toggle("active", b.dataset.mode === mode);
  });
  state.index = 0;
  buildQueue();
}

async function submitReview(rating) {
  if (state.submitting || !state.queue.length) return;
  state.submitting = true;
  const card = state.queue[state.index];
  try {
    const res = await fetch("/api/review", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        deck_slug: card.deck_slug,
        card_id: card.id,
        rating,
      }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "提交失败");
    state.reviewedThisSession += 1;
    showToast(`${card.id} 已记录 (${rating}) · 下次复习 ${data.next_review} (+${data.interval}天)`);
    await loadCards(false);
  } catch (err) {
    showToast("保存失败：" + err.message);
  } finally {
    state.submitting = false;
  }
}

async function loadCards(notify = false) {
  const res = await fetch("/api/cards");
  state.payload = await res.json();
  renderDeckOptions();
  buildQueue();
  if (notify) showToast("已热重载 cards/*.md");
}

document.getElementById("deckFilter").addEventListener("change", (e) => {
  state.deck = e.target.value;
  state.index = 0;
  buildQueue();
});
document.querySelectorAll("#levelFilter button").forEach((btn) => {
  btn.addEventListener("click", () => {
    state.level = btn.dataset.level;
    document.querySelectorAll("#levelFilter button").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    state.index = 0;
    buildQueue();
  });
});
document.querySelectorAll("#modeFilter button").forEach((btn) => {
  btn.addEventListener("click", () => switchMode(btn.dataset.mode));
});
document.getElementById("reloadBtn").addEventListener("click", () => loadCards(true));
document.getElementById("themeBtn").addEventListener("click", () => {
  const cur = document.documentElement.getAttribute("data-theme");
  const next = cur === "dark" ? "light" : "dark";
  document.documentElement.setAttribute("data-theme", next);
  localStorage.setItem("card-theme", next);
});

const savedTheme = localStorage.getItem("card-theme");
if (savedTheme) document.documentElement.setAttribute("data-theme", savedTheme);

document.addEventListener("keydown", (e) => {
  if (e.target.tagName === "INPUT" || e.target.tagName === "TEXTAREA" || e.target.tagName === "SELECT") return;
  if (e.code === "Space") {
    e.preventDefault();
    flipCard();
  } else if (state.flipped && ["1", "2", "3", "4"].includes(e.key)) {
    const map = { "1": "again", "2": "hard", "3": "good", "4": "easy" };
    submitReview(map[e.key]);
  } else if (e.key === "r" || e.key === "R") {
    loadCards(true);
  } else if (state.mode === "all" && e.key === "ArrowRight") {
    stepCard(1);
  } else if (state.mode === "all" && e.key === "ArrowLeft") {
    stepCard(-1);
  }
});

loadCards();
</script>
</body>
</html>
"""


class CardReviewHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:
        # 保持终端输出清爽
        return

    def _send_json(self, data: dict, status: int = HTTPStatus.OK) -> None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path == "/" or self.path.startswith("/?"):
            body = HTML_PAGE.encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if self.path.startswith("/api/cards"):
            self._send_json(load_all_payload())
            return

        self._send_json({"error": "Not Found"}, HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        if self.path != "/api/review":
            self._send_json({"error": "Not Found"}, HTTPStatus.NOT_FOUND)
            return

        length = int(self.headers.get("Content-Length", "0"))
        try:
            raw = self.rfile.read(length).decode("utf-8")
            body = json.loads(raw) if raw else {}
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._send_json({"error": "非法 JSON 请求体"}, HTTPStatus.BAD_REQUEST)
            return

        deck_slug = str(body.get("deck_slug") or "").strip()
        card_id = str(body.get("card_id") or "").strip()
        rating = str(body.get("rating") or "").strip()

        if not deck_slug or not card_id or rating not in ms.RATING_MAP:
            self._send_json(
                {"error": "参数错误，需要 deck_slug / card_id / rating(again|hard|good|easy)"},
                HTTPStatus.BAD_REQUEST,
            )
            return

        res = ms.record_fsrs_review(f"card:{deck_slug}", card_id, rating)
        self._send_json({"ok": True, **res})


def main() -> None:
    parser = argparse.ArgumentParser(description="知识卡片本地 FSRS-5 复习器")
    parser.add_argument("--host", default="127.0.0.1", help="监听地址（默认 127.0.0.1）")
    parser.add_argument("--port", type=int, default=8765, help="监听端口（默认 8765）")
    parser.add_argument("--no-open", action="store_true", help="启动时不自动打开浏览器")
    args = parser.parse_args()

    server = ThreadingHTTPServer((args.host, args.port), CardReviewHandler)
    url = f"http://{args.host}:{args.port}"
    print(f"📚 知识卡片复习器已启动: {url}")
    print(f"   卡片目录: {CARDS_DIR}")
    print(f"   FSRS 库 : {ms.FSRS_DB_PATH}")
    print("   按 Ctrl+C 退出")

    if not args.no_open:
        webbrowser.open(url)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止知识卡片复习器。")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
