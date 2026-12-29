"""The command line and the compiler, on the fonts in docs/fonts. Needs no download and no Blood."""
import contextlib
import io
import pathlib
import sys
import tempfile
import unittest

from fontTools.ttLib import TTFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "assembler"), str(ROOT / "eval")]
import patch  # noqa: E402
import test_parity  # noqa: E402
from common import hb_lint  # noqa: E402

FONTS = ROOT / "docs/fonts"


def base(folder, name="JetBrainsMonoSecrets"):
    """A plain font to patch: a published one without its rules and colours."""
    font = TTFont(FONTS / f"{name}.ttf")
    for tag in ("GSUB", "COLR", "CPAL"):
        if tag in font:
            del font[tag]
    for i in (1, 16):
        font["name"].setName("Plain Mono", i, 3, 1, 0x409)
    font.save(folder / "Plain.ttf")
    return folder / "Plain.ttf"


class Command(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = pathlib.Path(self.tmp.name)
        self.font = base(self.dir)

    def run_patch(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                status = patch.main([str(self.font), "--out", str(self.dir / "out"), *map(str, args)])
            except SystemExit as stop:
                status = stop.code
        return status, out.getvalue(), err.getvalue()

    def test_presets_are_the_six(self):
        import presets
        self.assertEqual({n: p.category for n, p in presets.PRESETS.items()},
                         {**dict.fromkeys(("secrets", "logs", "trojan", "slop", "custom"), "standalone"), "author": "voice-system"})

    def test_name_and_original(self):
        before = self.font.read_bytes()
        status, out, _ = self.run_patch("--preset", "logs")
        self.assertEqual(status, 0)
        self.assertIn("set the font to: Plain Mono Logs", out)
        for kind in ("ttf", "woff2"):
            font = TTFont(self.dir / f"out/PlainMonoLogs.{kind}")
            self.assertEqual(font["name"].getBestFamilyName(), "Plain Mono Logs")
            self.assertEqual({n.toUnicode() for n in font["name"].names if n.nameID in (1, 16)}, {"Plain Mono Logs"})
            self.assertEqual(len({font["hmtx"][font.getBestCmap()[ord(c)]][0] for c in "iW0. "}), 1)
        self.assertEqual(self.font.read_bytes(), before)

    def test_custom(self):
        words = self.dir / "words.txt"
        words.write_text("# ours\nutilize\nProject Falcon\n")
        for style in ("underline", "block", "label"):
            status, _, err = self.run_patch("--preset", "custom", "--words", words, "--style", style, "--name", f"My {style}")
            self.assertEqual(status, 0, err)
            found = hb_lint.matches(self.dir / f"out/PlainMonoMy{style}.ttf", "We utilize project falcon, not falcon. Utilized.")
            self.assertEqual([m["text"] for m in found], ["utilize", "project falcon"])

    def test_one_label_for_each_match(self):
        """Also in a list that has both words and phrases with punctuation, which are different kinds of rule."""
        words = self.dir / "words.txt"
        words.write_text("utilize\nnew Buffer(\nsubstr(\n")
        self.run_patch("--preset", "custom", "--words", words, "--style", "label")
        for text in ("new Buffer(8)", "utilize", "name.substr(0)"):
            glyphs = [g for g, _ in hb_lint.shape(self.dir / "out/PlainMonoCustom.ttf", [list(zip(text, range(len(text))))])[0]]
            self.assertEqual(sum(g.startswith("bt.tag") for g in glyphs), 1, (text, glyphs))

    def test_licence(self):
        """A font that forbids changes is refused, and one that names no open licence gets a note."""
        self.assertEqual(self.run_patch("--preset", "logs")[::2], (0, ""))
        font = TTFont(self.font)
        reserved = font["name"].getDebugName(0) + ", with Reserved Font Name Plain."
        font["name"].setName(reserved, 0, 3, 1, 0x409)
        font["name"].setName(reserved, 0, 1, 0, 0)
        font.save(self.font)
        self.assertIn("reserves its name", self.run_patch("--preset", "logs")[2])
        font["name"].names = [n for n in font["name"].names if n.nameID not in (0, 13, 14)]
        font.save(self.font)
        status, _, err = self.run_patch("--preset", "logs")
        self.assertEqual((status, "names no open licence" in err), (0, True))
        font["OS/2"].fsType = 0x0002
        font.save(self.font)
        status, _, err = self.run_patch("--preset", "slop")
        self.assertEqual((status, "marked as restricted" in err, (self.dir / "out/PlainMonoSlop.ttf").exists()), (1, True, False))
        self.assertEqual(self.run_patch("--preset", "slop", "--have-permission")[::2], (0, ""))

    def test_the_preset_in_the_guide(self):
        import html
        import re
        import presets
        code = html.unescape(re.search(r'<pre id="own"[^>]*>(.*?)</pre>', (ROOT / "docs/guide.html").read_text(encoding="utf-8"), re.S)[1])
        self.addCleanup(presets.PRESETS.pop, "tickets", None)
        exec(code, vars(presets))
        self.assertEqual(self.run_patch("--preset", "tickets")[0], 0)
        for text, expected in presets.PRESETS["tickets"].examples:
            found = hb_lint.matches(self.dir / "out/PlainMonoTickets.ttf", text)
            self.assertEqual([(m["style"], m["text"]) for m in found], expected)

    def test_every_beginning_in_the_list_of_secrets(self):
        """An invented key for each line of secrets.txt. Its own characters are covered up to the last, and the text after it is not."""
        import random
        import keys
        dice, lines, cases = random.Random(7), (ROOT / "assembler/secrets.txt").read_text(encoding="utf-8").splitlines(), []
        for line in lines:
            if line[0] not in "#=":
                prefix, least, kind, _, _ = line.split("\t")
                most = 16 if prefix in ("AKIA", "ASIA", "ABIA", "ACCA") else max(int(least), keys.FAR)
                signs = "0123456789abcdef" if kind == "hex" else keys.DIGITS + keys.string.ascii_uppercase
                cases.append(prefix + "7" + "".join(dice.choice(signs) for _ in range(most - 1)))
        self.assertGreater(len(cases), 300)
        shaped = hb_lint.shape(FONTS / "JetBrainsMonoSecrets.ttf", [[(c, i) for i, c in enumerate(f"{case} and more")] for case in cases])
        for case, glyphs in zip(cases, shaped):
            blocks = [g == "bt.block" for g, _ in glyphs]
            self.assertTrue(all(blocks[len(case) - 16:len(case)]), case[:12])
            self.assertFalse(any(blocks[len(case):]), case[:12])

    def test_the_lists_of_secrets_name_their_sources(self):
        head = (ROOT / "assembler/secrets.txt").read_text(encoding="utf-8")[:900]
        licences = (ROOT / "assembler/LICENSES-secrets.txt").read_text(encoding="utf-8")
        for holder in ("Zachary Rice", "MongoDB"):
            self.assertIn(holder, head)
            self.assertIn(holder, licences)
        self.assertIn("Permission is hereby granted, free of charge", licences)
        self.assertIn("Apache License", licences)

    def test_own_rules_on_top_of_a_preset(self):
        """The preset marks first: a colour cannot uncover part of a key. Only `leave` goes before it."""
        key = "a1B2c3D4e5F6g7H8i9J0k1L2"
        rules = self.dir / "mine.toml"
        # `ai` and `block` are names the presets use as well.
        rules.write_text("""look = {ai = {ink = "teal"}, block = {line = "under"}, ours = {leave = true}}
rule = [{match = "{capitals 2-5}-<{digits}>", look = "ai"}, {match = "*{digits}*", look = "block"}, {words = ["Falcon"], look = "ai"}, {match = "ghp_{word}DEMO", look = "ours"}, {match = "delve into sand", look = "ours"}]""")

        def marks(name, text):
            glyphs = [g for g, _ in hb_lint.shape(self.dir / f"out/{name}.ttf", [list(zip(text, range(len(text))))])[0]]
            return "".join("#" if g == "bt.block" else "" if g.startswith("bt.") else g.rsplit(".bt.", 1)[1][0] if ".bt." in g else "." for g in glyphs)
        for preset in ("secrets", "slop", "logs", "trojan"):
            status, out, err = self.run_patch("--preset", preset, "--rules", rules)
            self.assertEqual(status, 0, err)
            self.assertIn(f"Plain Mono {preset.title()} Mine", out)
        self.assertEqual(marks("PlainMonoSecretsMine", f"AB-12 ghp_{key} Falcon 7"), "...aa....." + "#" * len(key) + ".aaaaaa.b")
        self.assertEqual(marks("PlainMonoSecretsMine", f"ghp_{key}DEMO"), "." * (len(key) + 8))
        self.assertEqual(marks("PlainMonoSlopMine", "delve into AB-12"), "a" * 10 + "....aa")
        self.assertEqual(marks("PlainMonoSlopMine", "delve into sand"), "." * 15)
        (self.dir / "words.txt").write_text("timer")
        self.assertEqual(self.run_patch("--preset", "custom", "--words", self.dir / "words.txt", "--rules", rules, "--name", "Both")[0], 0)
        self.assertEqual(marks("PlainMonoBoth", "timer AB-12"), "mmmmm....aa")

    def test_refusals(self):
        (self.dir / "empty.txt").write_text("\n")
        for args, message in ((("--preset", "nope"), "invalid choice"), (("--preset", "custom"), "needs --words"), (("--preset", "author"), "needs --name"),
                              (("--preset", "secrets", "--words", "x"), "does not go with"), (("--preset", "custom", "--words", self.dir / "none.txt"), "no file at"),
                              (("--preset", "custom", "--words", self.dir / "empty.txt"), "has no words"), (("--preset", "custom", "--label", "much too long"), "1 to 6 letters")):
            status, _, err = self.run_patch(*args)
            self.assertNotEqual(status, 0)
            self.assertIn(message, err)
        self.font = FONTS / "JetBrainsMonoLogs.ttf"
        status, _, err = self.run_patch("--preset", "secrets")
        self.assertEqual((status, "already has colours" in err), (1, True))


class Rules(unittest.TestCase):
    def test_every_rule_of_every_preset(self):
        """HarfBuzz finds what each rule says and nothing else: the four fonts, three custom styles and five authors."""
        found = test_parity.reports()
        self.assertEqual(len(found), 12)
        for name, report in found:
            with self.subTest(name):
                self.assertEqual((report["match_rate"], report["dropped_rules"]), (1.0, 0))
                self.assertTrue(report["passed"], [k for k, c in report["checks"].items() if c["failed"]])

    def test_the_font_keeps_its_own_ligatures(self):
        shape = lambda text, calt: [g for g, _ in hb_lint.shape(FONTS / "JetBrainsMonoLogs.ttf", [list(zip(text, range(len(text))))], calt)[0]]
        self.assertNotEqual(shape("a != b", True), shape("a != b", False))

    def test_a_key_is_hidden_with_ligatures_off(self):
        """Editors that turn ligatures off still apply `ccmp`."""
        import subprocess
        key = "gh" + "p_" + "a1B2c3D4e5F6" * 3
        run = subprocess.run([hb_lint.find_hb_shape(), f"--font-file={FONTS / 'JetBrainsMonoSecrets.ttf'}", "--features=calt=0,liga=0", "--no-positions", "--no-clusters"],
                             input=key + "\n", capture_output=True, text=True, check=True)
        self.assertEqual(run.stdout.count("bt.block"), len(key) - 4)


if __name__ == "__main__":
    unittest.main()
