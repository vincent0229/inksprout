#!/usr/bin/env python3
"""
InkSprout Spaced Repetition (SRS) & Analytics Engine
- Merges append-only events.jsonl from Kindle
- Computes Leitner 5-box memory curve states (intervals: 1, 3, 7, 15, 30 days)
- Produces comprehensive summary metrics + next-stage curriculum recommendations
"""

import csv
import datetime as dt
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CURRICULUM_DIR = ROOT / "curriculum"
DATA_DIR = ROOT / "data"

INTERVALS = [1, 3, 7, 15, 30]  # Box 1..5 in days


def load_curriculum():
    cards = {}
    for prefix, subject in [
        ("cn_*.csv", "cn"),
        ("en_*.csv", "en"),
        ("math_*.csv", "math"),
        ("safety_*.csv", "safety"),
        ("science_*.csv", "science"),
    ]:
        for csv_file in sorted(CURRICULUM_DIR.glob(prefix)):
            with csv_file.open("r", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    cid = row["id"]
                    title = (
                        row.get("front")
                        or (f"{row.get('word')} ({row.get('cn_meaning')})" if row.get("word") else None)
                        or row.get("title")
                        or (f"{row.get('theme')}: {row.get('answer')}" if row.get("scenario") else None)
                        or f"{row.get('theme')}: {row.get('visual_expr')}"
                    )
                    cards[cid] = {
                        "id": cid,
                        "subject": subject,
                        "stage": int(row["stage"]),
                        "theme": row["theme"],
                        "title": title,
                    }
    return cards


def load_events(events_path: Path):
    events = []
    if not events_path.exists():
        return events
    seen = set()
    with events_path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            key = (ev.get("ts"), ev.get("date"), ev.get("card_id"), ev.get("result"), ev.get("companion"))
            if key in seen:
                continue
            seen.add(key)
            events.append(ev)
    events.sort(key=lambda e: (e.get("date", ""), e.get("ts", 0)))
    return events


def parse_date(s):
    try:
        return dt.date.fromisoformat(s)
    except Exception:
        return dt.date.today()


def compute_srs_and_analytics(events_path: Path, today: dt.date = None):
    if today is None:
        today = dt.date.today()
    cards = load_curriculum()
    events = load_events(events_path)

    srs = {}
    for cid, meta in cards.items():
        srs[cid] = {
            "box": 0,
            "seen": 0,
            "correct": 0,
            "wrong": 0,
            "last_date": "",
            "next_due": "",
            "subject": meta["subject"],
            "title": meta["title"],
            "theme": meta["theme"],
        }

    daily_stats = defaultdict(lambda: {"total": 0, "correct": 0})
    companion_stats = Counter()
    subject_events = defaultdict(lambda: {"total": 0, "correct": 0})
    active_dates = set()

    for ev in events:
        cid = ev.get("card_id", "")
        result = ev.get("result", "")
        ev_date = ev.get("date") or today.isoformat()
        comp = ev.get("companion") or "unassigned"
        if result not in ("correct", "wrong"):
            continue

        active_dates.add(ev_date)
        daily_stats[ev_date]["total"] += 1
        companion_stats[comp] += 1

        if cid in srs:
            st = srs[cid]
            st["seen"] += 1
            st["last_date"] = ev_date
            d_obj = parse_date(ev_date)
            subject_events[st["subject"]]["total"] += 1
            if result == "correct":
                st["correct"] += 1
                daily_stats[ev_date]["correct"] += 1
                subject_events[st["subject"]]["correct"] += 1
                st["box"] = min(st["box"] + 1, 5)
                interval = INTERVALS[st["box"] - 1]
                st["next_due"] = (d_obj + dt.timedelta(days=interval)).isoformat()
            else:
                st["wrong"] += 1
                st["box"] = 1
                st["next_due"] = (d_obj + dt.timedelta(days=1)).isoformat()
        elif ev.get("subject") == "explore":
            subject_events["explore"]["total"] += 1
            if result == "correct":
                daily_stats[ev_date]["correct"] += 1
                subject_events["explore"]["correct"] += 1

    # Calculate streak
    sorted_dates = sorted(active_dates)
    streak = 0
    if sorted_dates:
        cur = parse_date(sorted_dates[-1])
        # Streak counts consecutive days up to latest active day
        date_set = {parse_date(d) for d in sorted_dates}
        while cur in date_set:
            streak += 1
            cur -= dt.timedelta(days=1)

    # Box distribution & due today
    box_dist = Counter()
    due_today = []
    mastered = 0
    subject_progress = defaultdict(lambda: {"total_cards": 0, "learned": 0, "mastered": 0, "due": 0})

    for cid, st in srs.items():
        box_dist[st["box"]] += 1
        sp = subject_progress[st["subject"]]
        sp["total_cards"] += 1
        if st["box"] >= 1:
            sp["learned"] += 1
        if st["box"] >= 4:
            mastered += 1
            sp["mastered"] += 1
        if st["box"] >= 1 and st["next_due"] and st["next_due"] <= today.isoformat():
            due_today.append(cid)
            sp["due"] += 1

    # Weak cards (wrong > 0, sorted by wrong desc then accuracy asc)
    weak_cards = [
        {
            "id": cid,
            "title": st["title"],
            "subject": st["subject"],
            "theme": st["theme"],
            "wrong": st["wrong"],
            "seen": st["seen"],
            "box": st["box"],
            "accuracy": round(st["correct"] / st["seen"] * 100) if st["seen"] else 0,
        }
        for cid, st in srs.items()
        if st["wrong"] > 0
    ]
    weak_cards.sort(key=lambda x: (-x["wrong"], x["accuracy"], x["id"]))

    # Last 14 days trend
    trend_14d = []
    for offset in range(13, -1, -1):
        d = (today - dt.timedelta(days=offset)).isoformat()
        ds = daily_stats.get(d, {"total": 0, "correct": 0})
        acc = round(ds["correct"] / ds["total"] * 100) if ds["total"] else 0
        trend_14d.append({"date": d, "label": d[5:], "total": ds["total"], "correct": ds["correct"], "accuracy": acc})

    # Recommendations
    recommendations = []
    subject_names = {
        "cn": "语文识字",
        "en": "英语包裹",
        "math": "数学工程",
        "safety": "安全警长",
        "science": "趣味科普",
    }
    for subj, sp in subject_progress.items():
        if sp["total_cards"] == 0:
            continue
        learned_pct = sp["learned"] / sp["total_cards"]
        mastered_pct = sp["mastered"] / sp["total_cards"]
        if mastered_pct >= 0.7:
            recommendations.append(
                f"{subject_names[subj]}已有 {int(mastered_pct * 100)}% 卡片进入长期记忆（Box 4–5），建议在 curriculum/ 中新增 Stage 2 词库！"
            )
        elif learned_pct < 0.3 and len(events) > 0:
            recommendations.append(
                f"{subject_names[subj]}当前探索进度为 {sp['learned']}/{sp['total_cards']}，下周可每天保持 2–3 张微新知稳步推进。"
            )
    if len(due_today) >= 8:
        recommendations.append(
            f"今日到期复习卡片共 {len(due_today)} 张，建议今天以「复习巩固」为主，暂缓或减少新卡输入。"
        )
    if weak_cards:
        top_w = "、".join(w["title"] for w in weak_cards[:3])
        recommendations.append(
            f"高频易混项：{top_w}。建议在日常生活中用实物或超级飞侠角色游戏带读，效果比刷屏更好。"
        )
    if not recommendations:
        recommendations.append("当前学习节奏非常健康！保持每天 10–15 分钟、语英交替与家庭角色陪伴即可。")

    total_attempts = sum(d["total"] for d in daily_stats.values())
    total_correct = sum(d["correct"] for d in daily_stats.values())

    return {
        "generated_at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "today": today.isoformat(),
        "summary": {
            "total_cards": len(cards),
            "learned_cards": sum(1 for s in srs.values() if s["box"] >= 1),
            "mastered_cards": mastered,
            "due_today": len(due_today),
            "active_days": len(active_dates),
            "streak_days": streak,
            "total_attempts": total_attempts,
            "overall_accuracy": round(total_correct / total_attempts * 100) if total_attempts else 0,
        },
        "box_distribution": {str(i): box_dist.get(i, 0) for i in range(6)},
        "subject_progress": dict(subject_progress),
        "subject_events": dict(subject_events),
        "companion_stats": dict(companion_stats),
        "weak_cards": weak_cards[:10],
        "trend_14d": trend_14d,
        "recommendations": recommendations,
        "srs_state": {
            cid: {
                "box": st["box"],
                "seen": st["seen"],
                "correct": st["correct"],
                "wrong": st["wrong"],
                "last_date": st["last_date"],
                "next_due": st["next_due"],
            }
            for cid, st in srs.items()
            if st["seen"] > 0
        },
    }


def main():
    events_path = DATA_DIR / "events.jsonl"
    if not events_path.exists():
        events_path = DATA_DIR / "sample_events.jsonl"
    report = compute_srs_and_analytics(events_path)
    out_state = DATA_DIR / "srs_state.json"
    out_state.parent.mkdir(parents=True, exist_ok=True)
    out_state.write_text(json.dumps(report["srs_state"], ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report["summary"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
