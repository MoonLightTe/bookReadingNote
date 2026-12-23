#!/usr/bin/env python3
"""
mastery_state.py - 硬核学习规划器状态流转引擎 (v2.1 · WIP 限流 + FSRS-5 + 本地 SQLite 解耦)

架构原则:
  - 静态结构（DAG 拓扑、节点通关状态、project_status）保留在 study-state.yaml（进 Git）。
  - 高频动态复习状态（FSRS Stability / Difficulty / Due Date / 复习日志）落盘在
    .cache/fsrs-state.db（已加入 .gitignore，避免每次复习污染 Git diff）。

用法:
  python3 scripts/mastery_state.py status [--all | --due] [--file <path>]
  python3 scripts/mastery_state.py activate <task-name> [--force]
  python3 scripts/mastery_state.py pause <task-name>
  python3 scripts/mastery_state.py start <node-id> [--file <path>]
  python3 scripts/mastery_state.py pass <node-id> [--file <path>]
  python3 scripts/mastery_state.py fail <node-id> --weak "<weak_point>" [--file <path>]
  python3 scripts/mastery_state.py review <node-id> [--rating again|hard|good|easy] [--file <path>]
"""

import argparse
import datetime
import math
import pathlib
import re
import sqlite3
import sys

try:
    import yaml
except ImportError:
    print("错误: 缺少 PyYAML 库，请运行 pip3 install pyyaml", file=sys.stderr)
    sys.exit(1)

ROOT = pathlib.Path(__file__).resolve().parent.parent
TASKS_DIR = ROOT / "learning-tasks"
CACHE_DIR = ROOT / ".cache"
FSRS_DB_PATH = CACHE_DIR / "fsrs-state.db"
WIP_LIMIT = 2

# ---------------------------------------------------------------------------
# FSRS-5 极简纯标准库实现 (目标保留率 R = 0.90)
# 参考 FSRS-5 默认权重 w0..w18，零第三方依赖
# ---------------------------------------------------------------------------
FSRS_W = (
    0.40255, 1.18385, 3.173, 15.69105,  # w0-w3: 初始稳定性 (Again, Hard, Good, Easy)
    7.1949, 0.5345, 1.4604, 0.0046,     # w4-w7: 初始难度与难度均值回归
    1.54575, 0.1192, 1.01925,           # w8-w10: 回忆成功稳定性增长
    1.9395, 0.11, 0.29605, 2.2698,      # w11-w14: 遗忘后稳定性重置
    0.2315, 2.9898,                     # w15-w16: Hard 惩罚 / Easy 奖励
    0.51655, 0.6621,                    # w17-w18: 短期复习参数
)
DESIRED_RETENTION = 0.90
RATING_MAP = {"again": 1, "hard": 2, "good": 3, "easy": 4}
FSRS_DECAY = -0.5
FSRS_FACTOR = 19.0 / 81.0  # (0.9 ** (1 / -0.5) - 1)


def fsrs_retrievability(elapsed_days: float, stability: float) -> float:
    if stability <= 0:
        return 0.0
    return (1.0 + FSRS_FACTOR * max(0.0, elapsed_days) / stability) ** FSRS_DECAY


def fsrs_next_interval(stability: float, retention: float = DESIRED_RETENTION) -> int:
    ivl = (stability / FSRS_FACTOR) * (retention ** (1.0 / FSRS_DECAY) - 1.0)
    return max(1, min(365, round(ivl)))


