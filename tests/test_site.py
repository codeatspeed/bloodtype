"""The published site: its fonts, its skills, and the page itself. Needs no build and no Blood.

    .venv/bin/python -m unittest tests.test_site        (the page needs Playwright with Chromium)
"""
import base64
import functools
import http.server
import json
import os
import pathlib
import re
import subprocess
import sys
import threading
import unittest
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import hb_lint  # noqa: E402

DOCS = ROOT / "docs"
DATA = json.loads((DOCS / "data.js").read_text(encoding="utf-8").removeprefix("window.DATA = "))
VOICES = {v["slug"]: v for v in DATA["voices"]}
AUTHORS = ["twain", "wilde", "austen", "shakespeare", "poe"]
STANDALONE = {"secrets": "JetBrainsMonoSecrets", "logs": "JetBrainsMonoLogs", "trojan": "JetBrainsMonoTrojan", "slop": "InterSlop"}
LISTS = {"contract": "HankenGroteskContract", "codenames": "OnestCodenames", "deprecated": "GeistMonoDeprecated", "nuts": "GabaritoNuts"}
PAGES = ["guide.html", "how-it-works.html", "index.html", "playground.html"]


def font(slug):
    return DOCS / f"fonts/{STANDALONE.get(slug) or 'Inter' + VOICES[slug]['name']}.ttf"


def marks(slug, text):
    found = [m["style"] for m in hb_lint.matches(font(slug), text)]
    return found.count("ai"), found.count("anchor")


