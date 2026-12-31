"""Run: python3 -m unittest discover -s tests -v"""

import copy
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import render  # noqa: E402

STATS = json.loads((ROOT / "data" / "stats.json").read_text())
META = json.loads((ROOT / "site" / "projects.json").read_text())
TEMPLATE = (ROOT / "site" / "template.html").read_text()
THEME = (ROOT / "site" / "theme.css").read_text()


def page(**changes):
    """The page, with values replaced per project: page(homelab={"apps": 3})."""
    stats = copy.deepcopy(STATS)
    for pid, values in changes.items():
        stats["projects"][pid.replace("_", "-")].update(values)
    return render.Page(stats, META).render(TEMPLATE)


def selected(out, pid):
    return out.split(f'id="{pid}"', 1)[1].split("</article>", 1)[0]


class Render(unittest.TestCase):
    def test_every_project_is_listed_exactly_once(self):
        out = page()
        self.assertNotIn("<!--@", out)
        for m in META["projects"]:
            name = re.escape(render.esc(m["name"]))
            found = re.findall(rf"<h3>{name}</h3>|<li>(?:<a [^>]+>|<strong>){name}<", out)
            self.assertEqual(len(found), 1, m["name"])

    def test_numbers_come_from_stats(self):
        out = page(artifact_publisher={"value": 4242}, second_brain={"added_30d": 7}, homelab={"plex_hours_30d": 214.6})
        self.assertIn("<dd>4 242</dd>", out)
        self.assertIn("<dd>+7</dd>", out)
        self.assertIn("<dd>215 h</dd>", out)

    def test_missing_values_show_a_dash(self):
        out = page(second_brain={"value": None, "added_30d": None, "history": []})
        self.assertEqual(selected(out, "second-brain").count("<dd>–</dd>"), 2)
        self.assertIn("no history yet", selected(out, "second-brain"))

    def test_status_is_an_icon_and_a_word(self):
        card = selected(page(kymono={"status": "hibernating"}), "kymono")
        self.assertIn("</svg>Hibernating</span>", card)
        self.assertIn("Resting. Might wake up again.", card)

    def test_stale_numbers_say_so(self):
        self.assertIn("Showing the last good numbers", selected(page(kymono={"stale": True}), "kymono"))

    def test_chart_leaves_out_the_running_week_and_keeps_gaps(self):
        stats = copy.deepcopy(STATS)
        stats["weeks"] = ["2026-11-15", "2026-11-22", "2026-11-29", "2026-12-06", "2026-12-13"]
        stats["projects"]["homelab"]["plex_hours_weekly"] = [5.0, None, 0.0, 9.5, None]
        card = selected(render.Page(stats, META).render(TEMPLATE), "homelab")
        self.assertIn("<title>Week ending 6 Dec: 9.5 h</title>", card)
        self.assertIn("<title>Week ending 29 Nov: 0 h</title>", card)
        self.assertNotIn("22 Nov", card)
        self.assertNotIn("13 Dec", card)
        self.assertEqual(re.search(r'<path d="(M[^"]+)" vector', card).group(1).count("M"), 2)

    def test_mood_picks_the_mascot(self):
        stats = copy.deepcopy(STATS)
        for mood, image in (("worried", "worried"), ("<script>", "normal")):
            stats["mood"] = mood
            out = render.Page(stats, META).render(TEMPLATE)
            self.assertEqual(re.findall(r"images/pet-(\w+)\.webp", out), [image])

    def test_text_is_escaped(self):
        meta = copy.deepcopy(META)
        for m in meta["projects"]:
            m["desc"] = "<b>x</b>"
        out = render.Page(STATS, meta).render(TEMPLATE)
        self.assertEqual(out.count("&lt;b&gt;x&lt;/b&gt;"), len(meta["projects"]))
        self.assertNotIn("<b>x</b>", out)

    def test_training_has_no_dates(self):
        self.assertNotRegex(json.dumps(STATS["projects"]["training"]), r"\d{4}-\d{2}-\d{2}|start_date")

    def test_build_writes_everything_the_page_uses(self):
        with tempfile.TemporaryDirectory() as tmp:
            dist = Path(tmp) / "dist"
            render.build(ROOT / "data" / "stats.json", dist)
            out = (dist / "index.html").read_text()
            used = set(re.findall(r'(?:src|srcset)="([^"]+)"|href="([\w./-]+\.\w+)"', out))
            for path in (a or b for a, b in used):
                if path.startswith("https://stats.kyburz.dev/"):  # the visit counter, our only outside files
                    continue
                self.assertTrue((dist / path).exists(), path)
            self.assertNotIn("sources", json.loads((dist / "stats.json").read_text()))


class DesignRules(unittest.TestCase):
    """The rules of design/DESIGN.md in ni3do/k-lab that can be read from the source."""

    CSS = re.search(r"<style>(.*?)</style>", TEMPLATE, re.S).group(1)

    def test_no_colours_outside_the_design_system(self):
        colours = re.findall(r"#[0-9a-fA-F]{3,8}\b|\b(?:rgb|hsl|oklch)a?\(", self.CSS + (ROOT / "render.py").read_text())
        self.assertEqual(colours, [], "use a variable from site/theme.css")

    def test_every_variable_exists(self):
        used = set(re.findall(r"var\((--[\w-]+)", self.CSS))
        self.assertEqual({v for v in used if f"{v}:" not in THEME}, set())

    def test_one_main_button(self):
        self.assertEqual(page().count('class="btn"'), 1)

    def test_no_web_fonts(self):
        self.assertNotRegex(TEMPLATE, r"@font-face|fonts\.googleapis")


if __name__ == "__main__":
    unittest.main()
