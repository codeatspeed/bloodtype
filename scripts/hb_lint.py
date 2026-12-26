#!/usr/bin/env python3
"""Checks text against a voice font, and prints what the font marks as JSON.

    hb_lint.py --font InterAda.ttf draft.md
    echo "Let's delve into it" | hb_lint.py --font InterAda.ttf

The font decides: hb-shape shapes the text, and the glyphs it redrew are read back as
the phrases they came from. `voice` compares the whole text with the author's own. Code and links are not checked. Exit status: 0 passed (no red, and sentences
as uneven as the author's), 1 failed,
2 could not run. Needs only Python and hb-shape (Debian, Ubuntu: apt install libharfbuzz-bin).
"""
import argparse
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys

STYLED = re.compile(r"\.bt\.(?!end|safe)(\w+)$|^bt\.(block)$|^bt\.box\.(\w+)$")
SHORT = 50  # words below which a passage gets no verdict
HERE = pathlib.Path(__file__).resolve().parent
LIST_ITEM = re.compile(r"\s*([-*+]|\d+[.)]|#+|>|\|)\s")
HIDDEN = re.compile(r"^```.*?(?:^```|\Z)|`[^`\n]*`|https?://[^\s)>]+|\]\([^)\n]*\)", re.S | re.M)


def find_hb_shape():
    candidates = [os.environ.get("HB_SHAPE"), shutil.which("hb-shape")]
    candidates += [parent / ".tools/bin/hb-shape" for parent in HERE.parents]
    for path in candidates:
        if path and os.access(path, os.X_OK):
            return str(path)
    raise FileNotFoundError("hb-shape not found: install libharfbuzz-bin, or set HB_SHAPE")


def paragraphs(text):
    """Lines to shape, each a list of (character, offset in `text`).

    A paragraph that was wrapped by hand is one line, since a phrase may cross the wrap. Emphasis
    marks are dropped, and what is not checked becomes `|`, which ends any phrase.
    """
    text = HIDDEN.sub(lambda m: re.sub(r"[^\n]", "|", m.group()), text)
    lines, current, at = [], [], 0
    for line in text.split("\n"):
        if not line.strip() or LIST_ITEM.match(line):
            lines.append(current)
            current = []
        elif current:
            current.append((" ", at - 1))
        for i, char in enumerate(line):
            if char in " \t\r" and (not current or current[-1][0] == " "):
                continue
            if char not in "*~":
                current.append((" " if char in "\t\r" else char, at + i))
        at += len(line) + 1
    lines.append(current)
    return [line for line in lines if any(char.isalnum() for char, _ in line)]


def shape(font, lines, calt=True):
    """The glyphs of each line as (name, index of the character it came from)."""
    if not lines:
        return []
    source = "\n".join("".join(char for char, _ in line) for line in lines) + "\n"
    run = subprocess.run(
        [find_hb_shape(), f"--font-file={font}", f"--features=calt={int(calt)},ccmp={int(calt)}", "--direction=ltr", "--script=latn",
         "--no-positions", "--cluster-level=1", "--output-format=json"],
        input=source, capture_output=True, text=True, encoding="utf-8")
    if run.returncode:
        raise RuntimeError(run.stderr.strip() or "hb-shape failed")
    shaped = [json.loads(line) for line in run.stdout.splitlines() if line.strip()]
    if len(shaped) != len(lines):
        raise RuntimeError(f"hb-shape returned {len(shaped)} lines for {len(lines)}")
    return [[(glyph["g"], glyph["cl"]) for glyph in line] for line in shaped]


def marks(line, glyphs):
    """The marked runs of a shaped line as (style, start, end). The compiler names a redrawn glyph after its style."""
    runs, last = [], None
    for name, index in glyphs + [("", len(line))]:
        found = STYLED.search(name)
        style = found and next(filter(None, found.groups()))
        if name.startswith("bt.tag.") or (name.startswith("bt.box.") and style == last):
            continue  # the label after a match
        if last and style != last:
            runs[-1][2] = index
        if style and style != last:
            runs.append([style, index, None])
        last = style
    return runs