class Published(unittest.TestCase):
    def test_page_and_font_have_the_same_phrases(self):
        self.assertEqual(list(VOICES), AUTHORS)
        for slug, voice in VOICES.items():
            profile = json.loads((DOCS / f"skills/{slug}/voice_profile.json").read_text(encoding="utf-8"))
            self.assertEqual((voice["red"], voice["anchors"], voice["usual"]), ([p["phrase"] for p in profile["red"]], profile["anchors"], profile["usual"]))
        self.assertEqual(DATA["slop"], [l for l in (ROOT / "assembler/slop.txt").read_text(encoding="utf-8").splitlines() if l and l[0] != "#"])

    def test_samples_land_where_the_page_says(self):
        for slug, voice in VOICES.items():
            profile = json.loads((DOCS / f"skills/{slug}/voice_profile.json").read_text(encoding="utf-8"))
            for kind, text in (("message", DATA["message"]), ("skilled", voice["skilled"]), ("excerpt", voice["excerpt"])):
                result = hb_lint.lint(font(slug), text, profile)
                self.assertEqual((result["voice"]["matches_author"], result["red_count"] > 10), (kind != "message", kind == "message"), (slug, kind))
            self.assertTrue(hb_lint.lint(font(slug), voice["skilled"], profile)["passed"], slug)

    def test_every_version_keeps_the_facts(self):
        import build_site
        self.assertEqual(DATA["facts"], list(build_site.FACTS))
        self.assertEqual((DATA["message"], {v["name"]: v["skilled"] for v in VOICES.values()}), (build_site.MESSAGE, build_site.SKILLED))
        for name, text in {"draft": DATA["message"], **build_site.SKILLED}.items():
            for fact, patterns in build_site.FACTS.items():
                for pattern in patterns:
                    self.assertRegex(text, pattern, (name, fact))

    def test_links_between_the_pages(self):
        pages = {p.name: p.read_text(encoding="utf-8") for p in DOCS.glob("*.html")}
        self.assertEqual(sorted(pages), PAGES)
        for name, html in pages.items():
            for link in re.findall(r'(?:href|src)="(?!https?:)([^"]+)"', html):
                file, _, anchor = link.partition("#")
                target = {"": name, "./": "index.html"}.get(file, file)
                self.assertTrue((DOCS / target).is_file(), link)
                if anchor:
                    self.assertIn(f'id="{anchor}"', pages[target], link)

    def test_every_page_has_the_same_frame(self):
        pages = [(DOCS / name).read_text(encoding="utf-8") for name in PAGES]
        self.assertEqual(len({re.search(r"<footer>.*?</footer>", html, re.S)[0] for html in pages}), 1)
        self.assertEqual(len({re.search(r"<nav>.*?</nav>", html)[0].replace(' aria-current="page"', "") for html in pages}), 1)

    def test_every_published_font_may_be_changed(self):
        """Its own licence says so, it is not marked as restricted, it reserves no name, and the licence is there to read."""
        from fontTools.ttLib import TTFont
        licences = {re.sub(r"\W", "", p.stem.removeprefix("OFL-")): p.read_text(encoding="utf-8") for p in DOCS.rglob("OFL-*.txt")}
        found = [p for p in DOCS.rglob("*") if p.suffix in (".ttf", ".woff2")]
        self.assertGreater(len(found), 20)
        for path in found:
            table = TTFont(path)["name"]
            self.assertIn("SIL Open Font License, Version 1.1", table.getDebugName(13), path.name)
            self.assertEqual(TTFont(path)["OS/2"].fsType, 0, path.name)
            owner = table.getDebugName(0)
            base = re.sub(r"\W", "", re.search(r"The (.+?) Project Authors", owner)[1])
            licence = next(text for name, text in licences.items() if name.startswith(base))
            self.assertNotRegex(owner + licence.partition("-----")[0], "(?i)reserved font name")
            self.assertIn("SIL OPEN FONT LICENSE Version 1.1", licence)

    def test_downloaded_skill_runs(self):
        import tempfile
        for slug in AUTHORS:
            with tempfile.TemporaryDirectory() as tmp:
                zipfile.ZipFile(DOCS / f"skills/{slug}.zip").extractall(tmp)
                folder = pathlib.Path(tmp) / f"write-like-{slug}"
                self.assertTrue((folder / "OFL-Inter.txt").is_file())
                self.assertEqual((folder / "SKILL.md").read_text(), (DOCS / f"skills/{slug}/SKILL.md").read_text())
                self.assertEqual((folder / "hb_lint.py").read_text(), (ROOT / "scripts/hb_lint.py").read_text())
                run = subprocess.run([sys.executable, folder / "hb_lint.py", "--font", folder / font(slug).name, "--brief"],
                                     input=DATA["message"], capture_output=True, text=True, env={**os.environ, "HB_SHAPE": str(hb_lint.find_hb_shape())})
                self.assertEqual(run.returncode, 1, run.stderr)

    def test_only_public_domain_voices_are_tracked(self):
        run = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True)
        files = run.stdout.split()
        self.assertTrue(files, run.stderr)
        fonts = {pathlib.Path(f).stem for f in files if f.endswith((".ttf", ".woff2", ".otf"))}
        self.assertLessEqual(fonts, {font(s).stem for s in [*STANDALONE, *AUTHORS]} | {"BloodtypeDisplay", "BloodtypeText", *LISTS.values()})
        self.assertEqual([f for f in files if f.startswith(("corpora/", "output/", "fonts/")) or f.endswith("SKILL.md") and not re.match(rf"docs/skills/({'|'.join(AUTHORS)})/", f)], [])

    def test_pictures_of_the_readme(self):
        for text, folder in ((ROOT / "README.md", ROOT), *((p, DOCS) for p in DOCS.glob("*.html"))):
            for path in re.findall(r"(?:\]\(|src=\")((?:assets|docs|brand)/[^)\"]+\.(?:png|svg|webp))", text.read_text(encoding="utf-8")):
                self.assertTrue((folder / path).is_file(), path)

    def test_provenance_names_the_books_that_are_used(self):
        import fetch_public_domain
        listed = re.findall(r"gutenberg\.org/ebooks/(\d+)", (ROOT / "PROVENANCE.md").read_text(encoding="utf-8").split("## The books")[1].split("\n## ")[0])
        self.assertEqual(sorted(map(int, listed)), sorted(number for works in fetch_public_domain.WORKS.values() for number, _ in works))
        self.assertEqual(list(fetch_public_domain.WORKS), AUTHORS)

    def test_results_hold_scores_and_no_drafts(self):
        def strings(data):
            if isinstance(data, str):
                yield data
            elif isinstance(data, (dict, list)):
                for item in data.values() if isinstance(data, dict) else data:
                    yield from strings(item)
        for path in (ROOT / "eval/results").rglob("*.json"):
            self.assertEqual([s[:60] for s in strings(json.loads(path.read_text())) if len(s.split()) > 30], [], path.name)


