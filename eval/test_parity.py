"""Does every rule of a font work, and does nothing else fire? Read straight from HarfBuzz.

    eval/test_parity.py                      every preset, from the fonts in docs/fonts and a small custom one
    eval/test_parity.py output/ada           one author font, from its folder
"""
import argparse
import json
import pathlib
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

from common import ROOT, hb_lint, save

sys.path.insert(0, str(ROOT / "assembler"))
import presets  # noqa: E402
from compiler import Word, patch  # noqa: E402

FONTS = ROOT / "docs/fonts"
STANDALONE = {"secrets": "JetBrainsMonoSecrets", "logs": "JetBrainsMonoLogs", "trojan": "JetBrainsMonoTrojan", "slop": "InterSlop"}
VOICES = ("Twain", "Wilde", "Austen", "Shakespeare", "Poe")


def shaped(font, texts, on=True):
    """What the font marks in each text, as (style, text), with no clean-up of the text."""
    lines = [[(char, i) for i, char in enumerate(text)] for text in texts]
    return [[(style, text[start:end]) for style, start, end in hb_lint.marks(line, glyphs)]
            for text, line, glyphs in zip(texts, lines, hb_lint.shape(font, lines, on))]


def check_font(font, rules, examples=()):
    """The report on one font. Expected marks come from the definition of a rule, and not from the font."""
    words = {(r.text if r.exact else r.text.lower()): r for r in rules if isinstance(r, Word)}
    checks = {}

    def check(name, cases, on=True):
        """`cases` are (text, expected marks)."""
        got = shaped(font, [text for text, _ in cases], on)
        failed = [{"text": t, "expected": e, "got": g} for (t, e), g in zip(cases, got) if g != list(e)]
        checks[name] = {"cases": len(cases), "passed": len(cases) - len(failed), "failed": failed[:20]}

    def find(text):
        for key in (text, text.lower()):
            if key in words and (key == text or not words[key].exact):
                return words[key]

    def parts(text):
        """Longest-first reading of `text`."""
        tokens, runs, i = text.split(" "), [], 0
        while i < len(tokens):
            n = next((n for n in range(min(8, len(tokens) - i), 0, -1) if find(" ".join(tokens[i:i + n]))), 0)
            if n:
                found = " ".join(tokens[i:i + n])
                runs.append((find(found).style.key, found))
            i += n or 1
        return runs

    if examples:
        check("examples", examples)
    if words:
        phrases = [(r.text, r.style.key) for r in words.values()]
        check("every phrase alone", [(p, [(s, p)]) for p, s in phrases])
        loose = [(p, s) for p, s in phrases if not find(p).exact]
        if loose:
            check("Capitalised", [(t, [(s, t)]) for t, s in ((p[0].upper() + p[1:], s) for p, s in loose)])
            check("UPPER CASE", [(p.upper(), [(s, p.upper())]) for p, s in loose])
        for name, form in {"in quotes": '"{}"', "in curly quotes": "“{}”", "in single quotes": "'{}'", "before a period": "{}.",
                           "before a comma": "{}, qq", "in brackets": "({})", "between words": "qq {} qq", "between double spaces": "qq  {}  qq"}.items():
            check(name, [(form.format(p), [(s, p)]) for p, s in phrases])
        # Letters added to either end make other words. What is left may still hold a shorter phrase.
        check("not inside a longer word", [(t, parts(t)) for p, _ in phrases for t in (p + "zq", "zq" + p)])
        check("not beside an apostrophe or hyphen", [(t, parts(t)) for p, _ in phrases for t in (p + "'zq", p + "-zq", "zq-" + p)])
        pairs = [p for p, _ in phrases if " " in p]
        for name, mark in (("not across a comma", ", "), ("not across a double space", "  ")):
            check(name, [(p.replace(" ", mark, 1), [r for half in p.split(" ", 1) for r in parts(half)]) for p in pairs])
        check("control: no marks with the features off", [(p, []) for p, _ in phrases], on=False)
    alone = checks.get("every phrase alone") or checks["examples"]
    return {"font": font.name, "rules": len(rules), "dropped_rules": alone["cases"] - alone["passed"], "match_rate": alone["passed"] / alone["cases"],
            "cases": sum(c["cases"] for c in checks.values()), "passed": all(c["passed"] == c["cases"] for c in checks.values()), "checks": checks}


def author_rules(profile):
    """From the published profile, so this also shows that the font and the profile agree."""
    return presets.author(argparse.Namespace(out=profile.parent))


def custom(style):
    """A font from a word list that has a bit of everything, on the base that is at hand: the slop font has colours already, so an uncoloured one is made."""
    from fontTools.ttLib import TTFont
    words = "shall\nhereinafter\nbest efforts\nC++\n$100\ngame-changer\ndon't\nnaïve\nre: terms\n"
    examples = {"SHALL marshall shallow": ["SHALL"], "his Best Efforts.": ["Best Efforts"], "C++ is c++, not C+": ["C++", "c++"], "for $100 or $1000": ["$100"],
                "a naïve naïveté": ["naïve"], "Re: Terms": ["Re: Terms"], "game-changers don’t": ["don’t"], "pre-game-changer game-changer": ["game-changer"], "hereinafter": ["hereinafter"]}
    font = TTFont(FONTS / "JetBrainsMonoSecrets.ttf")
    del font["GSUB"]
    with tempfile.TemporaryDirectory() as tmp:
        path = pathlib.Path(tmp) / "words.txt"
        path.write_text(words, encoding="utf-8")
        rules = presets.custom(argparse.Namespace(words=path, style=style, label="NO"))
        made, _, file = patch(font, "Custom", rules)
        made.save(pathlib.Path(tmp) / f"{file}.ttf")
        key = rules[0].style.key
        return check_font(pathlib.Path(tmp) / f"{file}.ttf", rules, [(text, [(key, m) for m in found]) for text, found in examples.items()])


def reports():
    """(name, report) of every preset."""
    jobs = {name: lambda name=name, file=file: check_font(FONTS / f"{file}.ttf", presets.PRESETS[name].rules(None), presets.PRESETS[name].examples)
            for name, file in STANDALONE.items()}
    jobs |= {f"custom_{style}": lambda style=style: custom(style) for style in presets.CUSTOM}
    jobs |= {f"author_{name.lower()}": lambda name=name: check_font(FONTS / f"Inter{name}.ttf", author_rules(ROOT / f"docs/skills/{name.lower()}/voice_profile.json"))
             for name in VOICES}
    with ThreadPoolExecutor(4) as pool:
        return list(zip(jobs, pool.map(lambda job: job(), jobs.values())))


def main(folder=None):
    found = [(folder.name, check_font(next(folder.glob("*.ttf")), author_rules(folder / "voice_profile.json")))] if folder else reports()
    for name, report in found:
        save(f"parity_{name}.json", report)
        print(f"{name:20} {report['rules']:5} rules  match rate {report['match_rate']:.0%}  {report['cases']:6} cases  {'passed' if report['passed'] else 'FAILED'}")
        for check, c in report["checks"].items():
            if c["failed"]:
                print(f"    {check}: {c['passed']} of {c['cases']}, e.g. {c['failed'][:3]}")
    return 0 if all(report["passed"] for _, report in found) else 1


if __name__ == "__main__":
    sys.exit(main(pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else None))