def fsrs_schedule(
    rating_str: str,
    stability: float | None = None,
    difficulty: float | None = None,
    elapsed_days: float = 0.0,
) -> tuple[float, float, int]:
    """返回 (new_stability, new_difficulty, next_interval_days)。"""
    g = RATING_MAP[rating_str]
    w = FSRS_W

    if stability is None or difficulty is None:
        # 首次进入 FSRS 调度
        s_new = w[g - 1]
        d_new = w[4] - math.exp(w[5] * (g - 1)) + 1.0
        d_new = max(1.0, min(10.0, d_new))
        return round(s_new, 3), round(d_new, 3), fsrs_next_interval(s_new)

    r = fsrs_retrievability(elapsed_days, stability)
    # 更新难度（含向初始 Good 难度的均值回归）
    d0_good = w[4] - math.exp(w[5] * 2) + 1.0
    d_next = difficulty - w[6] * (g - 3)
    d_new = w[7] * d0_good + (1.0 - w[7]) * d_next
    d_new = max(1.0, min(10.0, d_new))

    if g == 1:
        # Again: 遗忘后重算稳定性
        s_new = (
            w[11]
            * (d_new ** -w[12])
            * ((stability + 1.0) ** w[13] - 1.0)
            * math.exp(w[14] * (1.0 - r))
        )
        s_new = max(0.1, min(stability, s_new))
    else:
        hard_penalty = w[15] if g == 2 else 1.0
        easy_bonus = w[16] if g == 4 else 1.0
        s_inc = (
            math.exp(w[8])
            * (11.0 - d_new)
            * (stability ** -w[9])
            * (math.exp(w[10] * (1.0 - r)) - 1.0)
            * hard_penalty
            * easy_bonus
        )
        s_new = stability * (1.0 + s_inc)

    return round(s_new, 3), round(d_new, 3), fsrs_next_interval(s_new)


# ---------------------------------------------------------------------------
# 本地 SQLite FSRS 状态存储 (.cache/fsrs-state.db)
# ---------------------------------------------------------------------------
def get_fsrs_conn() -> sqlite3.Connection:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(FSRS_DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS card_state (
            card_key TEXT PRIMARY KEY,
            task_name TEXT NOT NULL,
            node_id TEXT NOT NULL,
            stability REAL NOT NULL,
            difficulty REAL NOT NULL,
            reps INTEGER NOT NULL DEFAULT 0,
            lapses INTEGER NOT NULL DEFAULT 0,
            last_review TEXT NOT NULL,
            next_review TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS review_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            card_key TEXT NOT NULL,
            reviewed_at TEXT NOT NULL,
            rating TEXT NOT NULL,
            interval_days INTEGER NOT NULL,
            stability REAL NOT NULL,
            difficulty REAL NOT NULL
        )
        """
    )
    return conn


def get_card_state(conn: sqlite3.Connection, task_name: str, node_id: str) -> sqlite3.Row | None:
    card_key = f"{task_name}:{node_id}"
    return conn.execute("SELECT * FROM card_state WHERE card_key = ?", (card_key,)).fetchone()


def record_fsrs_review(task_name: str, node_id: str, rating: str) -> dict:
    today = datetime.date.today()
    card_key = f"{task_name}:{node_id}"
    conn = get_fsrs_conn()
    row = conn.execute("SELECT * FROM card_state WHERE card_key = ?", (card_key,)).fetchone()

    if row is None:
        s_new, d_new, ivl = fsrs_schedule(rating)
        reps = 1
        lapses = 1 if rating == "again" else 0
    else:
        last_dt = datetime.date.fromisoformat(row["last_review"])
        elapsed = max(0, (today - last_dt).days)
        s_new, d_new, ivl = fsrs_schedule(rating, row["stability"], row["difficulty"], elapsed)
        reps = row["reps"] + 1
        lapses = row["lapses"] + (1 if rating == "again" else 0)

    next_dt = (today + datetime.timedelta(days=ivl)).isoformat()
    conn.execute(
        """
        INSERT INTO card_state (card_key, task_name, node_id, stability, difficulty, reps, lapses, last_review, next_review)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(card_key) DO UPDATE SET
            stability=excluded.stability,
            difficulty=excluded.difficulty,
            reps=excluded.reps,
            lapses=excluded.lapses,
            last_review=excluded.last_review,
            next_review=excluded.next_review
        """,
        (card_key, task_name, node_id, s_new, d_new, reps, lapses, today.isoformat(), next_dt),
    )
    conn.execute(
        """
        INSERT INTO review_log (card_key, reviewed_at, rating, interval_days, stability, difficulty)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (card_key, datetime.datetime.now().isoformat(timespec="seconds"), rating, ivl, s_new, d_new),
    )
    conn.commit()
    conn.close()
    return {"stability": s_new, "difficulty": d_new, "interval": ivl, "next_review": next_dt, "reps": reps}