class Page(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            raise unittest.SkipTest("Playwright is not installed")
        handler = functools.partial(type("Quiet", (http.server.SimpleHTTPRequestHandler,), {"log_message": lambda *a: None}), directory=DOCS)
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.playwright = sync_playwright().start()
        cls.browser = cls.playwright.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()
        cls.server.shutdown()
        cls.server.server_close()

    def open(self, fragment="", name="playground.html", **options):
        options = {"reduced_motion": "reduce", **options}
        page = self.browser.new_page(viewport={"width": 1240, "height": 900}, **options)
        self.trouble = []
        page.on("console", lambda m: self.trouble.append(m.text) if m.type in ("error", "warning") else None)
        page.on("pageerror", lambda e: self.trouble.append(str(e)))
        page.on("requestfailed", lambda r: self.trouble.append(r.url))
        page.goto(f"http://127.0.0.1:{self.server.server_port}/{name}" + fragment)
        page.evaluate("document.fonts.ready.then(() => true)")
        return page

    # The pixels that are clearly red, clearly green or blue, and dark.
    COUNT = """async data => {
      const image = new Image(); image.src = 'data:image/png;base64,' + data; await image.decode()
      const c = Object.assign(document.createElement('canvas'), {width: image.width, height: image.height}).getContext('2d')
      c.drawImage(image, 0, 0); const d = c.getImageData(0, 0, image.width, image.height).data, n = [0, 0, 0]
      for (let i = 0; i < d.length; i += 4) { n[0] += d[i] - Math.max(d[i+1], d[i+2]) > 60; n[1] += d[i+1] - d[i] > 25; n[2] += d[i] + d[i+1] + d[i+2] < 200 }
      return n }"""

    @staticmethod
    def shot(page, target):
        return base64.b64encode(page.locator(target).screenshot()).decode()

    def pixels(self, page, target):
        page.evaluate("document.activeElement.blur()")
        page.wait_for_timeout(100)
        return page.evaluate(self.COUNT, self.shot(page, target))

    def choose(self, page, slug):
        page.click(f'#names [data-slug="{slug}"]')
        page.evaluate("name => document.fonts.load('20px ' + name).then(() => true)", VOICES[slug]["name"])

    def test_editor_fonts(self):
        page = self.open()
        for slug in STANDALONE:
            with self.subTest(slug):
                self.assertGreater(len(hb_lint.matches(font(slug), page.input_value(f"#{slug}"))), 4)
                on = self.pixels(page, f"#{slug}")
                if slug == "trojan":
                    self.assertEqual(page.input_value("#trojan"), page.input_value("#trojan-plain"))
                    off = self.pixels(page, "#trojan-plain")
                else:
                    page.uncheck(f"[data-for={slug}]")
                    off = self.pixels(page, f"#{slug}")
                    page.check(f"[data-for={slug}]")
                self.assertGreater(max(abs(a - b) for a, b in zip(on, off)), 200)
        for link in page.locator("a[download], footer a[href^=fonts]").evaluate_all("links => links.map(a => a.getAttribute('href'))"):
            self.assertTrue((DOCS / link).is_file(), link)
        self.assertEqual(self.trouble, [])
        page.close()

    def test_voices(self):
        page = self.open()
        for slug in AUTHORS:
            with self.subTest(slug):
                self.choose(page, slug)
                voice = VOICES[slug]
                for kind, badge in (("message", "Reads like AI"), ("excerpt", f"Matches {voice['full']}"), ("skilled", f"Matches {voice['full']}")):
                    box = page.locator(f"#sheet-{kind}")
                    self.assertEqual(box.locator("textarea").input_value(), text := DATA["message"] if kind == "message" else voice[kind])
                    self.assertEqual(box.locator(".badge").inner_text(), badge)
                    self.assertEqual(box.get_attribute("data-match"), str(kind != "message").lower())
                    self.assertEqual(tuple(map(int, re.findall(r"\d+", box.locator(".counts").inner_text())[:2])), marks(slug, text))
                self.assertGreater(self.pixels(page, "#sheet-message textarea")[0], 200)
                for link in ("#ttf", "#skill", "#zip"):
                    self.assertTrue((DOCS / page.get_attribute(link, "href")).is_file())
        self.assertEqual(self.trouble, [])
        page.close()

    def test_a_link_opens_an_author(self):
        page = self.open("#poe")
        page.wait_for_function("scrollY > 1000")
        self.assertIn("Poe", page.inner_text("#sheet-excerpt .badge"))
        page.close()

    def test_zones(self):
        """Too little of an author is someone else, and too much is no better."""
        page = self.open()
        box = page.locator("#sheet-excerpt")
        for text, badge, zone in (("", "Type or paste", ""), ("I reckon so.", "Too short to tell", ""), ("The committee will meet again on Tuesday. " * 10, "Doesn’t sound much like Twain", "Too Generic"),
                                  ("The committee will meet again on Tuesday. " * 10 + "I reckon it is a testament to us.", "In Twain’s range, with 1 AI phrase", "In the Pocket"),
                                  ("I reckon it warn't so, and I judged he was dead. " * 8, "More Twain than Twain", "Overdoing It")):
            box.locator("textarea").fill(text)
            self.assertIn(badge, box.locator(".badge").inner_text())
            self.assertEqual("".join(box.locator(".zones .on").all_inner_texts()), zone)
            self.assertEqual(box.get_attribute("data-match"), "false")
        page.close()

    def test_the_first_key_types_itself(self):
        page = self.open(reduced_motion="no-preference")
        page.wait_for_selector("#secrets[data-typed]", timeout=15000)
        self.assertRegex(page.input_value("#secrets"), "GITHUB_TOKEN=.{40}$")
        typed = self.pixels(page, "#secrets")
        page.evaluate("const e = document.getElementById('secrets'), t = e.value; e.value = ''; e.value = t")
        for a, b in zip(typed, self.pixels(page, "#secrets")):
            self.assertAlmostEqual(a, b, delta=40)
        page.close()
        page = self.open(reduced_motion="no-preference")  # whoever types is not overwritten
        page.fill("#secrets", "mine")
        page.wait_for_selector("#secrets[data-typed]", timeout=15000)
        self.assertEqual(page.input_value("#secrets"), "mine")
        page.close()

    def test_marks_appear_while_typing(self):
        """A browser shapes only the end of the line that one types. The marks have to be those of a text that was there from the start."""
        page = self.open()
        for target, text in (("#secrets", "KEY=gh" + "p_" + "a1B2c3D4e5F6"), ("#logs", "level=ERROR 500"), ("#trojan", "x = eval(y); chmod 777 z"),
                             ("#slop", "It is a testament to them"), ("#sheet-message textarea", "and we got a-going then")):
            with self.subTest(target):
                page.fill(target, "")
                for char in text:
                    page.keyboard.insert_text(char)
                    page.evaluate("new Promise(requestAnimationFrame)")
                typed = self.pixels(page, target)
                again = "([target, text]) => { const e = document.querySelector(target); e.value = ''; e.value = text }"
                page.evaluate(again, [target, text])
                for a, b in zip(typed, self.pixels(page, target)):
                    self.assertAlmostEqual(a, b, delta=25)
                page.locator(target).evaluate("e => e.classList.add('plain')")
                page.locator(target).evaluate("e => { e.style.fontFeatureSettings = '\"calt\" 0, \"ccmp\" 0' }")
                self.assertGreater(max(abs(a - b) for a, b in zip(typed, self.pixels(page, target))), 60)
        page.close()

    def test_home(self):
        page = self.open(name="index.html")
        page.wait_for_selector("#live[data-typed]")
        for slug in AUTHORS:
            with self.subTest(slug):
                self.choose(page, slug)
                self.assertEqual(page.input_value("#sheet-message textarea"), DATA["message"])
                self.assertEqual(page.input_value("#sheet-skilled textarea"), VOICES[slug]["skilled"])
                self.assertEqual(page.locator(".badge").all_inner_texts(), ["Reads like AI", f"Matches {VOICES[slug]['full']}"])
                self.assertEqual(page.get_attribute("#edit", "href"), f"playground.html#{slug}")
        self.assertEqual(page.locator("#facts li").all_inner_texts(), DATA["facts"])
        # Each line of the list of fonts is marked by its font: without its rules it looks different.
        for line in [f"{kind}:nth-child({n}) {what}" for kind, count, what in ((".fonts li", 5, ".line"), (".lists li", 4, ".line"), (".halves dl:nth-child(1) div", 5, "dd"),
                                                                                 (".halves dl:nth-child(2) div", 5, "dd")) for n in range(2 if "dl" in kind else 1, count + 1)]:
            on = self.pixels(page, line)
            page.locator(line).evaluate("e => e.classList.remove('marked')")
            self.assertGreater(max(abs(a - b) for a, b in zip(on, self.pixels(page, line))), 60, line)
        self.assertEqual(self.trouble, [])
        page.close()

    def test_code_is_coloured(self):
        """Every block, with its text unchanged, and in no colour that a font uses for its marks."""
        import html
        for name in PAGES:
            source = [html.unescape(t) for t in re.findall(r'data-lang="\w+">(.*?)</(?:pre|p)>', (DOCS / name).read_text(encoding="utf-8"), re.S)]
            page = self.open(name=name)
            blocks = page.locator("[data-lang]")
            self.assertEqual(blocks.evaluate_all("all => all.map(e => e.textContent)"), source)
            self.assertEqual(page.locator("pre:not([data-lang])").count(), 0, name)
            for block in blocks.all():
                if block.get_attribute("data-lang") != "list":
                    self.assertGreater(block.locator("span").count(), 0, block.inner_text())
            self.assertEqual(self.trouble, [])
            page.close()

    def test_the_first_line_types_itself(self):
        page = self.open(name="index.html", reduced_motion="no-preference")
        page.wait_for_selector("#live[data-typed]", timeout=15000)
        self.assertEqual(page.inner_text("#live"), "Let’s delve into it")
        page.close()

    def test_widths(self):
        for name in PAGES:
            page = self.open(name=name)
            for width in (375, 768, 1024, 1440):
                page.set_viewport_size({"width": width, "height": 800})
                for slug in ("shakespeare", "poe"):
                    if page.locator("#names").count():
                        self.choose(page, slug)
                    self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), width, name)
                self.assertLess(page.locator("nav").bounding_box()["height"], 80, (name, width))
                for line in page.locator(".live, .line, .glyphs, .lists pre, .halves dd").all():
                    self.assertTrue(line.evaluate("e => e.scrollWidth <= e.clientWidth + 1"), (width, line.inner_text()))
            page.close()


if __name__ == "__main__":
    unittest.main()
