"""Does an author font know its author? No language model is called.

    eval/test_voice.py NAME --corpus DIR [--peers DIR] [--imitation FILE] [--unseen PATH] [--against LABEL=PATH ...]
    eval/test_voice.py --public-domain            the five voices of the playground, each against the other four

The font's phrases and range are made from the corpus and tried on --unseen, or, without it, on the last fifth of the
corpus, which is then left out of the making. Everything is cut into passages of about 150 words. A passage matches
the author if its anchors are in the author's range and nothing in it is red, which is when the playground turns green.
"""
import argparse
import contextlib
import io
import pathlib
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor

from common import ROOT, save

sys.path.insert(0, str(ROOT / "assembler"))
import author  # noqa: E402
import hb_lint  # noqa: E402
import phrases  # noqa: E402

LIMIT = 200  # passages of each kind
VOICES = ("Twain", "Wilde", "Austen", "Shakespeare", "Poe")


def read(path):
    paths = author.texts(path) if path.is_dir() else [path]
    found = [p for one in paths for p in author.passages(author.paragraphs(one.read_text(encoding="utf-8")))]
    return found[::max(1, len(found) // LIMIT)][:LIMIT]


def measure(profile, passages):
    match = phrases.Matcher({"red": profile["red"], "green": [{"phrase": p} for p in profile["anchors"]]})
    rows = []
    for text in passages:
        found, words = match.find(phrases.plain(text)), hb_lint.count_words(text)
        red = sum(m.red for m in found)
        rows.append((100 * red / words, 100 * (len(found) - red) / words, hb_lint.voice(profile, words, red, len(found) - red)))
    share = lambda test: round(sum(map(test, rows)) / len(rows), 3)
    return {"passages": len(rows), "red_per_100": round(sum(r[0] for r in rows) / len(rows), 2), "anchors_per_100": round(sum(r[1] for r in rows) / len(rows), 2),
            "no_red": share(lambda r: not r[0]), "in_range": share(lambda r: r[2]["zone"] == "in the pocket"), "matches": share(lambda r: r[2]["matches_author"])}, rows


def higher(ours, theirs):
    """How often a passage of ours has more anchors, less red, than one of theirs. 0.5 is a coin flip."""
    ours, theirs = ([r[1] - r[0] for r in rows] for rows in (ours, theirs))
    return round(sum((a > b) + .5 * (a == b) for a in ours for b in theirs) / len(ours) / len(theirs), 3)


def run(name, corpus, peers=None, imitation=None, unseen=None, against=()):
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        if unseen is None:
            (tmp / "corpus").mkdir()
            unseen = tmp / "unseen.txt"
            unseen.write_text("\n\n".join(author.split(corpus, tmp / "corpus")), encoding="utf-8")
            corpus = tmp / "corpus"
        with contextlib.redirect_stdout(io.StringIO()):
            profile = author.mine(argparse.Namespace(name=name, corpus=corpus, peers=peers, imitation=imitation, out=tmp))
        groups, rows = {}, {}
        for label, path in [(f"{name}, unseen", unseen), *against]:
            groups[label], rows[label] = measure(profile, read(path))
        ours, *rest = rows
        for label in rest:
            groups[label]["author_ranked_higher"] = higher(rows[ours], rows[label])
    return {"name": name, "author_words": profile["author_words"], "usual": profile["usual"], "groups": groups}


def public(name):
    folder = ROOT / "corpora/public_domain"
    against = [(other, folder / other.lower() / "unseen.txt") for other in VOICES if other != name] + [("Mixtral, 2023", ROOT / "baseline/ai_baseline.txt"), ("Models of 2026", ROOT / "baseline/modern_ai.txt")]
    return run(name, folder / name.lower() / "texts", folder / name.lower() / "peers", None, folder / name.lower() / "unseen.txt", against)


def table(report):
    lines = [f"{report['name']}: {report['author_words']:,} words, usually {report['usual']['low']} to {report['usual']['high']} anchors per 100 words", "",
             "| Text | Passages | Red per 100 | Anchors per 100 | No red | In range | Matches | Author ranked higher |", "|---|---|---|---|---|---|---|---|"]
    for label, g in report["groups"].items():
        rank = f"{g['author_ranked_higher']:.0%}" if "author_ranked_higher" in g else ""
        lines.append(f"| {label} | {g['passages']} | {g['red_per_100']} | {g['anchors_per_100']} | {g['no_red']:.0%} | {g['in_range']:.0%} | {g['matches']:.0%} | {rank} |")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("name", nargs="?", default="The author")
    parser.add_argument("--public-domain", action="store_true")
    for flag in ("corpus", "peers", "imitation", "unseen"):
        parser.add_argument(f"--{flag}", type=pathlib.Path)
    parser.add_argument("--against", nargs="*", default=[], metavar="LABEL=PATH")
    parser.add_argument("--save", action="store_true", help="also write the scores to eval/results")
    a = parser.parse_args()
    if a.public_domain:
        with ProcessPoolExecutor(5) as pool:
            reports = list(pool.map(public, VOICES))
    elif a.corpus:
        against = [(label, pathlib.Path(path)) for label, path in (item.split("=", 1) for item in a.against)] or [("Mixtral, 2023", ROOT / "baseline/ai_baseline.txt")]
        reports = [run(a.name, a.corpus, a.peers, a.imitation, a.unseen, against)]
    else:
        parser.error("name a --corpus, or use --public-domain")
    print("\n\n".join(map(table, reports)))
    if a.save:
        for report in reports:
            save(f"voice_{report['name'].lower().replace(' ', '_')}.json", report)


if __name__ == "__main__":
    main()
