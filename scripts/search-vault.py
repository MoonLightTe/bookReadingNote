#!/usr/bin/env python3
"""
search-vault.py - 零依赖本地知识库全文检索引擎 (SQLite FTS5 + BM25 + CJK 分词)
索引文件落盘在 .cache/vault-index.db（已加入 .gitignore，不污染 Git）。

用法:
  python3 scripts/search-vault.py index [--include-archive]
  python3 scripts/search-vault.py query "分布式 一致性" [--scope all|books|topics|tasks] [--top 8] [--json]
"""

import argparse
import json
import pathlib
import re
import sqlite3
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
CACHE_DIR = ROOT / ".cache"
DB_PATH = CACHE_DIR / "vault-index.db"

SCOPE_DIRS = {
    "books": ["books"],
    "topics": ["topics"],
    "tasks": ["learning-tasks"],
    "reading": ["reading"],
    "all": ["books", "topics", "learning-tasks", "reading"],
}

EXCLUDE_DIRS = {".git", "node_modules", ".agents", ".gemini", ".cache", "__pycache__", "references"}
CJK_RUN_RE = re.compile(r"[\u4e00-\u9fff]+")
WORD_RE = re.compile(r"[A-Za-z0-9_+#.-]+|[\u4e00-\u9fff]+")
TITLE_RE = re.compile(r"^#\s+(.+)$", re.MULTILINE)


def tokenize_for_fts(text: str) -> str:
    """将文本预处理为适合 SQLite FTS5 unicode61 的中英混合 token 流（中文单字+双字 bigram）。"""
    tokens: list[str] = []
    for m in WORD_RE.finditer(text):
        seg = m.group(0)
        if CJK_RUN_RE.fullmatch(seg):
            # 保留单字和双字 bigram，兼顾精准词组与短词召回
            if len(seg) == 1:
                tokens.append(seg)
            else:
                for i in range(len(seg)):
                    tokens.append(seg[i])
                    if i + 1 < len(seg):
                        tokens.append(seg[i : i + 2])
        else:
            tokens.append(seg.lower())
    return " ".join(tokens)


def build_fts_query(raw_query: str) -> str:
    """将用户输入转为安全的 FTS5 查询表达式。"""
    terms: list[str] = []
    for part in raw_query.strip().split():
        for m in WORD_RE.finditer(part):
            seg = m.group(0)
            if CJK_RUN_RE.fullmatch(seg):
                if len(seg) == 1:
                    terms.append(f'"{seg}"')
                else:
                    # 优先用相邻双字 bigram 做 AND 匹配，精度高
                    bigrams = [f'"{seg[i:i+2]}"' for i in range(len(seg) - 1)]
                    terms.append("(" + " AND ".join(bigrams) + ")")
            else:
                safe = seg.lower().replace('"', "")
                if safe:
                    terms.append(f'"{safe}"')
    return " AND ".join(terms) if terms else '""'


def detect_scope(rel_path: pathlib.Path) -> str:
    top = rel_path.parts[0] if rel_path.parts else ""
    if top == "books":
        return "books"
    if top == "topics":
        return "topics"
    if top == "learning-tasks":
        return "tasks"
    if top == "reading":
        return "reading"
    if top == "archive":
        return "archive"
    return "root"


def extract_title(text: str, fallback: str) -> str:
    m = TITLE_RE.search(text)
    return m.group(1).strip() if m else fallback


def init_db(conn: sqlite3.Connection) -> None:
    conn.execute("DROP TABLE IF EXISTS docs")
    conn.execute("DROP TABLE IF EXISTS docs_fts")
    conn.execute(
        """
        CREATE TABLE docs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            path TEXT UNIQUE NOT NULL,
            scope TEXT NOT NULL,
            title TEXT NOT NULL,
            raw_content TEXT NOT NULL,
            mtime REAL NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE VIRTUAL TABLE docs_fts USING fts5(
            path,
            title_tokens,
            body_tokens,
            content='',
            tokenize='unicode61'
        )
        """
    )


