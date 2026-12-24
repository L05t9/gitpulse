"""Self-contained, offline HTML report renderer."""

from __future__ import annotations

import html
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path

from .core import Period, Summary

MONTHS = {
    "pt-BR": ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"],
    "en": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
}
WEEKDAYS = {"pt-BR": ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"], "en": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]}


def _e(value: object) -> str:
    return html.escape(str(value), quote=True)


def _date_label(day: date, lang: str) -> str:
    if lang == "pt-BR":
        return f"{day.day:02d} {MONTHS[lang][day.month - 1]} {day.year}"
    return f"{MONTHS[lang][day.month - 1]} {day.day}, {day.year}"


def _month_axis(period: Period, counts: Counter[str], lang: str) -> str:
    year, month = period.start.year, period.start.month
    items: list[tuple[str, str]] = []
    while (year, month) <= (period.end.year, period.end.month):
        key = f"{year:04d}-{month:02d}"
        label = f"{MONTHS[lang][month - 1]}" + (f" '{str(year)[-2:]}" if month == 1 else "")
        items.append((key, label))
        month += 1
        if month == 13:
            month, year = 1, year + 1
    maximum = max((counts[key] for key, _ in items), default=0)
    bars = []
    for key, label in items:
        value = counts[key]
        height = round(value / maximum * 100) if maximum else 0
        bars.append(
            f'<div class="month" title="{_e(label)}: {value}">'
            f'<div class="bar-wrap"><div class="bar" style="height:{height}%"></div></div>'
            f'<span>{_e(label)}</span></div>'
        )
    return "".join(bars)


def _heatmap(period: Period, days: Counter[date], lang: str) -> tuple[str, str]:
    start = period.start - timedelta(days=period.start.weekday())
    end = period.end + timedelta(days=6 - period.end.weekday())
    total_weeks = (end - start).days // 7 + 1
    levels = [0, 1, 2, 4, 7]
    cells: list[str] = []
    for week in range(total_weeks):
        for weekday in range(7):
            day = start + timedelta(days=week * 7 + weekday)
            if not period.start <= day <= period.end:
                cells.append('<span class="day empty" aria-hidden="true"></span>')
                continue
            count = days[day]
            level = sum(count >= threshold for threshold in levels[1:])
            label = f"{_date_label(day, lang)} · {count} commit(s)"
            cells.append(f'<span class="day level-{level}" title="{_e(label)}" aria-label="{_e(label)}"></span>')
    weekday_labels = "".join(f"<span>{_e(label)}</span>" for label in WEEKDAYS[lang])
    month_marks: list[str] = []
    previous_month = None
    for week in range(total_weeks):
        monday = start + timedelta(days=week * 7)
        month_key = (monday.year, monday.month)
        label = ""
        if month_key != previous_month and period.start <= monday + timedelta(days=6) and monday <= period.end:
            label = MONTHS[lang][monday.month - 1]
        month_marks.append(f'<span>{_e(label)}</span>')
        previous_month = month_key
    return "".join(cells), weekday_labels + "<span class=\"weekday-spacer\"></span>" + "".join(month_marks)


def render_report(summary: Summary, period: Period, repo_name: str, lang: str = "pt-BR", filtered_author: str | None = None) -> str:
    is_pt = lang == "pt-BR"
    words = {
        "eyebrow": "RELATÓRIO DE ATIVIDADE" if is_pt else "ACTIVITY REPORT",
        "subtitle": "Seu histórico Git, contado de um jeito mais visual." if is_pt else "Your Git history, told more visually.",
        "commits": "commits" if is_pt else "commits",
        "active": "dias ativos" if is_pt else "active days",
        "streak": "sequência atual" if is_pt else "current streak",
        "best": "melhor sequência" if is_pt else "longest streak",
        "days": "dias" if is_pt else "days",
        "activity": "Ritmo de contribuição" if is_pt else "Contribution rhythm",
        "less": "menos" if is_pt else "less",
        "more": "mais" if is_pt else "more",
        "monthly": "Atividade por mês" if is_pt else "Activity by month",
        "people": "Quem contribuiu" if is_pt else "Who contributed",
        "recent": "Commits recentes" if is_pt else "Recent commits",
        "no_commits": "Nenhum commit encontrado neste período." if is_pt else "No commits found in this period.",
        "generated": "Gerado localmente com GitPulse · nenhum dado foi enviado para a internet." if is_pt else "Generated locally with GitPulse · no data was sent over the internet.",
        "commit": "commit" if is_pt else "commit",
        "commits_plural": "commits" if is_pt else "commits",
        "all_time": "no período selecionado" if is_pt else "in selected period",
        "filter": "filtro por autor" if is_pt else "author filter applied",
        "average": "média por dia ativo" if is_pt else "average commits per active day",
        "contributors_one": "autor" if is_pt else "contributor",
        "contributors_many": "autores" if is_pt else "contributors",
    }
    days_html, axis_html = _heatmap(period, summary.days, lang)
    active_total = sum(summary.days.values())
    average = f"{active_total / summary.active_days:.1f}" if summary.active_days else "0"
    author_filter_html = f'<span class="filter-chip">{_e(words["filter"])}</span>' if filtered_author else ""
    active_days_label = ("dia ativo" if summary.active_days == 1 else "dias ativos") if is_pt else ("active day" if summary.active_days == 1 else "active days")
    busiest_commit_label = "commit" if summary.busiest_day == 1 else "commits"
    recent_html = "".join(
        '<li class="commit-row">'
        f'<span class="commit-date">{_e(_date_label(item.day, lang))}</span>'
        f'<span class="commit-message">{_e(item.subject)}</span>'
        f'<span class="commit-meta"><code>{_e(item.short_hash)}</code> · {_e(item.author)}</span>'
        "</li>"
        for item in summary.commits[:8]
    ) or f'<li class="empty-state">{_e(words["no_commits"])}</li>'
    contributor_rows = "".join(
        f'<li><span class="person-name">{_e(name)}</span><span class="person-count">{count} { _e(words["commits"] if count != 1 else words["commit"])}</span></li>'
        for name, count in summary.authors.most_common(6)
    ) or f'<li class="empty-state">{_e(words["no_commits"])}</li>'
    today = datetime.now().astimezone().strftime("%d/%m/%Y" if is_pt else "%Y-%m-%d")
    title = f"GitPulse — {_e(repo_name)}"

    return f'''<!doctype html>
<html lang="{'pt-BR' if is_pt else 'en'}">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#0b1020">
<meta name="description" content="Relatório visual local do histórico Git.">
<title>{title}</title>
<style>
:root{{--bg:#0b1020;--panel:#111a2e;--panel2:#141f35;--line:#25324a;--text:#edf3ff;--muted:#91a0ba;--accent:#70e1b5;--blue:#82aaff;--gold:#f5ca75}}
*{{box-sizing:border-box}}body{{margin:0;background:radial-gradient(ellipse at 82% -8%,#25375b 0,transparent 38%),var(--bg);color:var(--text);font:15px/1.55 Inter,ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif}}
.shell{{max-width:1120px;margin:auto;padding:52px 28px 36px}}.topline{{display:flex;justify-content:space-between;align-items:center;gap:16px;margin-bottom:42px}}.brand{{display:flex;align-items:center;gap:10px;font-weight:750;letter-spacing:-.04em;font-size:19px}}.logo{{width:28px;height:28px;border-radius:9px;background:linear-gradient(135deg,#77e5ba,#7ca7ff);display:grid;place-items:center;color:#0b1020;font-size:15px;font-weight:900}}.privacy{{color:var(--muted);font-size:12px;border:1px solid var(--line);padding:7px 11px;border-radius:999px}}
.hero{{margin-bottom:30px}}.eyebrow{{color:var(--accent);font-weight:750;font-size:11px;letter-spacing:.18em}}h1{{font-size:clamp(35px,6vw,60px);letter-spacing:-.06em;line-height:1.02;margin:12px 0 10px}}.subtitle{{color:var(--muted);font-size:16px;margin:0}}.hero-meta{{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-top:23px;color:var(--muted);font-size:13px}}.repo-pill,.filter-chip{{color:var(--text);background:#1b2942;border:1px solid #2b3b58;padding:6px 10px;border-radius:8px;font-family:ui-monospace,monospace}}.dot{{width:4px;height:4px;border-radius:50%;background:#53627e}}
.stats{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:28px 0}}.stat,.panel{{background:linear-gradient(145deg,rgba(20,31,53,.94),rgba(15,24,42,.97));border:1px solid var(--line);border-radius:16px;box-shadow:0 16px 38px rgba(0,0,0,.12)}}.stat{{padding:18px 20px;min-height:112px}}.stat-label{{font-size:12px;color:var(--muted)}}.stat-value{{font-size:32px;letter-spacing:-.06em;font-weight:760;margin-top:4px}}.stat-foot{{font-size:11px;color:#72819d;margin-top:1px}}
.panel{{padding:24px;margin-top:14px}}.panel-head{{display:flex;justify-content:space-between;align-items:flex-start;gap:18px;margin-bottom:20px}}h2{{font-size:16px;letter-spacing:-.02em;margin:0}}.panel-note{{color:var(--muted);font-size:12px;margin-top:4px}}.heat-wrap{{display:flex;gap:12px;align-items:flex-start;overflow-x:auto;padding:3px 2px 10px}}.weekday-labels{{display:grid;grid-template-rows:repeat(7,12px);gap:4px;color:var(--muted);font-size:9px;line-height:12px;flex:0 0 24px}}.heat-scroll{{overflow-x:auto;min-width:0}}.month-axis{{display:grid;grid-auto-flow:column;grid-auto-columns:12px;gap:4px;height:16px;color:var(--muted);font-size:9px;margin-bottom:5px}}.heatmap{{display:grid;grid-template-rows:repeat(7,12px);grid-auto-columns:12px;grid-auto-flow:column;gap:4px}}.day{{width:12px;height:12px;border-radius:3px;background:#202c41;outline:none}}.day.empty{{background:transparent}}.level-1{{background:#285d56}}.level-2{{background:#338c70}}.level-3{{background:#4dc49b}}.level-4{{background:#80e7be}}.legend{{display:flex;align-items:center;gap:5px;font-size:10px;color:var(--muted);white-space:nowrap}}.legend .day{{display:inline-block}}.heat-footer{{display:flex;justify-content:space-between;gap:18px;align-items:center;margin-top:13px;color:var(--muted);font-size:11px}}
.lower-grid{{display:grid;grid-template-columns:1.25fr .75fr;gap:14px;margin-top:14px}}.monthly-chart{{height:150px;display:flex;align-items:stretch;gap:clamp(5px,1.2vw,14px);padding:5px 0 0;border-bottom:1px solid var(--line)}}.month{{flex:1;min-width:14px;display:flex;flex-direction:column;align-items:center;justify-content:flex-end;gap:8px;color:var(--muted);font-size:10px;overflow:hidden}}.bar-wrap{{height:115px;width:min(100%,22px);display:flex;align-items:flex-end}}.bar{{width:100%;min-height:2px;background:linear-gradient(180deg,var(--accent),#358f9c);border-radius:5px 5px 1px 1px;transition:filter .2s}}.month:hover .bar{{filter:brightness(1.25)}}.people-list,.commit-list{{list-style:none;margin:0;padding:0}}.people-list li{{display:flex;justify-content:space-between;gap:12px;padding:11px 0;border-bottom:1px solid rgba(37,50,74,.75)}}.people-list li:last-child{{border:0}}.person-name{{font-weight:600;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}}.person-count{{color:var(--muted);font-size:12px;white-space:nowrap}}.commit-list{{margin-top:0}}.commit-row{{display:grid;grid-template-columns:118px minmax(0,1fr) auto;gap:14px;padding:13px 0;border-bottom:1px solid rgba(37,50,74,.75);align-items:center}}.commit-row:last-child{{border:0}}.commit-date,.commit-meta{{font-size:11px;color:var(--muted);white-space:nowrap}}.commit-message{{font-size:13px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}}code{{color:var(--blue);font-size:11px}}.empty-state{{padding:18px 0;color:var(--muted);font-size:13px}}
footer{{display:flex;justify-content:space-between;gap:20px;margin-top:28px;padding-top:18px;border-top:1px solid var(--line);color:#75839c;font-size:11px}}@media(max-width:760px){{.shell{{padding:28px 16px}}.topline{{margin-bottom:32px}}.stats{{grid-template-columns:repeat(2,1fr)}}.lower-grid{{grid-template-columns:1fr}}.commit-row{{grid-template-columns:90px minmax(0,1fr);gap:7px 12px}}.commit-meta{{grid-column:2}}.heat-footer{{align-items:flex-start;flex-direction:column}}.panel{{padding:19px}}.privacy{{font-size:10px}}}}@media(max-width:400px){{.stat{{padding:15px}}.stat-value{{font-size:27px}}.commit-date{{font-size:10px}}}}
</style>
</head>
<body><main class="shell">
<div class="topline"><div class="brand"><span class="logo">g</span>gitpulse</div><div class="privacy">● &nbsp;offline · open source</div></div>
<header class="hero"><div class="eyebrow">{_e(words['eyebrow'])}</div><h1>{_e(repo_name)}</h1><p class="subtitle">{_e(words['subtitle'])}</p><div class="hero-meta"><span class="repo-pill">{_e(period.label)}</span>{author_filter_html}<span class="dot"></span><span>{_e(words['all_time'])}</span></div></header>
<section class="stats" aria-label="Summary">
<div class="stat"><div class="stat-label">{_e(words['commits'])}</div><div class="stat-value">{active_total:,}</div><div class="stat-foot">{_e(words['all_time'])}</div></div>
<div class="stat"><div class="stat-label">{_e(words['active'])}</div><div class="stat-value">{summary.active_days:,}</div><div class="stat-foot">{average} {_e(words['commits'])} · {_e(words['average'])}</div></div>
<div class="stat"><div class="stat-label">{_e(words['streak'])}</div><div class="stat-value">{summary.current_streak}</div><div class="stat-foot">{_e(words['days'])}</div></div>
<div class="stat"><div class="stat-label">{_e(words['best'])}</div><div class="stat-value">{summary.longest_streak}</div><div class="stat-foot">{_e(words['days'])}</div></div>
</section>
<section class="panel"><div class="panel-head"><div><h2>{_e(words['activity'])}</h2><div class="panel-note">{_e(_date_label(period.start, lang))} — {_e(_date_label(period.end, lang))}</div></div><div class="legend"><span>{_e(words['less'])}</span><i class="day level-0"></i><i class="day level-1"></i><i class="day level-2"></i><i class="day level-3"></i><i class="day level-4"></i><span>{_e(words['more'])}</span></div></div>
<div class="heat-wrap"><div class="weekday-labels">{axis_html[:axis_html.index('<span class="weekday-spacer"></span>')]}</div><div class="heat-scroll"><div class="month-axis">{axis_html[axis_html.index('<span class="weekday-spacer"></span>') + len('<span class="weekday-spacer"></span>'):]}</div><div class="heatmap" role="img" aria-label="Git contribution heatmap">{days_html}</div></div></div>
<div class="heat-footer"><span>{summary.active_days} {_e(active_days_label)} · {summary.busiest_day} {_e(busiest_commit_label)} {('no dia mais ativo' if is_pt else 'on busiest day')}</span><span>▧ &nbsp;{_e(words['less'])} &nbsp;→&nbsp; {_e(words['more'])}</span></div></section>
<div class="lower-grid"><section class="panel"><div class="panel-head"><div><h2>{_e(words['monthly'])}</h2><div class="panel-note">{_e(period.label)}</div></div></div><div class="monthly-chart" role="img" aria-label="Monthly commit chart">{_month_axis(period, summary.months, lang)}</div></section>
<section class="panel"><div class="panel-head"><div><h2>{_e(words['people'])}</h2><div class="panel-note">{len(summary.authors)} {_e(words['contributors_one'] if len(summary.authors) == 1 else words['contributors_many'])}</div></div></div><ul class="people-list">{contributor_rows}</ul></section></div>
<section class="panel"><div class="panel-head"><div><h2>{_e(words['recent'])}</h2><div class="panel-note">{_e(words['all_time'])}</div></div></div><ul class="commit-list">{recent_html}</ul></section>
<footer><span>{_e(words['generated'])}</span><span>{_e(today)}</span></footer>
</main></body></html>'''


def write_report(output: Path, content: str) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(content, encoding="utf-8")
