#!/usr/bin/env python3
"""Render kyburz.dev from site/template.html, site/projects.json and a stats.json.

    python3 render.py --stats data/stats.json --out dist

Standard library only, no network. The Jarvis collector runs this with an
empty environment after it has written stats.json; you can run it locally
the same way to preview the site.

The template is the approved page with markers of the form
<!--@kind arg-->current content<!--/@-->. Each marker's content is replaced;
the markers themselves are removed from the output.
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import math
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "site"

STATUS = {
    "shipping": {"label": "SHIPPING", "color": "#73DACA", "dot": "",
                 "oneliner": "Actively working on it, hopefully making it better",
                 "rule": "Shipping: commits in the last 14 days."},
    "running": {"label": "RUNNING", "color": "#9ECE6A", "dot": "is-running",
                "oneliner": "Works. Not touching it.",
                "rule": "Running: in use, or changed within the last 90 days."},
    "hibernating": {"label": "HIBERNATING", "color": "#E0AF68", "dot": "is-hibernating",
                    "oneliner": "Resting. Might wake up again.",
                    "rule": "Hibernating: no changes for 90 to 180 days."},
    "archived": {"label": "ARCHIVED", "color": "#8B9AE0", "dot": "is-archived",
                 "oneliner": "Studied by future archaeologists",
                 "rule": "Archived: finished, or no changes for more than 180 days."},
}
STATUS_ORDER = ["shipping", "running", "hibernating", "archived"]
PET_LINES = {
    "normal": "Everything nominal. All systems running.",
    "energetic": "Big week. I'm tired just watching.",
    "sleepy": "Zzz. Quiet week.",
    "worried": "Something in the homelab needs a look.",
}
DASH = "–"
MARKER = re.compile(r"<!--@([\w-]+)(?: ([\w-]+))?-->(.*?)<!--/@-->", re.S)


def esc(value) -> str:
    return html.escape(str(value), quote=True)


def fmt_num(value, unit: str = "") -> str:
    if value is None:
        return DASH
    if isinstance(value, float):
        text = f"{value:.1f}".rstrip("0").rstrip(".") if value < 100 else f"{value:.0f}"
    else:
        text = f"{value:,}".replace(",", " ")
    return text + unit


def fmt_day(iso: str | None, today: dt.date) -> str | None:
    if not iso:
        return None
    day = dt.date.fromisoformat(iso[:10])
    text = f"{day.day} {day.strftime('%b')}"
    return text if day.year == today.year else f"{text} {day.year}"


# ------------------------------------------------------------------ charts


def point_title(value, index: int, labels: list[str], unit: str) -> str:
    date = labels[index] if index < len(labels) else None
    week = f"Week ending {date}" if date else f"Week {index + 1}"
    return f"<title>{esc(week)} · {esc(fmt_num(value, unit))}</title>"


def spark_svg(values: list, color: str, uid: str, labels: list[str] | None = None, unit: str = "") -> str:
    """Render the trend chart, leaving gaps where a value is missing."""
    n = len(values)
    real = [v for v in values if v is not None]
    lines = ['<svg viewBox="0 0 360 104" fill="none">',
             f'<defs><linearGradient id="spark-{uid}" x1="0" y1="0" x2="0" y2="1">'
             f'<stop offset="0%" stop-color="{color}" stop-opacity="0.28"/>'
             f'<stop offset="100%" stop-color="{color}" stop-opacity="0"/></linearGradient></defs>',
             *[f'<line x1="8" y1="{y}" x2="308" y2="{y}" stroke="#2E3866" '
               'stroke-dasharray="3 3" stroke-width="1"/>' for y in (14, 46, 78)]]
    if not real:
        lines.append("</svg>")
        return "".join(lines)
    lo, hi = min(real), max(real)
    span = hi - lo
    labels = labels or []
    step = 300 / max(n - 1, 1)

    def xy(i, v):
        x = 158 if n == 1 else 8 + i * step
        y = 46 if span == 0 else 78 - (v - lo) / span * 64
        return round(x), round(y)

    runs, cur = [], []
    for i, v in enumerate(values):
        if v is None:
            if cur:
                runs.append(cur)
            cur = []
        else:
            cur.append(xy(i, v))
    if cur:
        runs.append(cur)
    path = " ".join("M" + " L".join(f"{x} {y}" for x, y in run) if len(run) > 1 else f"M{run[0][0]} {run[0][1]}"
                    for run in runs)
    last = runs[-1]
    if len(last) > 1:
        area = "M" + " L".join(f"{x} {y}" for x, y in last) + f" L{last[-1][0]} 83 L{last[0][0]} 83 Z"
        lines.append(f'<path d="{area}" fill="url(#spark-{uid})"/>')
    lines.append(f'<path class="spark-path" d="{path}" stroke="{color}" stroke-width="1.8" '
                 'stroke-linecap="round" stroke-linejoin="round"/>')
    lines.append(f'<circle cx="{last[-1][0]}" cy="{last[-1][1]}" r="3" fill="{color}"/>')
    for y, value in ((18, hi), (82, lo)) if span else ((50, hi),):
        lines.append(f'<text class="chart-label" x="354" y="{y}" text-anchor="end">{esc(fmt_num(value, unit))}</text>')
    if labels and labels[0]:
        lines.append(f'<text class="chart-label" x="8" y="101">{esc(labels[0])}</text>')
    if len(labels) == n and n > 1 and labels[-1]:
        lines.append(f'<text class="chart-label" x="308" y="101" text-anchor="end">{esc(labels[-1])}</text>')
    for i, value in enumerate(values):
        if value is None:
            continue
        x, _ = xy(i, value)
        left, right = max(0, x - step / 2), min(312, x + step / 2)
        lines.append(f'<rect class="chart-hit" x="{left:.1f}" y="7" width="{right - left:.1f}" '
                     f'height="77" fill="transparent">{point_title(value, i, labels, unit)}</rect>')
    lines.append("</svg>")
    return "".join(lines)


def mini_bars(values: list, width: int = 112, height: int = 24, gap: int = 6,
              color: str = "#9ECE6A", last_color: str = "#73DACA", skip_missing: bool = False,
              labels: list[str] | None = None, unit: str = "") -> str:
    n = len(values)
    bar = (width - gap * (n - 1) - 4) / n
    top = max([v or 0 for v in values] + [1])
    out = [f'<svg viewBox="0 0 {width} {height}" width="{width}" height="{height}" fill="none" aria-hidden="true">']
    for i, v in enumerate(values):
        if v is None and skip_missing:
            continue
        h = max(2, round((v or 0) / top * (height - 5)))
        x = 2 + i * (bar + gap)
        fill = last_color if i == n - 1 else color
        title = point_title(v, i, labels or [], unit) if v is not None else ""
        out.append(f'<rect x="{x:.0f}" y="{height - 2 - h}" width="{bar:.0f}" height="{h}" '
                   f'rx="1.5" fill="{fill}">{title}</rect>')
    out.append("</svg>")
    return "".join(out)


def training_bars(history: list, weeks: list[str], today: dt.date) -> str:
    vals = [(v or 0) for v in history[-4:]]
    labels = [fmt_day(w, today) or "" for w in weeks[-4:]]
    top = max(4, math.ceil(max(vals + [0]) / 2) * 2)
    strokes = ["#7AA2F7", "#7AA2F7", "#C77DFF", "#9ECE6A"]
    out = [f'<text x="394" y="25" font-family="Gelasio, serif" font-size="14" fill="#ADBAFF">{fmt_num(top)}h</text>',
           f'<text x="394" y="110" font-family="Gelasio, serif" font-size="14" fill="#ADBAFF">{fmt_num(top / 2)}h</text>',
           '<text x="394" y="195" font-family="Gelasio, serif" font-size="14" fill="#ADBAFF">0h</text>']
    for i, v in enumerate(vals):
        h = max(2, round(v / top * 170))
        x = 38 + i * 90
        sw = "1.2" if i >= 2 else "1"
        out.append(f'<rect x="{x}" y="{190 - h}" width="52" height="{h}" rx="5" fill="#2E3E73" '
                   f'stroke="{strokes[i]}" stroke-width="{sw}">{point_title(v, i, labels, " h")}</rect>')
    for i, label in enumerate(labels):
        out.append(f'<text x="{64 + i * 90}" y="216" text-anchor="middle" font-family="Arimo, sans-serif" '
                   f'font-size="14" fill="#ADBAFF">{esc(label)}</text>')
    return "\n                  ".join(out)


# ----------------------------------------------------------------- context


class Page:
    SPARKS = {
        "artifact-publisher": ("history", "Artifacts published, cumulative, last 14 weeks"),
        "homelab": ("plex_hours_weekly", "Plex watch hours per completed week"),
        "training": ("history", "Training hours per week, last 14 weeks"),
        "second-brain": ("history", "Wiki pages, last 14 weeks"),
        "kymono": ("history", "Wardrobe items tracked, last 14 weeks"),
    }

    def __init__(self, stats: dict, meta: dict):
        self.stats = stats
        self.p = stats.get("projects", {})
        self.meta = {m["id"]: m for m in meta["projects"]}
        self.today = dt.date.fromisoformat(stats["generated_at"][:10])
        mood = stats.get("mood")
        self.mood = mood if isinstance(mood, str) and mood in PET_LINES else "normal"

    def proj(self, pid: str) -> dict:
        return self.p.get(pid) or {}

    def status(self, pid: str) -> str:
        s = self.proj(pid).get("status")
        return s if s in STATUS else "archived"

    def tooltip(self, pid: str) -> str:
        st = STATUS[self.status(pid)]
        m = self.meta.get(pid, {})
        p = self.proj(pid)
        driver = m.get("driver", "")
        if pid == "training" and p.get("hours_30d") is not None:
            driver = f"use: {fmt_num(p['hours_30d'])} h of training logged in the last 30 days"
        elif pid == "second-brain" and p.get("added_30d") is not None:
            driver = f"use: {p['added_30d']} pages added in the last 30 days"
        elif pid == "homelab" and (p.get("argo") or {}).get("total"):
            a = p["argo"]
            driver = f"use: {a['healthy']} of {a['total']} Argo CD apps healthy"
        text = st["rule"]
        if driver == "finished":
            text += " Finished."
        elif driver:
            text += f" Driven by {driver}"
            day = fmt_day(p.get("last_activity"), self.today)
            text += f"; last on {day}." if day and driver.startswith("commits") else "."
        if p.get("stale"):
            text += " Today's refresh failed, so this shows the last good value."
        return text

    # markers -------------------------------------------------------------

    def primary(self, pid):
        p = self.proj(pid)
        if pid == "homelab":
            return fmt_num(p.get("apps", p.get("value")))
        if pid == "training":
            return fmt_num(p.get("hours_30d", p.get("value")), " h")
        return fmt_num(p.get("value"))

    def secondary(self, pid, old):
        p = self.proj(pid)
        if pid == "homelab":
            hours = p.get("plex_hours_30d")
            value, label = fmt_num(hours, " h"), "plex · last 30 days"
        elif pid == "second-brain":
            added = p.get("added_30d")
            value, label = (DASH if added is None else f"+{added}"), "in 30 days"
        elif pid == "kymono":
            value, label = fmt_num(p.get("voice_notes")), "voice notes"
        else:
            return old
        return ('<div class="metric-secondary">\n                <span class="metric-small">'
                f'{esc(value)}</span>\n                <span class="metric-label">{esc(label)}</span>\n'
                '              </div>')

    def week_in_progress(self) -> bool:
        weeks = self.stats.get("weeks") or []
        return bool(weeks) and weeks[-1] != self.stats["generated_at"][:10]

    def plex_weeks(self) -> list:
        values = self.proj("homelab").get("plex_hours_weekly") or []
        return values[:-1] if values and values[-1] is None else values

    def chart_weeks(self, length: int) -> list[str]:
        return [fmt_day(week, self.today) or "" for week in (self.stats.get("weeks") or [])[:length]]

    def spark(self, pid):
        key, label = self.SPARKS[pid]
        values = self.proj(pid).get(key) or []
        if pid == "homelab":
            values = self.plex_weeks()
            if not any(value is not None for value in values):
                return '<div class="telemetry-spark"><span class="telemetry-live">Plex history unavailable</span></div>'
        if pid == "training" and self.week_in_progress():
            values = values[:-1]  # a half-finished week reads like a drop
        color = STATUS[self.status(pid)]["color"]
        unit = " h" if pid in ("homelab", "training") else ""
        graph = spark_svg(values, color, pid, self.chart_weeks(len(values)), unit)
        return f'<div class="telemetry-spark" role="img" aria-label="{esc(label)}">\n              {graph}\n            </div>'

    def meta_block(self, pid):
        st = STATUS[self.status(pid)]
        dot = f'live-dot {st["dot"]}'.strip()
        live = "last good value" if self.proj(pid).get("stale") else "updated daily"
        return ('<div class="telemetry-meta">\n              <span class="telemetry-live">'
                f'<span class="{dot}" aria-hidden="true"></span> {live}</span>\n              '
                f'<span class="status-badge badge-{self.status(pid)}" title="{esc(self.tooltip(pid))}" '
                f'tabindex="0">{st["label"]}</span>\n            </div>')

    def footer(self, pid):
        st = STATUS[self.status(pid)]
        return ('<span class="card-footer-text">\n              '
                f'<span class="footer-status">{st["label"]}</span>\n              '
                f'<span class="footer-oneliner">{esc(st["oneliner"])}</span>\n            </span>')

    def overview_cards(self) -> str:
        rank = {s: i for i, s in enumerate(STATUS_ORDER)}
        order = {pid: i for i, pid in enumerate(self.meta)}
        ids = sorted(self.meta, key=lambda pid: (rank[self.status(pid)],
                                  -(dt.date.fromisoformat(self.proj(pid)["last_activity"]).toordinal()
                                    if self.proj(pid).get("last_activity") else 0),
                                  order[pid]))
        return "\n".join(self.overview_card(pid) for pid in ids)

    def overview_card(self, pid) -> str:
        m, p = self.meta[pid], self.proj(pid)
        st = STATUS[self.status(pid)]
        metric = ""
        if m.get("metric"):
            fields = {k: fmt_num(v) for k, v in p.items() if isinstance(v, (int, float)) and not isinstance(v, bool)}
            try:
                metric = m["metric"].format(**fields)
            except KeyError:
                metric = ""
        when = fmt_day(p.get("last_activity"), self.today)
        when_text = f"changed {when}" if when else ("finished" if m.get("driver") == "finished" else "in use")
        bits = [f'<span class="status-badge badge-{self.status(pid)}" title="{esc(self.tooltip(pid))}" '
                f'tabindex="0">{st["label"]}</span>', f'<span>{esc(when_text)}</span>']
        if metric:
            bits.append(f'<span class="ov-metric">{esc(metric)}</span>')
        tag_open, tag_close = "div", "div"
        attrs = f'class="ov-card" id="ov-{esc(pid)}"'
        if m.get("href"):
            tag_open = "a"
            tag_close = "a"
            ext = m["href"].startswith("http")
            attrs += f' href="{esc(m["href"])}"' + (' target="_blank" rel="noopener noreferrer"' if ext else "")
        return (f'          <{tag_open} {attrs}>\n'
                f'            {self.thumb(pid)}\n'
                '            <div class="ov-body">\n'
                f'              <div class="ov-top"><h3 class="ov-title">{esc(m["name"])}</h3>'
                f'<span class="card-tag">{esc(m["tag"])}</span></div>\n'
                f'              <p class="ov-desc">{esc(m["desc"])}</p>\n'
                f'              <div class="ov-meta">{"".join(bits)}</div>\n'
                '            </div>\n'
                f'          </{tag_close}>')

    def thumb(self, pid) -> str:
        m, p = self.meta[pid], self.proj(pid)
        t = m.get("thumb")
        if t and t["kind"] == "wide":
            return (f'<div class="ov-thumb"><img class="ov-wide" src="{esc(t["src"])}" alt="{esc(t["alt"])}" '
                    f'loading="lazy" width="{esc(t.get("width", 1200))}" height="{esc(t.get("height", 712))}"></div>')
        if t and t["kind"] == "phones":
            imgs = "".join(f'<img class="ov-phone" src="{esc(s)}" alt="" loading="lazy" width="360" height="783">'
                           for s in t["src"])
            return f'<div class="ov-thumb" role="img" aria-label="{esc(t["alt"])}">{imgs}</div>'
        series, label = None, ""
        if pid == "homelab":
            series, label = self.plex_weeks(), self.SPARKS[pid][1]
            if not any(value is not None for value in series):
                return '<div class="ov-thumb ov-thumb-empty">Plex history unavailable</div>'
        elif any(p.get("commits_weekly") or []):
            series, label = p["commits_weekly"], "Commits per week, last 14 weeks"
        elif any(v for v in (p.get("history") or []) if v):
            series, label = p["history"], self.SPARKS.get(pid, ("", "Last 14 weeks"))[1]
        if series:
            bars = mini_bars(series, width=280, height=96, gap=6, color="#2E3E73",
                             last_color=STATUS[self.status(pid)]["color"], skip_missing=pid == "homelab",
                             labels=self.chart_weeks(len(series)), unit=" h" if pid == "homelab" else "")
            return (f'<div class="ov-thumb" role="img" aria-label="{esc(label)}">'
                    f'{bars}</div>')
        if m.get("driver") == "finished":
            text = "Finished"
        elif "commits_weekly" in p:
            text = "Quiet for 14 weeks"
        else:
            text = "No chart yet"
        return f'<div class="ov-thumb ov-thumb-empty">{text}</div>'

    def render(self, template: str) -> str:
        p = self.proj
        weeks = self.stats.get("weeks") or []

        def sub(match):
            kind, arg, old = match.group(1), match.group(2), match.group(3)
            if kind == "primary":
                return esc(self.primary(arg))
            if kind == "secondary":
                return self.secondary(arg, old)
            if kind == "spark":
                return self.spark(arg)
            if kind == "meta":
                return self.meta_block(arg)
            if kind == "footer":
                return self.footer(arg)
            if kind == "apps-tile":
                return esc(f"{fmt_num(p('homelab').get('apps'))} apps in Git")
            if kind == "plex-bars":
                history = self.plex_weeks()
                values = history[-8:]
                if not any(value is not None for value in values):
                    return '<div class="homelab-sub">History unavailable</div>'
                bars = mini_bars(values, height=40, skip_missing=True,
                                 labels=self.chart_weeks(len(history))[-8:], unit=" h")
                return ('<div role="img" aria-label="Plex watch hours per week, last 8 completed weeks">'
                        f'{bars}</div>')
            if kind == "training-bars":
                hist, wk = p("training").get("history") or [0] * 4, weeks or [""] * 4
                if self.week_in_progress():
                    hist, wk = hist[:-1], wk[:-1]
                return training_bars(hist, wk, self.today)
            if kind == "overview":
                return self.overview_cards()
            if kind == "overview-note":
                return esc(f"{len(self.meta)} projects, newest activity first. "
                           f"Statuses as of {fmt_day(self.stats['generated_at'], self.today)}.")
            if kind == "footer-note":
                return esc(f"numbers from my homelab, updated daily · last run {fmt_day(self.stats['generated_at'], self.today)}")
            if kind == "mood":
                return self.mood
            if kind == "pet-image":
                return (f'<img class="pet-img" src="images/pet-{self.mood}.webp" width="320" height="320" '
                        f'alt="Simon’s mascot in its {self.mood} mood">')
            if kind == "pet-speech":
                return esc(PET_LINES[self.mood])
            raise ValueError(f"unknown marker {kind}")

        out = MARKER.sub(sub, template)
        if "<!--@" in out:
            raise ValueError("unrendered marker left in output")
        return out


def public_stats(stats: dict) -> dict:
    """The copy served as /stats.json: aggregates only, no error details."""
    return {
        "generated_at": stats.get("generated_at"),
        "weeks": stats.get("weeks"),
        "mood": stats.get("mood"),
        "projects": stats.get("projects"),
    }


def build(stats_path: Path, out: Path) -> None:
    stats = json.loads(stats_path.read_text())
    meta = json.loads((SITE / "projects.json").read_text())
    page = Page(stats, meta).render((SITE / "template.html").read_text())
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(SITE / "images", out / "images")
    (out / "index.html").write_text(page)
    (out / "stats.json").write_text(json.dumps(public_stats(stats), indent=1, ensure_ascii=False) + "\n")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Render kyburz.dev")
    ap.add_argument("--stats", default=str(ROOT / "data" / "stats.json"))
    ap.add_argument("--out", default=str(ROOT / "dist"))
    args = ap.parse_args(argv)
    build(Path(args.stats), Path(args.out))
    print(f"rendered {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