# ---------------------------------------------------------------------------
# YAML 状态文件读写辅助
# ---------------------------------------------------------------------------
def list_all_state_files() -> list[pathlib.Path]:
    files = sorted(TASKS_DIR.glob("*/study-state.yaml"))
    cur = pathlib.Path("./study-state.yaml").resolve()
    if cur.exists() and cur not in [f.resolve() for f in files]:
        files.append(cur)
    return files


def find_state_file(explicit_path: str | None = None) -> pathlib.Path:
    if explicit_path:
        p = pathlib.Path(explicit_path)
        if p.exists():
            return p
        # 支持直接传任务目录名，如 --file prototype-agent-lab
        by_name = TASKS_DIR / explicit_path / "study-state.yaml"
        if by_name.exists():
            return by_name
        raise FileNotFoundError(f"未找到指定的状态文件: {explicit_path}")

    cur = pathlib.Path("./study-state.yaml")
    if cur.exists():
        return cur

    candidates = list_all_state_files()
    active_candidates = [c for c in candidates if load_yaml(c).get("project_status") == "active"]
    pool = active_candidates if active_candidates else candidates
    if not pool:
        raise FileNotFoundError("未探测到任何 study-state.yaml 文件")
    pool.sort(key=lambda x: x.stat().st_mtime, reverse=True)
    return pool[0]