def matches(font, text):
    """Everything the font marks, in reading order."""
    lines = paragraphs(text)
    found = []
    for line, glyphs in zip(lines, shape(font, lines)):
        for style, start, end in marks(line, glyphs):
            chars = line[start:end]
            offset = chars[0][1]
            found.append({"style": style, "text": "".join(c for c, _ in chars), "line": text.count("\n", 0, offset) + 1, "start": offset, "end": chars[-1][1] + 1})
    return found


def count_words(text):
    return sum(any(c.isalnum() for c in w) for w in text.split())


def voice(profile, words, red, anchors):
    """How the whole passage compares with the author's own: a font cannot add up."""
    rate, usual = 100 * anchors / max(words, 1), profile["usual"]
    zone = ("too short to tell" if words < SHORT else "too generic" if rate < usual["low"] else "overdoing it" if rate > usual["high"] else "in the pocket")
    return {"zone": zone, "anchors_per_100_words": round(rate, 1), "usual": [usual["low"], usual["high"]], "matches_author": zone == "in the pocket" and not red}


def rhythm(style, text):
    """Sentence lengths against the author's. A font cannot see these, so they are counted here, by the
    rules of the brain: a line ends a sentence, and links, code and dashes do not."""
    text = re.sub(r"https?://\S+", ",", HIDDEN.sub(" , ", text))
    sentences = re.split(r"[.!?…]+(?=[\s\"'”’)*_]|$)|\n", text, flags=re.M)
    lengths = [n for n in (sum(any(c.isalpha() for c in w) for w in s.split()) for s in sentences) if n]
    if not lengths:
        return {"ok": True, "lengths": []}
    mean = sum(lengths) / len(lengths)
    deviation = (sum((n - mean) ** 2 for n in lengths) / len(lengths)) ** 0.5
    # A handful of sentences has no rhythm to speak of.
    return {"ok": len(lengths) < 6 or deviation >= style["deviation_floor"], "deviation": round(deviation, 1), "at_least": style["deviation_floor"],
            "under_6_words": sum(n < 6 for n in lengths), "over_20_words": sum(n > 20 for n in lengths), "lengths": lengths}


def lint(font, text, profile=None):
    found = matches(font, text)
    red, anchors = ([m["text"] for m in found if m["style"] == style] for style in ("ai", "anchor"))
    words = count_words(HIDDEN.sub(" ", text))
    result = {"passed": not red, "red_count": len(red), "anchor_count": len(anchors), "red_matches": red, "anchor_matches": anchors, "words": words}
    if profile:
        result["voice"] = voice(profile, words, len(red), len(anchors))
        result["rhythm"] = rhythm(profile["style"], text)
        result["passed"] = not red and result["rhythm"]["ok"]
    result["matches"] = found
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--font", required=True, type=pathlib.Path)
    parser.add_argument("--profile", type=pathlib.Path, help="voice_profile.json (default: the one beside the font)")
    parser.add_argument("--brief", action="store_true", help="leave out the position of every match")
    parser.add_argument("file", nargs="?", help="text to check (default: standard input)")
    args = parser.parse_args()
    try:
        if not args.font.is_file():
            raise FileNotFoundError(f"no font at {args.font}")
        profile = args.profile or args.font.with_name("voice_profile.json")
        profile = json.loads(profile.read_text(encoding="utf-8")) if profile.is_file() else None
        text = pathlib.Path(args.file).read_text(encoding="utf-8") if args.file and args.file != "-" else sys.stdin.read()
        if not text.strip():
            raise ValueError("the text is empty")
        result = lint(args.font, text, profile)
    except (OSError, ValueError, RuntimeError) as error:
        print(f"hb_lint: {error}", file=sys.stderr)
        return 2
    if args.brief:
        del result["matches"]
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
