#!/usr/bin/env python3
"""
lint-vault.py - 知识库全量健康体检脚本 (Vault Hard Enforcement Linter)
检查项目:
  1. Markdown 本地相对链接有效性（自动排除代码块、.templates 与 archive）
  2. books/ 正式笔记 YAML Frontmatter 必填字段
  3. learning-tasks/*/study-state.yaml Schema 规范与 WIP 上限检查
  4. 调用 scripts/lint-mermaid.py 检查全库 Mermaid 语法合规性

用法:
  python3 scripts/lint-vault.py [--skip-mermaid]
"""

import argparse
import pathlib
import re
import subprocess
import sys

try:
    import yaml
except ImportError:
    print("错误: 缺少 PyYAML 库，请运行 pip3 install pyyaml", file=sys.stderr)
    sys.exit(1)

ROOT = pathlib.Path(__file__).resolve().parent.parent
EXCLUDE_DIRS = {".git", "node_modules", ".agents", ".gemini", ".templates", "archive", ".cache", "__pycache__"}
VALID_PROJECT_STATUS = {"active", "paused", "completed"}
VALID_NODE_STATUS = {"locked", "ready", "in_progress", "mastered"}
WIP_LIMIT = 2

FENCED_CODE_RE = re.compile(r"```[\s\S]*?```", re.MULTILINE)
INLINE_CODE_RE = re.compile(r"`[^`\n]+`")
MD_LINK_RE = re.compile(r"!?\[([^\]]*)\]\(([^)]+)\)")


def is_excluded(path: pathlib.Path) -> bool:
    rel_parts = path.relative_to(ROOT).parts
    return any(part in EXCLUDE_DIRS for part in rel_parts)


def check_broken_links() -> list[str]:
    errors = []
    for md in sorted(ROOT.rglob("*.md")):
        if is_excluded(md):
            continue
        raw = md.read_text(encoding="utf-8", errors="ignore")
        cleaned = FENCED_CODE_RE.sub("", raw)
        cleaned = INLINE_CODE_RE.sub("", cleaned)

        for m in MD_LINK_RE.finditer(cleaned):
            target = m.group(2).strip()
            # 去掉可选 title，例如 (path.md "title")
            if " " in target and not (md.parent / target).exists():
                target = target.split()[0]
            target = target.split("#")[0].strip()
            if not target or target.startswith(("http://", "https://", "mailto:", "file://", "data:")):
                continue
            resolved = (md.parent / target).resolve()
            if not resolved.exists():
                rel_src = md.relative_to(ROOT)
                errors.append(f"[断链] {rel_src} -> {target}")
    return errors


def parse_frontmatter(text: str) -> dict | None:
    if not text.startswith("---\n") and not text.startswith("---\r\n"):
        return None
    parts = re.split(r"^---\s*$", text, maxsplit=2, flags=re.MULTILINE)
    if len(parts) < 3:
        return None
    try:
        data = yaml.safe_load(parts[1])
        return data if isinstance(data, dict) else None
    except yaml.YAMLError:
        return None


def check_book_frontmatter() -> list[str]:
    errors = []
    books_dir = ROOT / "books"
    if not books_dir.exists():
        return errors

    for md in sorted(books_dir.rglob("*.md")):
        if is_excluded(md) or "references" in md.parts:
            continue
        text = md.read_text(encoding="utf-8", errors="ignore")
        fm = parse_frontmatter(text)
        rel = md.relative_to(ROOT)
        if fm is None:
            errors.append(f"[Frontmatter缺失] {rel} 未包含合法 YAML Frontmatter")
            continue

        if md.name == "guide.md":
            required = ("title", "category", "status")
        elif md.name.startswith("ch"):
            required = ("book", "chapter", "category", "status")
        else:
            required = ("category",)

        missing = [k for k in required if not fm.get(k)]
        if missing:
            errors.append(f"[Frontmatter缺字段] {rel} 缺少: {', '.join(missing)}")
    return errors


