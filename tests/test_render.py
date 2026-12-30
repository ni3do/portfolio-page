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


def page(stats=None):
    return render.Page(stats or STATS, META).render(TEMPLATE)


class Render(unittest.TestCase):
    def test_no_markers_left(self):
        out = page()
        self.assertNotIn("<!--@", out)
        self.assertNotIn("<!--/@", out)

    def test_overview_lists_every_project_that_is_not_selected(self):
        out = page()
        selected = re.findall(r'<article[^>]* id="([^"]+)"', out)
        overview = re.findall(r'id="ov-([^"]+)"', out)
        self.assertTrue(selected)
        self.assertCountEqual(selected + overview, [m["id"] for m in META["projects"]])
        self.assertIn(f"{len(overview)} more projects", out)

    def test_numbers_come_from_stats(self):
        stats = copy.deepcopy(STATS)
        stats["projects"]["artifact-publisher"]["value"] = 4242
        stats["projects"]["second-brain"]["value"] = 512
        out = page(stats)
        self.assertIn("4 242", out)
        self.assertIn('<span class="metric-big">512</span>', out)

    def test_status_drives_badge_footer_and_colour(self):
        stats = copy.deepcopy(STATS)
        stats["projects"]["kymono"]["status"] = "hibernating"
        out = page(stats)
        card = out[out.index('id="kymono"'):]
        card = card[:card.index("</article>")]
        self.assertIn("badge-hibernating", card)
        self.assertIn("Resting. Might wake up again.", card)
        self.assertIn("#E0AF68", card)

    def test_missing_values_show_a_dash(self):
        stats = copy.deepcopy(STATS)
        stats["projects"]["homelab"] = {"status": "running"}
        out = page(stats)
        card = out[out.index('id="homelab"'):]
        self.assertIn('<span class="metric-big">–</span>', card)

    def test_mood_attribute(self):
        stats = copy.deepcopy(STATS)
        stats["mood"] = "worried"
        out = page(stats)
        self.assertIn('<body data-mood="worried">', out)
        self.assertEqual(re.findall(r'src="images/pet-[^"]+\.webp"', out), ['src="images/pet-worried.webp"'])
        self.assertNotIn("pet-state-dot", out)
        stats["mood"] = "<script>"
        self.assertIn('<body data-mood="normal">', page(stats))

    def test_unrendered_template_has_a_working_mascot_image(self):
        image = re.search(r'<img\s+class="pet-img"[^>]+>', TEMPLATE)
        self.assertIsNotNone(image)
        self.assertIn('src="images/pet-normal.webp"', image.group())
        self.assertNotIn("<!--", image.group())

    def test_homelab_uses_plex_hours_for_its_charts(self):
        stats = copy.deepcopy(STATS)
        stats["weeks"] = ["2026-11-15", "2026-11-22", "2026-11-29", "2026-12-06"]
        stats["projects"]["homelab"]["plex_hours_weekly"] = [5.0, 0.0, 9.5, None]
        out = page(stats)
        featured = out.split('id="homelab"', 1)[1].split("</article>", 1)[0]
        overview = render.Page(stats, META).overview_card("homelab")
        self.assertIn("Plex watch hours per completed week", featured)
        self.assertIn("Plex watch hours per completed week", overview)
        self.assertNotIn("Commits per week", featured + overview)
        self.assertIn('<text class="chart-label" x="8" y="101">15 Nov</text>', featured)
        self.assertIn(">9.5 h</text>", featured)
        self.assertIn("<title>Week ending 22 Nov · 0 h</title>", featured)
        self.assertIn("<title>Week ending 29 Nov · 9.5 h</title>", overview)
        self.assertNotIn("Week ending 6 Dec", featured + overview)

    def test_text_is_escaped(self):
        meta = copy.deepcopy(META)
        next(m for m in meta["projects"] if m["id"] == "kymise")["desc"] = "<b>x</b>"
        out = render.Page(STATS, meta).render(TEMPLATE)
        self.assertIn("&lt;b&gt;x&lt;/b&gt;", out)

    def test_spark_gaps(self):
        svg = render.spark_svg([None, None, 1, 2, None, 3, 4], "#fff", "t")
        self.assertEqual(svg.count("M"), 3)  # two runs plus the area path
        self.assertEqual(svg.count('class="chart-hit"'), 4)

    def test_training_has_no_dates_or_places(self):
        out = page()
        self.assertNotIn("start_date", json.dumps(STATS["projects"]["training"]))
        self.assertNotRegex(json.dumps(STATS["projects"]["training"]), r"\d{4}-\d{2}-\d{2}")

    def test_training_appears_only_in_all_projects(self):
        out = page()
        self.assertNotIn('id="training"', out)
        self.assertIn('id="ov-training"', out)

    def test_build_writes_site(self):
        with tempfile.TemporaryDirectory() as tmp:
            render.build(ROOT / "data" / "stats.json", Path(tmp) / "dist")
            dist = Path(tmp) / "dist"
            self.assertTrue((dist / "index.html").exists())
            self.assertTrue((dist / "images" / "pet-normal.webp").exists())
            public = json.loads((dist / "stats.json").read_text())
            self.assertNotIn("sources", public)

    def test_referenced_images_exist(self):
        out = page()
        for src in set(re.findall(r"images/[\w.-]+", out)):
            self.assertTrue((ROOT / "site" / src).exists(), src)


if __name__ == "__main__":
    unittest.main()
