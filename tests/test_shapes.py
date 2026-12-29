"""Templates in a font: what HarfBuzz marks has to be what Python's `re` finds for the same thing, in text made at random."""
import argparse
import pathlib
import random
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from fontTools.ttLib import TTFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "assembler"))
import presets  # noqa: E402
from compiler import Match, Style, patch  # noqa: E402
from shapes import Shape, Unsupported  # noqa: E402

BASE = ROOT / "docs/fonts/InterSlop.ttf"  # used without the rules and colours it has
HB = shutil.which("hb-shape") or str(ROOT / ".tools/bin/hb-shape")
KINDS = {"mail": "word .+-", "host": "word .-"}
# (template, characters to make text of, a text with a match)
CASES = [("BUG-<{digits}>", "BUG-01 ", "BUG-42"), ("{mail}@{host}.{word}", "ab@.-+ ", "a.b@b.co"), ("{is|was|were} {word}ed", "iswared ", "was opened"), ("{digits 4}{ |-}{digits 4}", "01 -a", "1234-5678"),
         ("<{digits 4}{ |-}{digits 4}{ |-}{digits 4}>{ |-}{digits 4}", "01 -", "1111 2222 3333 4444"), ("{capitals 5+}", "ABCa ", "HELLO"), ("*sh*", "sha ", "ship fish"), ("<{k|g}>n*", "kgna ", "knee gn"),
         ("{capitals 2-5}-<{digits}>", "AB-01 ", "AB-12"), ("{word}ly", "lya ", "really"), ("{digits} ms", "01 ms", "12 ms"), ("v{digits 1-3}.{digits 1-3}.{digits 1-3}", "v01.", "v1.2.3"), ("{a|a-b}", "ab- c", "a-bc a"),
         ("{word}-<{word}>-{word}", "ab- ", "a-b-c"), ("{digits 1-3}<{digits 3}>", "01 .", "12345"), ("#{word}", "#ab ", "#ab"), ("{word}=<{word}>", "ab= ", "a=b")]


def build(rules, folder):
    font = TTFont(BASE)
    for tag in ("GSUB", "COLR", "CPAL"):
        del font[tag]
    font, _, _ = patch(font, "Test", rules)
    path = pathlib.Path(folder) / "font.ttf"
    font.save(path)
    return path


def drawn(path, texts):
    """For each text, the key of the style of every character, or None."""
    run = subprocess.run([HB, "--features=-liga,-dlig,-zero", "--no-positions", "--text-file=/dev/stdin", str(path)], input="\n".join(texts) + "\n", capture_output=True, text=True, check=True)
    out = []
    for text, line in zip(texts, run.stdout.splitlines(), strict=True):
        marks, extra = [None] * len(text), []
        for glyph in line.strip("[]").split("|"):
            name, at = glyph.rsplit("=", 1)
            if name.startswith("bt.") and name != "bt.block":
                extra.append(name)
            elif ".bt." in name or name == "bt.block":
                marks[int(at)] = name.rsplit(".", 1)[-1]
        out.append((marks, extra))
    return out


def wanted(pattern, text):
    """The places Python marks. What is not marked is only looked at, so it may belong to two matches."""
    out, at = [False] * len(text), 0
    while True:
        found = [[m.span(i) for i in range(1, pattern.groups + 1) if m[i]] for start in range(len(text)) if (m := pattern.match(text, start))]
        found = [spans for spans in found if spans[0][0] >= at]
        if not found:
            return out
        for a, b in min(found, key=lambda spans: spans[0][0]):
            out[a:b], at = [True] * (b - a), b