def check_study_states() -> tuple[list[str], list[str]]:
    errors = []
    warnings = []
    active_tasks = []

    for sf in sorted((ROOT / "learning-tasks").glob("*/study-state.yaml")):
        rel = sf.relative_to(ROOT)
        try:
            data = yaml.safe_load(sf.read_text(encoding="utf-8"))
        except yaml.YAMLError as exc:
            errors.append(f"[YAML语法错误] {rel}: {exc}")
            continue

        if not isinstance(data, dict):
            errors.append(f"[Schema错误] {rel} 根节点必须为映射对象")
            continue

        if not data.get("topic"):
            errors.append(f"[Schema缺字段] {rel} 缺少 topic")

        p_status = data.get("project_status")
        if p_status not in VALID_PROJECT_STATUS:
            errors.append(
                f"[Schema缺字段] {rel} 缺少合法 project_status (期望: {'|'.join(sorted(VALID_PROJECT_STATUS))})"
            )
        elif p_status == "active":
            active_tasks.append(sf.parent.name)

        nodes = data.get("nodes")
        if not isinstance(nodes, list) or len(nodes) == 0:
            errors.append(f"[Schema错误] {rel} 缺少非空 nodes 列表")
            continue

        seen_ids = set()
        for idx, node in enumerate(nodes):
            if not isinstance(node, dict):
                errors.append(f"[Schema错误] {rel} nodes[{idx}] 必须为对象")
                continue
            nid = node.get("id")
            if not nid:
                errors.append(f"[Schema错误] {rel} nodes[{idx}] 缺少 id")
            elif nid in seen_ids:
                errors.append(f"[Schema错误] {rel} 存在重复节点 id: {nid}")
            else:
                seen_ids.add(nid)

            if not node.get("title"):
                errors.append(f"[Schema错误] {rel} 节点 {nid or idx} 缺少 title")
            n_status = node.get("status")
            if n_status not in VALID_NODE_STATUS:
                errors.append(f"[Schema错误] {rel} 节点 {nid or idx} status 非法: {n_status}")

        for node in nodes:
            for prereq in node.get("prereqs", []) or []:
                if prereq not in seen_ids:
                    errors.append(f"[DAG依赖断裂] {rel} 节点 {node.get('id')} 依赖不存在节点 {prereq}")

    if len(active_tasks) > WIP_LIMIT:
        warnings.append(
            f"[WIP超限] 当前有 {len(active_tasks)} 个 active 任务 ({', '.join(active_tasks)})，超过上限 {WIP_LIMIT}"
        )

    return errors, warnings


def check_mermaid() -> list[str]:
    linter = ROOT / "scripts" / "lint-mermaid.py"
    if not linter.exists():
        return []
    proc = subprocess.run(
        [sys.executable, str(linter)],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        out = (proc.stdout + "\n" + proc.stderr).strip()
        return [f"[Mermaid违规]\n{out}"]
    return []


def main() -> int:
    parser = argparse.ArgumentParser(description="知识库全量健康体检脚本")
    parser.add_argument("--skip-mermaid", action="store_true", help="跳过 Mermaid 语法检查")
    args = parser.parse_args()

    errors: list[str] = []
    warnings: list[str] = []

    errors.extend(check_broken_links())
    errors.extend(check_book_frontmatter())
    st_err, st_warn = check_study_states()
    errors.extend(st_err)
    warnings.extend(st_warn)

    if not args.skip_mermaid:
        errors.extend(check_mermaid())

    if warnings:
        print("⚠️  体检告警:")
        for w in warnings:
            print(f"  - {w}")

    if errors:
        print(f"❌ 知识库体检未通过，发现 {len(errors)} 项问题:")
        for e in errors:
            print(f"  - {e}")
        return 1

    print("✅ 知识库全量体检通过（断链 0、Frontmatter 合规、study-state Schema 一致、Mermaid 合规）。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
