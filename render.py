#!/usr/bin/env python3
"""Render kyburz.dev from site/template.html, site/projects.json and a stats.json.

    python3 render.py --stats data/stats.json --out dist

Standard library only, no network. The Jarvis collector runs this with an
empty environment after it has written stats.json; you can run it locally
the same way to preview the site.

The template has markers of the form <!--@kind arg-->. Each is replaced with
content built from projects.json and stats.json.
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "site"

# Icons are from Lucide, ISC License, https://lucide.dev/license
STATUS = {
    "shipping": {"line": "Actively working on it, hopefully making it better",
                 "rule": "Commits in the last 14 days.",
                 "icon": '<circle cx="12" cy="12" r="3"/><path d="M3 12h6M15 12h6"/>'},
    "running": {"line": "Works. Not touching it.",
                "rule": "In use, or changed within the last 90 days.",
                "icon": '<path d="M22 12h-2.48a2 2 0 0 0-1.93 1.46l-2.35 8.36a.25.25 0 0 1-.48 0L9.24 2.18'
                        'a.25.25 0 0 0-.48 0l-2.35 8.36A2 2 0 0 1 4.49 12H2"/>'},
    "hibernating": {"line": "Resting. Might wake up again.",
                    "rule": "No changes for 90 to 180 days.",
                    "icon": '<path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/>'},
    "archived": {"line": "Studied by future archaeologists",
                 "rule": "No changes for more than 180 days.",
                 "icon": '<rect width="20" height="5" x="2" y="3" rx="1"/>'
                         '<path d="M4 8v11a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8M10 12h4"/>'},
}
PET_LINES = {
    "normal": "Everything nominal. All systems running.",
    "energetic": "Big week. I'm tired just watching.",
    "sleepy": "Zzz. Quiet week.",
    "worried": "Something in the homelab needs a look.",
}
MARKER = re.compile(r"<!--@([\w-]+)(?: ([\w-]+))?-->")


def esc(value) -> str:
    return html.escape(str(value), quote=True)


def fmt_num(value, unit: str = "") -> str:
    if value is None:
        return "–"
    if isinstance(value, float):
        text = f"{value:.1f}".rstrip("0").rstrip(".") if value < 100 else f"{value:.0f}"
    else:
        text = f"{value:,}".replace(",", " ")
    return text + unit


def fmt_day(iso: str, today: dt.date) -> str:
    day = dt.date.fromisoformat(iso[:10])
    text = f"{day.day} {day.strftime('%b')}"
    return text if day.year == today.year else f"{text} {day.year}"


def chart_svg(values: list, days: list[str], unit: str) -> str:
    """A line with gaps where a value is missing. Hovering a week shows its value."""
    real = [v for v in values if v is not None]
    lo, span = min(real), max(real) - min(real)
    step = 100 / max(len(values) - 1, 1)
    path, hits, pen = [], [], "M"
    for i, (value, day) in enumerate(zip(values, days)):
        if value is None:
            pen = "M"
            continue
        x, y = i * step, 94 - (value - lo) / span * 88 if span else 50
        # The extra zero-length step keeps a single week visible as a dot.
        path.append(f"{pen}{x:.2f} {y:.1f}" + ("h0" if pen == "M" else ""))
        pen = "L"
        hits.append(f'<rect x="{x - step / 2:.2f}" y="0" width="{step:.2f}" height="100">'
                    f"<title>Week ending {esc(day)}: {esc(fmt_num(value, unit))}</title></rect>")
    return (f'<svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">'
            f'<path d="{" ".join(path)}" vector-effect="non-scaling-stroke"/>{"".join(hits)}</svg>')


class Page:
    def __init__(self, stats: dict, meta: dict):
        self.stats = stats
        self.projects = stats["projects"]
        self.meta = {m["id"]: m for m in meta["projects"]}
        self.today = dt.date.fromisoformat(stats["generated_at"][:10])
        self.mood = stats.get("mood") if stats.get("mood") in PET_LINES else "normal"

    def status(self, pid: str) -> str:
        status = self.projects.get(pid, {}).get("status")
        return status if status in STATUS else "archived"

    def status_html(self, pid: str) -> str:
        status = self.status(pid)
        return (f'<span class="status" title="{STATUS[status]["rule"]}"><svg class="icon" viewBox="0 0 24 24" '
                f'aria-hidden="true">{STATUS[status]["icon"]}</svg>{status.capitalize()}</span>')

    def chart(self, pid: str, key: str, label: str, unit: str = "") -> str:
        weeks = list(zip(self.projects.get(pid, {}).get(key) or [], self.stats.get("weeks") or []))
        while weeks and weeks[-1][0] is None:  # this week is not complete yet
            weeks.pop()
        values = [v for v, _ in weeks]
        real = [v for v in values if v is not None]
        if not real:
            return f'<p class="muted">{esc(label)}: no history yet</p>'
        days = [fmt_day(w, self.today) for _, w in weeks]
        low, high = fmt_num(min(real), unit), fmt_num(max(real), unit)
        return (f'<figure><figcaption>{esc(label)}</figcaption>'
                f'<div class="plot" role="img" aria-label="{esc(label)}, {days[0]} to {days[-1]}, between {low} and {high}">'
                f'{chart_svg(values, days, unit)}<span>{high}</span><span>{low}</span></div>'
                f'<div class="ends"><span>{days[0]}</span><span>{days[-1]}</span></div></figure>')

    def project(self, pid: str) -> str:
        """The text half of a selected project; its picture is in the template."""
        m, p = self.meta[pid], self.projects.get(pid, {})
        line = "Showing the last good numbers" if p.get("stale") else STATUS[self.status(pid)]["line"]
        numbers = "".join(
            f'<div><dt>{esc(n["label"])}</dt><dd>'
            f'{n.get("prefix", "") if p.get(n["key"]) is not None else ""}{fmt_num(p.get(n["key"]), n.get("unit", ""))}'
            "</dd></div>" for n in m["numbers"])
        link = f'<a class="link" href="{esc(m["href"])}">Open {esc(m["href"].split("//")[1])}</a>' if m.get("href") else ""
        return (f'<h3>{esc(m["name"])}</h3><p class="muted">{esc(m["desc"])}</p>'
                f'<p class="state">{self.status_html(pid)}<span class="muted">{line}</span></p>'
                f'<dl>{numbers}</dl>{self.chart(pid, **m["chart"])}{link}')

    def row(self, pid: str) -> str:
        m, last = self.meta[pid], self.projects.get(pid, {}).get("last_activity")
        name = esc(m["name"])
        name = f'<a href="{esc(m["href"])}">{name}</a>' if m.get("href") else f"<strong>{name}</strong>"
        when = f'<time datetime="{last}">{fmt_day(last, self.today)}</time>' if last else "<time>in use</time>"
        return f'<li>{name}<p>{esc(m["desc"])}</p>{self.status_html(pid)}{when}</li>'

    def more_projects(self, template: str) -> str:
        """Every project that has no place of its own in the template, newest first within a status."""
        selected = {arg for kind, arg in MARKER.findall(template) if kind == "project"}
        listed = [pid for pid in self.meta if pid not in selected]
        listed.sort(key=lambda pid: self.projects.get(pid, {}).get("last_activity") or "", reverse=True)
        listed.sort(key=lambda pid: list(STATUS).index(self.status(pid)))
        return "\n".join(map(self.row, listed))

    def render(self, template: str) -> str:
        def fill(match):
            kind, arg = match.groups()
            if kind == "project":
                return self.project(arg)
            if kind == "more-projects":
                return self.more_projects(template)
            if kind == "pet":
                return (f'<img src="images/pet-{self.mood}.webp" width="320" height="320" '
                        f'alt="Simon’s mascot in its {self.mood} mood">'
                        f'<p class="muted">{esc(PET_LINES[self.mood])}</p>')
            if kind == "updated":
                return fmt_day(self.stats["generated_at"], self.today)
            raise ValueError(f"unknown marker {kind}")

        return MARKER.sub(fill, template)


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
    shutil.copy(SITE / "theme.css", out / "theme.css")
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