class Templates(unittest.TestCase):
    def test_same_as_python(self):
        for template, letters, sample in CASES:
            chance, shape = random.Random(template), Shape(template, KINDS)
            texts = [sample, sample + " " + sample] + ["".join(chance.choice(letters) for _ in range(chance.randint(1, 16))) for _ in range(400)]
            with self.subTest(template), tempfile.TemporaryDirectory() as folder:
                pattern = re.compile(shape.regex())
                self.assertTrue(any(wanted(pattern, sample)))
                for text, (marks, extra) in zip(texts, drawn(build([Match(shape, Style("m", wave="red"))], folder), texts)):
                    self.assertEqual("".join(".^"[bool(m)] for m in marks), "".join(".^"[m] for m in wanted(pattern, text)), text)
                    self.assertEqual(extra, [], text)

    def test_the_first_rule_keeps_what_it_marks(self):
        with tempfile.TemporaryDirectory() as folder:
            path = build([Match(Shape("old {word}"), Style("a", ink="red")), Match(Shape("{word}er"), Style("b", ink="teal")), Match(Shape("*{digits 2}"), Style("c", wave="red", tag="N"))], folder)
            found = drawn(path, ["old timer timer x12", "older"])
        self.assertEqual(found, [(["a"] * 9 + [None] + ["b"] * 5 + [None] * 2 + ["c"] * 2, ["bt.tag.c"]), (["b"] * 5, [])])

    def test_a_long_run_at_an_end(self):
        with tempfile.TemporaryDirectory() as folder:
            path = build([Match(Shape("{mail}@{host}.{word}", KINDS), Style("m", ink="red"))], folder)
            (marks, _), = drawn(path, ["x" * 200 + "@a.b" + "c" * 200])
        self.assertEqual(marks, ["m"] * 404)

    def test_mistakes_are_refused(self):
        for template in ("", "<a", "a>", "{nothing}", "{digits", "{digits 0}", "{digits 5-2}", "a*b", "a ", "{digits 99}", "{digits}.{digits}.{digits}", "{word}ed*"):
            with self.subTest(template), self.assertRaises(Unsupported):
                Shape(template)


class Files(unittest.TestCase):
    CASES = {"writing": ("It was finished, really, by EVERYONE", {"was finished": "passive", "really": "hedge", "EVERYONE": "shout"}),
             "privacy": ("support@example.com 4111 1111 1111 1234", {"4111 1111 1111": "block"}),
             "numbers": ("1234567 98765432100 2026", {"567": "group", "765": "group", "100": "group"}),
             "spelling": ("knee uphill mishap ship", {"k": "silent", "ee": "team", "sh ip": "", "sh": "team"}),
             "release": ("project falcon ships AB-12", {"project falcon": "name", "12": "ticket"})}

    def test_examples(self):
        self.assertEqual({p.stem for p in (ROOT / "examples/rules").glob("*.toml")}, set(self.CASES))
        for name, (text, wanted) in self.CASES.items():
            with self.subTest(name), tempfile.TemporaryDirectory() as folder:
                path = build(presets.rules_file(ROOT / f"examples/rules/{name}.toml"), folder)
                (marks, _), = drawn(path, [text])
                want = [None] * len(text)
                for part, key in wanted.items():
                    if key:
                        at = text.rindex(part)
                        want[at:at + len(part)] = [key] * len(part)
                self.assertEqual(marks, want)

    def test_a_box_takes_the_place_of_a_match(self):
        with tempfile.TemporaryDirectory() as folder:
            path = build(presets.rules_file(ROOT / "examples/rules/privacy.toml"), folder)
            (_, extra), = drawn(path, ["to ada@mail.example.org"])
        self.assertEqual(extra, ["bt.box.person"] + ["bt.gone"] * 19)

    def test_mistakes_are_named(self):
        for text, error in (("", "no [[rule]]"), ('[look.a]\nink="pink"', "ink"), ('[look.a]\ncolour="red"', "colour"), ('[[rule]]\nmatch="a"\nlook="b"', "look"), ('[look.a]\nline="under"\n[[rule]]\nwords=["a"]\nlook="a"', "words")):
            with self.subTest(text), tempfile.TemporaryDirectory() as folder:
                file = pathlib.Path(folder) / "rules.toml"
                file.write_text(text)
                with self.assertRaises(ValueError) as caught:
                    presets.custom(argparse.Namespace(rules=file, words=None))
                self.assertIn(error, str(caught.exception))


if __name__ == "__main__":
    unittest.main()
