#!/usr/bin/env python3
"""
InkSprout Mac Dashboard Generator
Generates a self-contained, zero-dependency interactive HTML dashboard at dashboard/index.html.
"""

import argparse
import datetime as dt
import html
import json
from pathlib import Path
from srs_engine import compute_srs_and_analytics

ROOT = Path(__file__).resolve().parent.parent


def load_family():
    local_cfg = ROOT / "config" / "family.local.json"
    example_cfg = ROOT / "config" / "family.example.json"
    path = local_cfg if local_cfg.exists() else example_cfg
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def calc_age_str(birthday_str, today):
    try:
        b = dt.date.fromisoformat(birthday_str)
        months = (today.year - b.year) * 12 + (today.month - b.month)
        if today.day < b.day:
            months -= 1
        y, m = divmod(max(months, 0), 12)
        return f"{y} 岁 {m} 个月"
    except Exception:
        return "启蒙阶段"


def build_html(report, family, is_sample=False):
    s = report["summary"]
    today = dt.date.fromisoformat(report["today"])
    child = family.get("child", {})
    age_str = calc_age_str(child.get("birthday", "2023-01-19"), today)

    comp_map = {c["id"]: c for c in family.get("companions", [])}
    comp_rows = []
    total_comp = sum(report["companion_stats"].values()) or 1
    for cid, cnt in sorted(report["companion_stats"].items(), key=lambda x: -x[1]):
        info = comp_map.get(cid, {"label": cid, "focus": "家庭陪伴"})
        pct = round(cnt / total_comp * 100)
        comp_rows.append(
            f"""
            <div class="bar-row">
              <div class="bar-label"><strong>{html.escape(info['label'])}</strong><span>{cnt} 次 ({pct}%)</span></div>
              <div class="bar-track"><div class="bar-fill accent2" style="width:{pct}%"></div></div>
              <div class="bar-sub">{html.escape(info.get('focus', ''))}</div>
            </div>
            """
        )
    if not comp_rows:
        comp_rows.append('<p class="muted">暂无陪伴记录，连接 Kindle 同步后将自动呈现。</p>')

    # Subject cards
    subj_meta = [
        ("cn", "语文识字", "#2563eb"),
        ("en", "英语包裹", "#059669"),
        ("math", "数学工程", "#d97706"),
        ("safety", "安全警长", "#dc2626"),
        ("science", "趣味科普", "#7c3aed"),
    ]
    subj_html = []
    for key, label, color in subj_meta:
        sp = report["subject_progress"].get(key, {"total_cards": 0, "learned": 0, "mastered": 0, "due": 0})
        tot = sp["total_cards"] or 1
        l_pct = round(sp["learned"] / tot * 100)
        m_pct = round(sp["mastered"] / tot * 100)
        subj_html.append(
            f"""
            <div class="subj-card">
              <div class="subj-head"><span>{label}</span><span class="pill" style="background:{color}18;color:{color}">待复习 {sp['due']}</span></div>
              <div class="subj-nums">{sp['learned']} <small>/ {sp['total_cards']} 张已学</small></div>
              <div class="bar-track"><div class="bar-fill" style="width:{l_pct}%;background:{color}"></div></div>
              <div class="subj-foot">长期掌握（Box 4–5）：{sp['mastered']} 张（{m_pct}%）</div>
            </div>
            """
        )

    # Leitner Box bars
    box_labels = [
        ("0", "未学"),
        ("1", "Box 1\n(1天)"),
        ("2", "Box 2\n(3天)"),
        ("3", "Box 3\n(7天)"),
        ("4", "Box 4\n(15天)"),
        ("5", "Box 5\n(已掌握)"),
    ]
    max_box = max(report["box_distribution"].values()) or 1
    box_bars = []
    for bk, blabel in box_labels:
        val = report["box_distribution"].get(bk, 0)
        h_pct = max(round(val / max_box * 100), 4 if val > 0 else 0)
        cls = "box-bar mastered" if int(bk) >= 4 else "box-bar"
        box_bars.append(
            f"""
            <div class="col-item">
              <div class="col-val">{val}</div>
              <div class="col-track"><div class="{cls}" style="height:{h_pct}%"></div></div>
              <div class="col-lbl">{blabel.replace(chr(10), '<br>')}</div>
            </div>
            """
        )

    # 14-day trend
    max_day = max((d["total"] for d in report["trend_14d"]), default=1) or 1
    trend_bars = []
    for d in report["trend_14d"]:
        h_pct = max(round(d["total"] / max_day * 100), 6 if d["total"] > 0 else 0)
        trend_bars.append(
            f"""
            <div class="col-item" title="{d['date']}：{d['total']} 题，正确率 {d['accuracy']}%">
              <div class="col-val">{d['total'] if d['total'] else ''}</div>
              <div class="col-track"><div class="trend-bar" style="height:{h_pct}%"></div></div>
              <div class="col-lbl">{d['label']}</div>
            </div>
            """
        )

    # Weak cards table
    weak_rows = []
    for w in report["weak_cards"]:
        weak_rows.append(
            f"""
            <tr>
              <td><strong>{html.escape(w['title'])}</strong></td>
              <td>{html.escape(w['theme'])}</td>
              <td>Box {w['box']}</td>
              <td>{w['wrong']} 次</td>
              <td>{w['accuracy']}%</td>
            </tr>
            """
        )
    if not weak_rows:
        weak_rows.append('<tr><td colspan="5" class="muted">目前没有高频错题，继续保持！</td></tr>')

    # Weekly schedule preview table
    sched = family.get("weekly_schedule", {})
    day_order = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
    subj_short = {"cn": "语文", "en": "英语", "math": "数学", "safety": "安全", "science": "科普"}
    sched_rows = []
    for dk in day_order:
        if dk not in sched:
            continue
        item = sched[dk]
        comp_lbl = comp_map.get(item.get("companion", ""), {}).get("label", item.get("companion", "-"))
        nlim = item.get("new_limit") or {}
        if nlim:
            quota = " + ".join(f"{subj_short.get(k, k)} {v}" for k, v in nlim.items() if v)
        else:
            quota = "纯复习巩固（无新卡）"
        sched_rows.append(
            f"""
            <tr>
              <td><strong>{html.escape(item.get('label', dk))}</strong></td>
              <td>{html.escape(comp_lbl)}</td>
              <td>{html.escape(quota)}</td>
              <td>{html.escape(item.get('explore_hint', '-'))}</td>
            </tr>
            """
        )

    recs_html = "".join(f"<li>{html.escape(r)}</li>" for r in report["recommendations"])
    sample_badge = '<span class="badge-warn">演示数据预览（连接 Kindle 运行 ./scripts/sync_kindle.sh 后将切换为真实进度）</span>' if is_sample else '<span class="badge-ok">已同步 Kindle 真实学习记录</span>'

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>InkSprout 墨芽启蒙看板 · {html.escape(child.get('name', '小芽'))}</title>
<style>
  :root {{
    --bg: #f6f8fb;
    --card: #ffffff;
    --ink: #111827;
    --muted: #6b7280;
    --line: #e5e7eb;
    --primary: #1d4ed8;
    --green: #059669;
    --amber: #d97706;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Hiragino Sans GB", sans-serif;
    background: var(--bg); color: var(--ink); line-height: 1.5;
  }}
  .wrap {{ max-width: 1120px; margin: 0 auto; padding: 28px 20px 60px; }}
  .hero {{
    background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 100%);
    color: #fff; border-radius: 20px; padding: 26px 30px; margin-bottom: 22px;
    display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 16px;
  }}
  .hero h1 {{ margin: 0 0 6px; font-size: 26px; }}
  .hero p {{ margin: 0; opacity: 0.88; font-size: 14px; }}
  .badge-ok, .badge-warn {{
    display: inline-block; padding: 6px 12px; border-radius: 999px; font-size: 12px; font-weight: 600;
  }}
  .badge-ok {{ background: rgba(16, 185, 129, 0.2); color: #a7f3d0; }}
  .badge-warn {{ background: rgba(251, 191, 36, 0.22); color: #fde68a; }}
  .kpi-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 14px; margin-bottom: 22px; }}
  .kpi {{ background: var(--card); border: 1px solid var(--line); border-radius: 16px; padding: 18px 20px; }}
  .kpi .k-lbl {{ font-size: 13px; color: var(--muted); }}
  .kpi .k-val {{ font-size: 30px; font-weight: 700; margin: 4px 0; }}
  .kpi .k-sub {{ font-size: 12px; color: var(--muted); }}
  .grid-3 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 16px; margin-bottom: 22px; }}
  .grid-2 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(420px, 1fr)); gap: 16px; margin-bottom: 22px; }}
  .panel, .subj-card {{ background: var(--card); border: 1px solid var(--line); border-radius: 16px; padding: 20px; }}
  .panel h2 {{ margin: 0 0 14px; font-size: 16px; display: flex; justify-content: space-between; align-items: center; }}
  .subj-head {{ display: flex; justify-content: space-between; align-items: center; font-weight: 600; }}
  .pill {{ font-size: 12px; padding: 3px 9px; border-radius: 999px; }}
  .subj-nums {{ font-size: 26px; font-weight: 700; margin: 10px 0 8px; }}
  .subj-nums small {{ font-size: 13px; color: var(--muted); font-weight: 400; }}
  .subj-foot {{ font-size: 12px; color: var(--muted); margin-top: 8px; }}
  .bar-track {{ height: 10px; background: #eef2f7; border-radius: 999px; overflow: hidden; }}
  .bar-fill {{ height: 100%; background: var(--primary); border-radius: 999px; }}
  .bar-fill.accent2 {{ background: #6366f1; }}
  .bar-row {{ margin-bottom: 14px; }}
  .bar-label {{ display: flex; justify-content: space-between; font-size: 14px; margin-bottom: 5px; }}
  .bar-sub {{ font-size: 12px; color: var(--muted); margin-top: 3px; }}
  .col-chart {{ display: flex; align-items: flex-end; gap: 10px; height: 170px; padding-top: 10px; }}
  .col-item {{ flex: 1; display: flex; flex-direction: column; align-items: center; height: 100%; }}
  .col-val {{ font-size: 11px; color: var(--muted); height: 18px; }}
  .col-track {{ flex: 1; width: 100%; display: flex; align-items: flex-end; justify-content: center; background: #f8fafc; border-radius: 8px; padding: 3px; }}
  .box-bar {{ width: 70%; background: #3b82f6; border-radius: 6px; transition: height .3s; }}
  .box-bar.mastered {{ background: var(--green); }}
  .trend-bar {{ width: 75%; background: #0ea5e9; border-radius: 5px; }}
  .col-lbl {{ font-size: 11px; color: var(--muted); margin-top: 6px; text-align: center; line-height: 1.2; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 14px; }}
  th, td {{ text-align: left; padding: 9px 8px; border-bottom: 1px solid var(--line); }}
  th {{ color: var(--muted); font-weight: 600; font-size: 12px; }}
  .recs {{ margin: 0; padding-left: 18px; }}
  .recs li {{ margin-bottom: 8px; font-size: 14px; }}
  .muted {{ color: var(--muted); font-size: 13px; }}
  footer {{ text-align: center; color: var(--muted); font-size: 12px; margin-top: 28px; }}
</style>
</head>
<body>
<div class="wrap">
  <div class="hero">
    <div>
      <h1>InkSprout 墨芽启蒙 · {html.escape(child.get('name', '小芽'))}（{html.escape(child.get('role', '小小工程师'))}）</h1>
      <p>当前月龄：{age_str} ｜ 同步生成时间：{report['generated_at']} ｜ 离线优先 + USB 双向同步看板</p>
    </div>
    <div>{sample_badge}</div>
  </div>

  <div class="kpi-grid">
    <div class="kpi">
      <div class="k-lbl">累计活跃打卡</div>
      <div class="k-val">{s['active_days']} 天</div>
      <div class="k-sub">最近连续打卡 {s['streak_days']} 天</div>
    </div>
    <div class="kpi">
      <div class="k-lbl">能量徽章（长期掌握）</div>
      <div class="k-val">{s['mastered_cards']} / {s['total_cards']}</div>
      <div class="k-sub">已接触 {s['learned_cards']} 张卡片</div>
    </div>
    <div class="kpi">
      <div class="k-lbl">今日到期复习</div>
      <div class="k-val">{s['due_today']} 张</div>
      <div class="k-sub">按 1-3-7-15-30 天记忆曲线调度</div>
    </div>
    <div class="kpi">
      <div class="k-lbl">累计互动答题</div>
      <div class="k-val">{s['total_attempts']} 次</div>
      <div class="k-sub">综合正确率 {s['overall_accuracy']}%</div>
    </div>
  </div>

  <div class="grid-3">
    {''.join(subj_html)}
  </div>

  <div class="grid-2">
    <div class="panel">
      <h2>艾宾浩斯 5 盒记忆分布 <span class="muted">Leitner SRS</span></h2>
      <div class="col-chart">{''.join(box_bars)}</div>
    </div>
    <div class="panel">
      <h2>近 14 天学习趋势 <span class="muted">每日互动题次</span></h2>
      <div class="col-chart">{''.join(trend_bars)}</div>
    </div>
  </div>

  <div class="grid-2">
    <div class="panel">
      <h2>家庭小队陪伴榜 <span class="muted">角色联动记录</span></h2>
      {''.join(comp_rows)}
    </div>
    <div class="panel">
      <h2>下阶段内容更新建议 <span class="muted">自动诊断</span></h2>
      <ul class="recs">{recs_html}</ul>
    </div>
  </div>

  <div class="panel" style="margin-bottom:22px;">
    <h2>每周轮换学习课表 <span class="muted">可在 config/family.local.json 自由调整</span></h2>
    <table>
      <thead><tr><th>星期与主题</th><th>默认陪伴角色</th><th>新卡配额（含到期复习）</th><th>推荐趣味乐园</th></tr></thead>
      <tbody>{''.join(sched_rows)}</tbody>
    </table>
  </div>

  <div class="panel">
    <h2>高频错题与薄弱项 <span class="muted">建议生活实景中强化</span></h2>
    <table>
      <thead><tr><th>卡片内容</th><th>主题</th><th>当前记忆盒</th><th>错题次数</th><th>正确率</th></tr></thead>
      <tbody>{''.join(weak_rows)}</tbody>
    </table>
  </div>

  <footer>InkSprout · Open-Source E-Ink Early Learning System (MIT License)</footer>
</div>
</body>
</html>
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sample", action="store_true", help="Force use sample_events.jsonl")
    parser.add_argument("--out", default=str(ROOT / "dashboard" / "index.html"))
    args = parser.parse_args()

    real_events = ROOT / "data" / "events.jsonl"
    sample_events = ROOT / "data" / "sample_events.jsonl"
    use_sample = args.sample or (not real_events.exists())
    events_path = sample_events if use_sample else real_events

    report = compute_srs_and_analytics(events_path)
    family = load_family()
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(build_html(report, family, is_sample=use_sample), encoding="utf-8")
    print(f"[InkSprout] Dashboard generated -> {out_path} (sample={use_sample})")


if __name__ == "__main__":
    main()
