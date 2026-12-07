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

    def test_every_project_in_overview(self):
        out = page()
        for m in META["projects"]:
            self.assertIn(f'id="ov-{m["id"]}"', out)

    def test_numbers_come_from_stats(self):
        stats = copy.deepcopy(STATS)
        stats["projects"]["artifact-publisher"]["value"] = 4242
        stats["projects"]["second-brain"]["value"] = 512
        out = page(stats)
        self.assertIn("4 242", out)
        self.assertIn("Search 512 wiki pages", out)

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
        self.assertIn('<body data-mood="worried">', page(stats))
        stats["mood"] = "<script>"
        self.assertIn('<body data-mood="normal">', page(stats))

    def test_text_is_escaped(self):
        meta = copy.deepcopy(META)
        meta["projects"][0]["desc"] = "<b>x</b>"
        out = render.Page(STATS, meta).render(TEMPLATE)
        self.assertIn("&lt;b&gt;x&lt;/b&gt;", out)

    def test_spark_gaps(self):
        svg = render.spark_svg([None, None, 1, 2, None, 3, 4], "#fff", "t")
        self.assertEqual(svg.count("M"), 3)  # two runs plus the area path

    def test_training_has_no_dates_or_places(self):
        out = page()
        self.assertNotIn("start_date", json.dumps(STATS["projects"]["training"]))
        self.assertNotRegex(json.dumps(STATS["projects"]["training"]), r"\d{4}-\d{2}-\d{2}")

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
