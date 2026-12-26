"""The author preset from texts to skill, on invented texts. Needs Blood, and the fonts of scripts/fetch_fonts.py."""
import json
import pathlib
import random
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "assembler")]
import author  # noqa: E402
import hb_lint  # noqa: E402
import phrases  # noqa: E402

BASE = ROOT / "fonts/Inter-Regular.ttf"
OWN = ["skill issue", "i ship", "honestly bananas"]


@unittest.skipUnless(shutil.which("blood") and BASE.exists(), "needs Blood, https://blood-lang.org, and scripts/fetch_fonts.py")
class Author(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        tmp = pathlib.Path(cls.tmp.name)
        rng = random.Random(1)
        word = lambda: "".join(rng.choice("bcdfgklmnprstvz") + rng.choice("aeiou") for _ in range(5))
        # Invented words, of which each comes once, and in every text the author's own phrases and the name of someone.
        filler = lambda: ". ".join(" ".join(word() for _ in range(n)) for n in (4, 9, 24, 7, 13, 3, 18, 11))
        (tmp / "texts").mkdir()
        for n in range(60):
            (tmp / f"texts/{n:02}.txt").write_text("\n\n".join(f"{filler()}. {own} {word()}. so {word()} Zanzibar." for own in OWN))
        cls.out = tmp / "out"
        cls.run_ = subprocess.run([ROOT / "bloodtype", "patch", BASE, "--preset", "author", "--name", "Test Person", "--corpus", tmp / "texts", "--out", cls.out], capture_output=True, text=True)
        assert cls.run_.returncode == 0, cls.run_.stderr
        cls.font = cls.out / "InterTestPerson.ttf"
        cls.profile = json.loads((cls.out / "voice_profile.json").read_text())

    def test_name_and_warning(self):
        self.assertIn("set the font to: Inter Test Person", self.run_.stdout)
        self.assertIn("no --peers", self.run_.stderr)

    def test_anchors_are_the_authors_and_no_names(self):
        self.assertLessEqual(set(OWN), set(self.profile["anchors"]))
        self.assertFalse([p for p in self.profile["anchors"] if "zanzibar" in p])
        self.assertLessEqual(len(self.profile["anchors"]), 180)
        self.assertGreaterEqual(self.profile["usual"]["low"], .6)

    def test_font_and_matcher_agree(self):
        rng = random.Random(2)
        parts = OWN + ["delve", "delve into", "a testament to", "in today's", "to", "into", "x", "café", "I’d", "3.5", "a-b"]
        match = phrases.Matcher({"red": self.profile["red"], "green": [{"phrase": p} for p in self.profile["anchors"]]})
        for _ in range(60):
            text = "".join(rng.choice(parts) + rng.choice([" ", " ", " ", ", ", ". ", "-", "'", "/", " — "]) for _ in range(40))
            self.assertEqual([("ai" if m.red else "anchor", m.phrase) for m in match.find(text)], [(m["style"], m["text"]) for m in hb_lint.matches(self.font, text)], text)

    def test_skill_is_complete_and_runs(self):
        skill = self.out / "skill"
        self.assertNotIn("$", (skill / "SKILL.md").read_text())
        self.assertEqual({p.name for p in skill.iterdir()}, {"SKILL.md", "InterTestPerson.ttf", "voice_profile.json", "hb_lint.py"})
        lint = [sys.executable, skill / "hb_lint.py", "--font", skill / "InterTestPerson.ttf"]
        env = {"HB_SHAPE": hb_lint.find_hb_shape(), "PATH": "/usr/bin:/bin"}
        for text, status in (("all fine", 0), ("we delve into it", 1), ("", 2)):
            self.assertEqual(subprocess.run(lint, input=text, text=True, capture_output=True, env=env).returncode, status, text)
        self.assertEqual(subprocess.run([*lint[:3], "none.ttf"], input="x", text=True, capture_output=True, env=env).returncode, 2)

    def test_lint_reads_markdown(self):
        text = "Intro.\n\nA long **testament\nto** it, and `testament to`.\n\n```\ntestament to\n```\n- testament\n- to\n"
        found = hb_lint.matches(self.font, text)
        self.assertEqual([m["line"] for m in found], [3])
        self.assertIn("testament\nto", text[found[0]["start"]:found[0]["end"]])


class Voice(unittest.TestCase):
    def test_zones(self):
        profile = {"usual": {"low": 1, "high": 4}}
        for words, red, anchors, zone, match in ((40, 0, 1, "too short to tell", False), (100, 0, 0, "too generic", False), (100, 0, 2, "in the pocket", True),
                                                 (100, 1, 2, "in the pocket", False), (100, 0, 9, "overdoing it", False)):
            got = hb_lint.voice(profile, words, red, anchors)
            self.assertEqual((got["zone"], got["matches_author"]), (zone, match))

    def test_names_are_told_from_words(self):
        self.assertEqual(author.proper("We saw Elton. Elton's horse saw the horse. I did, I'd say. The end.") & {"elton", "elton's", "horse", "i", "i'd", "the"}, {"elton", "elton's"})


if __name__ == "__main__":
    unittest.main()
