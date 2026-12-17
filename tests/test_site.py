"""The diagrams and pages are generated; these tests keep them in step with the catalog."""
import json
import re
import subprocess
import sys
import unicodedata
import unittest
import xml.dom.minidom
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / "skills" / "anyapp-to-personalagents" / "catalog"
DOCS = ROOT / "docs"
IDS = sorted(p.stem for p in CATALOG.glob("[a-z0-9]*.json"))
REPO = "https://github.com/yuzhang-zhong/AnyAPP-to-PersonalAgents"
RAW = "https://raw.githubusercontent.com/yuzhang-zhong/AnyAPP-to-PersonalAgents/main"


def markdown_links(text):
    text = re.sub(r"^```[^\n]*\n(?s:.*?)^```[ \t]*$|`+[^`\n]*`+", "", text, flags=re.MULTILINE)
    return re.findall(r'(?:\]\(|<img src=")([^)\s"]+)', text)


def anchors(path):
    text = path.read_text(encoding="utf-8")
    found = set(re.findall(r'<a (?:id|name)="([^"]+)"', text))
    for line in text.splitlines():
        heading = re.match(r"^#{1,6} (.+)", line)
        if heading:
            value = "".join(c for c in heading.group(1).lower()
                            if c in "-_ " or c.isalnum() or unicodedata.category(c)[0] == "M")
            found.add(value.replace(" ", "-"))
    return found


def assert_link(test, path, link):
    parts = urlsplit(link)
    if parts.scheme or parts.netloc:
        return
    target = (path.parent / unquote(parts.path)).resolve() if parts.path else path
    test.assertTrue(target.is_file(), "{}: {}".format(path.relative_to(ROOT), link))
    if parts.fragment:
        test.assertIn(unquote(parts.fragment), anchors(target), "{}: {}".format(path.relative_to(ROOT), link))


class HTMLLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.ids = set()
        self.languages = {}
        self.canonical = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.add(attrs["id"])
        if tag == "a" and "href" in attrs:
            self.links.append(attrs["href"])
        if tag == "img" and "src" in attrs:
            self.links.append(attrs["src"])
        if tag == "link" and attrs.get("rel") == "canonical":
            self.canonical = attrs.get("href")
        if tag == "link" and attrs.get("rel") == "alternate" and attrs.get("hreflang"):
            self.languages[attrs["hreflang"]] = attrs.get("href")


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

    def test_readmes_and_app_pages_have_working_anchors_and_examples(self):
        for name, suffix, gallery, install, legacy_gallery, legacy_install in (
            ("README.md", "", "30-apps-30-workflows", "install", "what-does-each-app-look-like-as-a-workflow", "how-do-i-install-it"),
            ("README.zh-CN.md", ".zh", "30-个-app30-条工作流", "安装", "每个-app-变成的工作流长什么样", "怎么安装"),
        ):
            readme = ROOT / name
            text = readme.read_text(encoding="utf-8")
            self.assertTrue({gallery, install, legacy_gallery, legacy_install}.issubset(anchors(readme)))
            self.assertIn("#" + gallery, text)
            self.assertIn("#" + install, text)
            for link in markdown_links(text):
                assert_link(self, readme, link)
            for app in ("ximalaya", "duolingo", "kindle", "keep"):
                self.assertIn("docs/apps/{}{}.md".format(app, suffix), text)
            for machine in ("llms.txt", "llms-full.txt"):
                self.assertIn("docs/" + machine, text)
            for app in IDS:
                path = DOCS / "apps" / (app + suffix + ".md")
                page = path.read_text(encoding="utf-8")
                self.assertIn("../../{}#{}".format(name, gallery), page)
                self.assertIn("../../{}#{}".format(name, install), page)
                self.assertIn("https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/{}apps/{}.html".format(
                    "zh/" if suffix else "", app), page)
                for link in markdown_links(page):
                    assert_link(self, path, link)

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
            self.assertIn("docs/apps/%s.zh.md)" % app, text)
            self.assertIn(site + "apps/%s.html)" % app, text)
        for catalog in ("catalog.md", "catalog.zh.md"):
            self.assertIn("skills/anyapp-to-personalagents/references/" + catalog, text)

    def test_llms_full_resolves_links_from_the_app_pages(self):
        text = (DOCS / "llms-full.txt").read_text(encoding="utf-8")
        self.assertTrue(text.startswith((DOCS / "llms.txt").read_text(encoding="utf-8").rstrip("\n") +
                                        "\n\n## All {} apps".format(len(IDS))))
        self.assertEqual(text.count("\n---\n"), len(IDS) * 2)
        self.assertIn("`![caption](photo.jpg)`", text)
        self.assertIn("`![说明](photo.jpg)`", text)
        for app in IDS:
            for suffix, readme, gallery, install in (
                ("", "README.md", "30-apps-30-workflows", "install"),
                (".zh", "README.zh-CN.md", "30-个-app30-条工作流", "安装"),
            ):
                for asset in ("icons", "flows"):
                    self.assertIn(RAW + "/docs/{}/{}{}.svg".format(asset, app, suffix if asset == "flows" else ""), text)
                self.assertIn(REPO + "/blob/main/{}#{}".format(readme, gallery), text)
                self.assertIn(REPO + "/blob/main/{}#{}".format(readme, install), text)
                self.assertIn(REPO + "/blob/main/docs/apps/{}{}.md".format(app, suffix), text)
        for link in markdown_links(text):
            parts = urlsplit(link)
            self.assertTrue(parts.scheme in ("http", "https"), link)
            if link.startswith(REPO + "/blob/main/"):
                path = unquote(parts.path.split("/blob/main/", 1)[1])
                target = ROOT / path
                self.assertTrue(target.is_file(), link)
                if parts.fragment:
                    self.assertIn(unquote(parts.fragment), anchors(target), link)
            elif link.startswith(RAW + "/"):
                path = unquote(parts.path.split("/main/", 1)[1])
                self.assertTrue((ROOT / path).is_file(), link)

    def test_usage_sources_are_real_links_or_plain_text(self):
        for app in IDS:
            bp = json.loads((CATALOG / (app + ".json")).read_text(encoding="utf-8"))
            value = bp["app"].get("usage_source") or ""
            urls = [part.strip() for part in re.split(r"\s*;\s*(?=https?://)", value)
                    if part.startswith(("https://", "http://"))]
            for suffix, lang in (("", "en"), (".zh", "zh")):
                md = (DOCS / "apps" / (app + suffix + ".md")).read_text(encoding="utf-8")
                html = (DOCS / ("zh/apps/" if lang == "zh" else "apps/") / (app + ".html")).read_text(encoding="utf-8")
                for index, url in enumerate(urls, 1):
                    label = ("source" if lang == "en" else "来源") + (" {}".format(index) if len(urls) > 1 else "")
                    self.assertIn("[{}]({})".format(label, url), md)
                    self.assertIn('href="{}">{}</a>'.format(url, label), html)
                if not urls and value == "not disclosed":
                    label = "source: not disclosed" if lang == "en" else "来源：未披露"
                    self.assertIn(label, md)
                    self.assertIn(label, html)
                    self.assertNotIn("](not disclosed)", md)
                    self.assertNotIn('href="not disclosed"', html)

    def test_site_links_hreflang_and_sitemap_are_consistent(self):
        sitemap = xml.dom.minidom.parse(str(DOCS / "sitemap.xml"))
        locations = {item.firstChild.data for item in sitemap.getElementsByTagName("loc")}
        base = "https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/"
        for path in (DOCS / "index.html", DOCS / "guide.html", DOCS / "try.html", DOCS / "zh" / "index.html",
                     DOCS / "zh" / "guide.html", DOCS / "zh" / "try.html"):
            self.assertTrue(path.is_file(), path)
        paths = [DOCS / "index.html", DOCS / "guide.html", DOCS / "try.html",
                 DOCS / "zh" / "index.html", DOCS / "zh" / "guide.html", DOCS / "zh" / "try.html"]
        for app in IDS:
            paths.extend((DOCS / "apps" / (app + ".html"), DOCS / "zh" / "apps" / (app + ".html")))
        self.assertEqual(len(locations), len(paths))
        for path in paths:
            relative = path.relative_to(DOCS).as_posix()
            if relative == "index.html":
                relative = ""
            elif relative == "zh/index.html":
                relative = "zh/"
            parser = HTMLLinks()
            parser.feed(path.read_text(encoding="utf-8"))
            self.assertEqual(parser.canonical, base + relative)
            self.assertIn(parser.canonical, locations)
            other = "en" if path.is_relative_to(DOCS / "zh") else "zh-CN"
            self.assertIn(other, parser.languages)
            self.assertIn(parser.languages[other], locations)
            self.assertEqual(parser.languages["zh-CN" if other == "en" else "en"], parser.canonical)
            for link in parser.links:
                parts = urlsplit(link)
                if parts.scheme or parts.netloc:
                    continue
                if parts.path:
                    target = (path.parent / unquote(parts.path)).resolve()
                    if target.is_dir():
                        target /= "index.html"
                    self.assertTrue(target.is_file(), "{}: {}".format(relative, link))
                elif parts.fragment:
                    self.assertIn(unquote(parts.fragment), parser.ids, "{}: {}".format(relative, link))

    def test_generated_files_are_current(self):
        done = subprocess.run([sys.executable, str(ROOT / "tools" / "build_site.py"), "--check"],
                              capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, "run python3 tools/build_site.py: " + done.stdout)


if __name__ == "__main__":
    unittest.main()
