"""The diagrams and pages are generated; these tests keep them in step with the catalog."""
import json
import re
import subprocess
import sys
import unittest
import xml.dom.minidom
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / "skills" / "anyapp-to-personalagents" / "catalog"
DOCS = ROOT / "docs"
IDS = sorted(p.stem for p in CATALOG.glob("[a-z0-9]*.json"))


class SiteTests(unittest.TestCase):
    def test_every_app_has_both_diagrams_and_pages(self):
        for app in IDS:
            for name in ("flows/%s.svg", "flows/%s.zh.svg", "cards/%s.svg", "cards/%s.zh.svg", "apps/%s.md", "apps/%s.zh.md",
                         "apps/%s.html", "zh/apps/%s.html"):
                self.assertTrue((DOCS / (name % app)).is_file(), name % app)

    def test_diagrams_are_well_formed_and_name_every_stage(self):
        dash = 'stroke-dasharray="3 2.5"'
        for app in IDS:
            stages = json.loads((CATALOG / (app + ".json")).read_text(encoding="utf-8"))["stages"]
            gates = sum(1 for s in stages if s.get("gate"))
            backs = sum(len(s["back"]) if isinstance(s.get("back"), list) else (1 if s.get("back") else 0) for s in stages)
            self.assertGreaterEqual(gates, 1, app)
            self.assertGreaterEqual(backs, 1, app)
            text = (DOCS / "flows" / (app + ".svg")).read_text(encoding="utf-8")
            xml.dom.minidom.parseString(text.encode("utf-8"))
            xml.dom.minidom.parse(str(DOCS / "flows" / (app + ".zh.svg")))
            # a dot per stage, an inner dot per gate ring, the person, the legend's ring, and the legend's
            # hollow dot when some stage runs only sometimes
            sometimes = 1 if any(s.get("when") for s in stages) else 0
            in_icon = (DOCS / "icons" / (app + ".svg")).read_text(encoding="utf-8").count("<circle")
            self.assertEqual(text.count("<circle") - in_icon, len(stages) + gates + 1 + 2 + sometimes, app)
            # one dashed arc per back edge, plus the legend's sample
            self.assertEqual(text.count(dash), backs + 1, app)
            self.assertIn(">ENGINE<", text, app)
            for card in (app + ".svg", app + ".zh.svg"):
                ctext = (DOCS / "cards" / card).read_text(encoding="utf-8")
                xml.dom.minidom.parseString(ctext.encode("utf-8"))
                # a dot per stage, an inner dot per gate, and the ring beside the confirmation line
                self.assertEqual(ctext.count("<circle") - in_icon, len(stages) + gates + 2, card)
                self.assertEqual(ctext.count(dash), backs, card)

    def test_every_app_has_an_icon(self):
        for app in IDS:
            path = DOCS / "icons" / (app + ".svg")
            self.assertTrue(path.is_file(), app)
            xml.dom.minidom.parse(str(path))
            self.assertIn('src="../icons/%s.svg"' % app, (DOCS / "apps" / (app + ".md")).read_text(encoding="utf-8"))

    def test_readmes_show_all_thirty_and_links_resolve(self):
        for name, suffix in (("README.md", ".svg"), ("README.zh-CN.md", ".zh.svg")):
            text = (ROOT / name).read_text(encoding="utf-8")
            shown = re.findall(r'<img src="(docs/cards/[^"]+)"', text)
            self.assertEqual(len(shown), len(IDS), name)
            self.assertTrue(all(s.endswith(suffix) for s in shown), name)
            for target in shown + re.findall(r'<a href="(docs/apps/[^"]+)"', text):
                self.assertTrue((ROOT / target).is_file(), target)

    def test_llms_txt_lists_every_app_and_its_links_resolve(self):
        text = (DOCS / "llms.txt").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("# AnyAPP-to-PersonalAgents\n\n> "))
        links = re.findall(r"\]\((https://[^)\s]+)\)", text)
        prefix = "https://github.com/yuzhang-zhong/AnyAPP-to-PersonalAgents/blob/main/"
        site = "https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/"
        for link in links:
            if link.startswith(site):
                self.assertTrue((DOCS / link[len(site):]).is_file(), link)
                continue
            self.assertTrue(link.startswith(prefix), link)
            self.assertTrue((ROOT / link[len(prefix):]).is_file(), link)
        for app in IDS:
            self.assertIn("docs/apps/%s.md)" % app, text)

    def test_generated_files_are_current(self):
        done = subprocess.run([sys.executable, str(ROOT / "tools" / "build_site.py"), "--check"],
                              capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, "run python3 tools/build_site.py: " + done.stdout)


if __name__ == "__main__":
    unittest.main()