def cmd_index(include_archive: bool = False, quiet: bool = False) -> int:
    t0 = time.perf_counter()
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    init_db(conn)

    scan_dirs = list(SCOPE_DIRS["all"])
    if include_archive:
        scan_dirs.append("archive")

    count = 0
    for d in scan_dirs:
        base = ROOT / d
        if not base.exists():
            continue
        for md in sorted(base.rglob("*.md")):
            rel = md.relative_to(ROOT)
            if any(part in EXCLUDE_DIRS for part in rel.parts):
                continue
            raw = md.read_text(encoding="utf-8", errors="ignore")
            title = extract_title(raw, md.stem)
            scope = detect_scope(rel)
            mtime = md.stat().st_mtime

            cur = conn.execute(
                "INSERT INTO docs (path, scope, title, raw_content, mtime) VALUES (?, ?, ?, ?, ?)",
                (str(rel), scope, title, raw, mtime),
            )
            doc_id = cur.lastrowid
            conn.execute(
                "INSERT INTO docs_fts (rowid, path, title_tokens, body_tokens) VALUES (?, ?, ?, ?)",
                (doc_id, str(rel), tokenize_for_fts(title), tokenize_for_fts(raw)),
            )
            count += 1

    conn.commit()
    conn.close()
    elapsed_ms = (time.perf_counter() - t0) * 1000
    if not quiet:
        print(f"✅ 索引构建完成: 共索引 {count} 篇 Markdown 文档 ({elapsed_ms:.1f} ms) -> {DB_PATH.relative_to(ROOT)}")
    return 0


def find_best_snippet(raw: str, query: str) -> tuple[int, str]:
    keywords = [m.group(0).lower() for m in WORD_RE.finditer(query)]
    lines = raw.splitlines()
    best_line = 1
    best_score = -1
    for idx, line in enumerate(lines, start=1):
        low = line.lower()
        score = sum(1 for kw in keywords if kw in low)
        if score > best_score:
            best_score = score
            best_line = idx
    snippet = lines[best_line - 1].strip() if lines else ""
    if len(snippet) > 140:
        snippet = snippet[:137] + "..."
    return best_line, snippet


def cmd_query(query: str, scope: str = "all", top: int = 8, as_json: bool = False) -> int:
    if not DB_PATH.exists():
        cmd_index(include_archive=False, quiet=as_json)

    fts_expr = build_fts_query(query)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    sql = """
        SELECT d.path, d.scope, d.title, d.raw_content,
               bm25(docs_fts, 0.5, 3.0, 1.0) AS rank
        FROM docs_fts
        JOIN docs d ON d.id = docs_fts.rowid
        WHERE docs_fts MATCH ?
    """
    params: list = [fts_expr]
    if scope != "all":
        sql += " AND d.scope = ?"
        params.append(scope)
    sql += " ORDER BY rank LIMIT ?"
    params.append(top)

    try:
        rows = conn.execute(sql, params).fetchall()
    except sqlite3.OperationalError as exc:
        print(f"查询语法错误: {exc}", file=sys.stderr)
        conn.close()
        return 1

    results = []
    for r in rows:
        line_no, snippet = find_best_snippet(r["raw_content"], query)
        results.append(
            {
                "path": r["path"],
                "scope": r["scope"],
                "title": r["title"],
                "line": line_no,
                "snippet": snippet,
                "score": round(-float(r["rank"]), 3),
            }
        )
    conn.close()

    if as_json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
        return 0

    if not results:
        print(f"未命中任何文档 (query={query!r}, scope={scope})。可尝试运行 `python3 scripts/search-vault.py index` 刷新索引。")
        return 0

    print(f"🔍 检索结果 ({len(results)} 条 | query={query!r} | scope={scope}):\n")
    for idx, item in enumerate(results, start=1):
        print(f"{idx}. [{item['scope']}] {item['title']}")
        print(f"   📄 {item['path']}:{item['line']}  (BM25={item['score']})")
        if item["snippet"]:
            print(f"   💬 {item['snippet']}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="零依赖本地知识库全文检索引擎 (SQLite FTS5)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_idx = sub.add_parser("index", help="重建本地全文检索索引")
    p_idx.add_argument("--include-archive", action="store_true", help="是否同时索引 archive/ 历史归档")

    p_q = sub.add_parser("query", help="执行 BM25 全文检索")
    p_q.add_argument("text", help="搜索关键词（支持中英文混合、空格分隔多词）")
    p_q.add_argument("--scope", choices=["all", "books", "topics", "tasks", "reading"], default="all")
    p_q.add_argument("--top", type=int, default=8, help="返回条数上限")
    p_q.add_argument("--json", action="store_true", help="以 JSON 格式输出")

    args = parser.parse_args()
    if args.cmd == "index":
        return cmd_index(include_archive=args.include_archive)
    return cmd_query(args.text, scope=args.scope, top=args.top, as_json=args.json)


if __name__ == "__main__":
    sys.exit(main())