def load_yaml(file_path: pathlib.Path) -> dict:
    with open(file_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def save_yaml(file_path: pathlib.Path, data: dict) -> None:
    tmp_path = file_path.with_suffix(".tmp")
    with open(tmp_path, "w", encoding="utf-8") as f:
        yaml.dump(data, f, allow_unicode=True, sort_keys=False)
    tmp_path.replace(file_path)


def set_project_status_in_file(file_path: pathlib.Path, new_status: str) -> None:
    """原位更新 project_status，保留原文件注释与排版。"""
    text = file_path.read_text(encoding="utf-8")
    if re.search(r"^project_status\s*:", text, re.M):
        text = re.sub(r"^project_status\s*:.*$", f'project_status: "{new_status}"', text, flags=re.M)
    else:
        lines = text.splitlines(keepends=True)
        out = []
        inserted = False
        for line in lines:
            out.append(line)
            if not inserted and line.startswith("topic:"):
                out.append(f'project_status: "{new_status}"\n')
                inserted = True
        if not inserted:
            out.insert(0, f'project_status: "{new_status}"\n')
        text = "".join(out)
    tmp_path = file_path.with_suffix(".tmp")
    tmp_path.write_text(text, encoding="utf-8")
    tmp_path.replace(file_path)


def auto_unlock_dag(nodes: list[dict]) -> list[str]:
    unlocked = []
    mastered_ids = {n["id"] for n in nodes if n.get("status") == "mastered"}
    for n in nodes:
        if n.get("status") == "locked":
            prereqs = n.get("prereqs", []) or []
            if all(p in mastered_ids for p in prereqs):
                n["status"] = "ready"
                unlocked.append(n["id"])
    return unlocked


def effective_next_review(conn: sqlite3.Connection, task_name: str, node: dict) -> tuple[str | None, str]:
    """优先从本地 FSRS SQLite 读取下次复习日，兼容回退到 study-state.yaml 历史字段。"""
    row = get_card_state(conn, task_name, node["id"])
    if row is not None:
        return row["next_review"], f"FSRS S={row['stability']}d D={row['difficulty']}"
    legacy = node.get("next_review")
    if legacy:
        return str(legacy), "legacy"
    return None, ""


# ---------------------------------------------------------------------------
# 子命令实现
# ---------------------------------------------------------------------------
def collect_due_items(conn: sqlite3.Connection, today: datetime.date) -> list[dict]:
    due = []
    for sf in list_all_state_files():
        data = load_yaml(sf)
        task_name = sf.parent.name
        for n in data.get("nodes", []):
            if n.get("status") != "mastered":
                continue
            r_str, meta = effective_next_review(conn, task_name, n)
            if not r_str:
                continue
            r_date = datetime.date.fromisoformat(r_str)
            if r_date <= today:
                due.append(
                    {
                        "task": task_name,
                        "topic": data.get("topic", task_name),
                        "node_id": n["id"],
                        "title": n.get("title", ""),
                        "due_date": r_str,
                        "overdue_days": (today - r_date).days,
                        "meta": meta,
                    }
                )
    return due


def print_task_block(sf: pathlib.Path, data: dict, conn: sqlite3.Connection, today: datetime.date) -> None:
    task_name = sf.parent.name
    topic = data.get("topic", task_name)
    p_status = data.get("project_status", "active")
    nodes = data.get("nodes", [])
    total = len(nodes)
    mastered = sum(1 for n in nodes if n.get("status") == "mastered")
    pct = (mastered / total * 100) if total > 0 else 0.0

    mtime = datetime.date.fromtimestamp(sf.stat().st_mtime)
    inactive_days = (today - mtime).days

    badge = {"active": "🔥 ACTIVE", "paused": "⏸️ PAUSED", "completed": "✅ COMPLETED"}.get(p_status, p_status)
    print("\n==================================================")
    print(f"📊 [{badge}] {topic}")
    print(f"📈 进度: {mastered}/{total} 通关 ({pct:.1f}%) | 每日预算: {data.get('daily_budget_min', 60)}m | 路径: {sf.relative_to(ROOT)}")
    if p_status == "active" and inactive_days >= 7:
        print(f"⚠️  警告: 本活跃主题已休眠 {inactive_days} 天未推进！")
    print("--------------------------------------------------")

    status_icons = {
        "mastered": "🟢 [MASTERED]",
        "in_progress": "🟡 [IN_PROGRESS]",
        "ready": "⚪ [READY]",
        "locked": "🔒 [LOCKED]",
    }
    for n in nodes:
        nid = n.get("id")
        title = n.get("title", "")
        st = n.get("status", "unknown")
        diff = n.get("difficulty", "medium")
        r_str, meta = effective_next_review(conn, task_name, n)
        extra = []
        if r_str:
            r_date = datetime.date.fromisoformat(r_str)
            tag = "⏰ 到期复习" if r_date <= today else "复习日"
            extra.append(f"{tag}: {r_str}" + (f" ({meta})" if meta else ""))
        if n.get("weak_points"):
            extra.append(f"盲区: {len(n['weak_points'])}项")
        extra_str = f" ({', '.join(extra)})" if extra else ""
        print(f"  {status_icons.get(st, f'[{st}]')} {nid}: {title} [{diff}]{extra_str}")


def cmd_status(args) -> None:
    today = datetime.date.today()
    conn = get_fsrs_conn()

    if args.due:
        due = collect_due_items(conn, today)
        if not due:
            print("✅ 今日无到期复习节点。")
        else:
            print(f"⏰ 到期/逾期复习清单 ({len(due)} 项):")
            for item in due:
                print(
                    f"  - [{item['task']}] {item['node_id']}: {item['title']} "
                    f"| 应复习: {item['due_date']} (逾期 {item['overdue_days']} 天, {item['meta']})"
                )
                print(f"    👉 复习完成后执行: python3 scripts/mastery_state.py review {item['node_id']} --file {item['task']} --rating good")
        conn.close()
        return

    if args.file:
        sf = find_state_file(args.file)
        print_task_block(sf, load_yaml(sf), conn, today)
        conn.close()
        return

    all_files = list_all_state_files()
    active_list = []
    paused_list = []
    completed_list = []
    for sf in all_files:
        d = load_yaml(sf)
        ps = d.get("project_status", "active")
        if ps == "active":
            active_list.append((sf, d))
        elif ps == "completed":
            completed_list.append((sf, d))
        else:
            paused_list.append((sf, d))

    active_budget = sum(int(d.get("daily_budget_min", 60)) for _, d in active_list)
    print(f"🧭 WIP 总览: Active {len(active_list)}/{WIP_LIMIT} (活跃日预算 {active_budget}m) | Paused {len(paused_list)} | Completed {len(completed_list)}")
    if len(active_list) > WIP_LIMIT:
        print(f"⚠️  WIP 超限警告: 当前活跃任务 {len(active_list)} 个，建议保持 ≤ {WIP_LIMIT} 个。")

    if not active_list and not args.all:
        print("✨ 当前无活跃学习任务（WIP 已清零）。如需查看全部待做池请运行 `--all`，或查阅 learning-tasks/BACKLOG.md。")
    else:
        for sf, d in active_list:
            print_task_block(sf, d, conn, today)
        if args.all:
            if paused_list:
                print(f"\n⏸️  待做 / 已暂停任务 ({len(paused_list)} 个):")
                for sf, d in paused_list:
                    nodes = d.get("nodes", [])
                    mastered = sum(1 for n in nodes if n.get("status") == "mastered")
                    print(f"  - {sf.parent.name:28s} | {mastered}/{len(nodes)} 通关 | {d.get('topic', '')}")
            if completed_list:
                print(f"\n✅ 已完成任务 ({len(completed_list)} 个):")
                for sf, d in completed_list:
                    print(f"  - {sf.parent.name:28s} | {d.get('topic', '')}")

    due = collect_due_items(conn, today)
    if due:
        print(f"\n⏰ 提醒: 全库有 {len(due)} 个已掌握节点到期需复习（运行 `status --due` 查看详情）。")
    conn.close()


def cmd_activate(args) -> None:
    sf = find_state_file(args.task_name)
    active_now = [
        f.parent.name
        for f in list_all_state_files()
        if load_yaml(f).get("project_status") == "active" and f.resolve() != sf.resolve()
    ]
    if len(active_now) >= WIP_LIMIT and not args.force:
        print(
            f"❌ 拒绝激活: 当前已有 {len(active_now)} 个活跃任务 ({', '.join(active_now)})，达到 WIP 上限 {WIP_LIMIT}。"
            "请先 `pause` 一个任务，或显式加 `--force`。",
            file=sys.stderr,
        )
        sys.exit(1)
    set_project_status_in_file(sf, "active")
    print(f"🔥 已激活任务 [{sf.parent.name}] (project_status -> active)")


def cmd_pause(args) -> None:
    sf = find_state_file(args.task_name)
    set_project_status_in_file(sf, "paused")
    print(f"⏸️ 已暂停任务 [{sf.parent.name}] (project_status -> paused)")


def cmd_start(args) -> None:
    sf = find_state_file(args.file)
    data = load_yaml(sf)
    target = next((n for n in data.get("nodes", []) if n["id"] == args.node_id), None)
    if not target:
        print(f"错误: 节点 {args.node_id} 不存在", file=sys.stderr)
        sys.exit(1)
    if target.get("status") not in ("ready", "in_progress"):
        print(f"警告: 节点 {args.node_id} 当前状态为 {target.get('status')}，强制领工", file=sys.stderr)
    target["status"] = "in_progress"
    save_yaml(sf, data)
    print(f"🚀 成功领工！节点 [{target['id']}: {target['title']}] 状态变更为 in_progress")


def cmd_pass(args) -> None:
    sf = find_state_file(args.file)
    data = load_yaml(sf)
    nodes = data.get("nodes", [])
    target = next((n for n in nodes if n["id"] == args.node_id), None)
    if not target:
        print(f"错误: 节点 {args.node_id} 不存在", file=sys.stderr)
        sys.exit(1)

    target["status"] = "mastered"
    unlocked = auto_unlock_dag(nodes)
    save_yaml(sf, data)

    fsrs_res = record_fsrs_review(sf.parent.name, target["id"], args.rating)
    print(f"🎉 节点 [{target['id']}: {target['title']}] 通过门禁转为 MASTERED！")
    print(
        f"🧠 FSRS-5 已调度（本地 .cache/fsrs-state.db）: 下次复习 {fsrs_res['next_review']} "
        f"(+{fsrs_res['interval']} 天 | S={fsrs_res['stability']}d, D={fsrs_res['difficulty']})"
    )
    if unlocked:
        print(f"🔓 自动拓扑解锁下游节点: {', '.join(unlocked)} -> READY")


def cmd_fail(args) -> None:
    sf = find_state_file(args.file)
    data = load_yaml(sf)
    target = next((n for n in data.get("nodes", []) if n["id"] == args.node_id), None)
    if not target:
        print(f"错误: 节点 {args.node_id} 不存在", file=sys.stderr)
        sys.exit(1)
    target["status"] = "in_progress"
    if not isinstance(target.get("weak_points"), list):
        target["weak_points"] = []
    if args.weak and args.weak not in target["weak_points"]:
        target["weak_points"].append(args.weak)
    save_yaml(sf, data)
    print(f"⚠️ 节点 [{target['id']}] 记录盲区: {args.weak}，保持 in_progress")


def cmd_review(args) -> None:
    sf = find_state_file(args.file)
    data = load_yaml(sf)
    target = next((n for n in data.get("nodes", []) if n["id"] == args.node_id), None)
    if not target:
        print(f"错误: 节点 {args.node_id} 不存在", file=sys.stderr)
        sys.exit(1)

    fsrs_res = record_fsrs_review(sf.parent.name, target["id"], args.rating)
    print(f"🧠 复习完成 [{sf.parent.name}:{target['id']}] 评分={args.rating}")
    print(
        f"📅 FSRS-5 下次复习: {fsrs_res['next_review']} "
        f"(+{fsrs_res['interval']} 天 | S={fsrs_res['stability']}d, D={fsrs_res['difficulty']}, reps={fsrs_res['reps']})"
    )
    print("ℹ️ 动态复习态已写入 .cache/fsrs-state.db，未产生 Git 噪音。")


def main() -> None:
    parser = argparse.ArgumentParser(description="Mastery Planner 状态流转机 CLI (WIP + FSRS-5)")
    subparsers = parser.add_subparsers(dest="cmd", required=True)

    p_status = subparsers.add_parser("status", help="查看学习看板、WIP 与到期复习")
    p_status.add_argument("--all", action="store_true", help="同时列出全部 paused/completed 待做任务")
    p_status.add_argument("--due", action="store_true", help="仅列出到期/逾期 FSRS 复习项")
    p_status.add_argument("--file", help="显式指定 study-state.yaml 路径或任务名")
    p_status.set_defaults(func=cmd_status)

    p_act = subparsers.add_parser("activate", help="激活任务（受 WIP 上限保护）")
    p_act.add_argument("task_name", help="任务目录名（如 prototype-agent-lab）")
    p_act.add_argument("--force", action="store_true", help="忽略 WIP 上限强制激活")
    p_act.set_defaults(func=cmd_activate)

    p_pause = subparsers.add_parser("pause", help="暂停任务并归入待做池")
    p_pause.add_argument("task_name", help="任务目录名（如 prototype-agent-lab）")
    p_pause.set_defaults(func=cmd_pause)

    p_start = subparsers.add_parser("start", help="领取节点进入 in_progress")
    p_start.add_argument("node_id", help="节点 ID (如 N1)")
    p_start.add_argument("--file", help="显式指定 study-state.yaml 路径或任务名")
    p_start.set_defaults(func=cmd_start)

    p_pass = subparsers.add_parser("pass", help="通过门禁，标记为 mastered 并写入 FSRS 调度")
    p_pass.add_argument("node_id", help="节点 ID (如 N1)")
    p_pass.add_argument("--rating", choices=list(RATING_MAP.keys()), default="good", help="首次掌握自评")
    p_pass.add_argument("--file", help="显式指定 study-state.yaml 路径或任务名")
    p_pass.set_defaults(func=cmd_pass)

    p_fail = subparsers.add_parser("fail", help="门禁未通过或卡壳，记录 weak_points")
    p_fail.add_argument("node_id", help="节点 ID (如 N1)")
    p_fail.add_argument("--weak", required=True, help="具体的认知盲区描述")
    p_fail.add_argument("--file", help="显式指定 study-state.yaml 路径或任务名")
    p_fail.set_defaults(func=cmd_fail)

    p_review = subparsers.add_parser("review", help="完成到期主动回忆复习（纯本地 FSRS 更新，不脏 Git）")
    p_review.add_argument("node_id", help="节点 ID (如 P1-L1)")
    p_review.add_argument("--rating", choices=list(RATING_MAP.keys()), default="good", help="回忆评分")
    p_review.add_argument("--file", help="显式指定 study-state.yaml 路径或任务名")
    p_review.set_defaults(func=cmd_review)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
