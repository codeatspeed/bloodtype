"""Collects five public-domain authors from Project Gutenberg: the voices of the playground in docs/.

    fetch_public_domain.py [OUT-DIR]        default: corpora/public_domain

Writes for each author
    <author>/texts/   up to WORDS words, an equal share of each work, to build from
    <author>/peers/   the texts of the other four, and everyday English: what green is picked against
    <author>/unseen.txt   the rest of the works, which no build reads

All of the works were published before 1923 by authors who died before 1911, so they are in the public
domain in the United States and wherever a copyright lasts for 100 years after death or less. Gutenberg's header, licence
and notes are cut, and so are prefaces by other hands, stage directions and the names of speakers.
"""
import concurrent.futures
import pathlib
import re
import shutil
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
WORDS = 60_000
# Gutenberg's number, and the words the author's own text begins with: tables of contents and prefaces come before.
WORKS = {
    "twain": [(76, "You don’t know about me"), (74, "“TOM!”")],
    "wilde": [(174, "The studio was filled"), (844, "Did you hear what I was playing")],
    "austen": [(1342, "It is a truth universally"), (158, "Emma Woodhouse, handsome")],
    "shakespeare": [(1524, "Who’s there?"), (1533, "When shall we three"), (1540, "Boatswain!"), (1513, "Two households")],
    "poe": [(2147, "By late accounts"), (2148, "At Paris, just after")],
}
# A paragraph with a slur is left out, whoever wrote it, so that no font or skill can suggest the word.
SLURS = re.compile(r"\b(nigger|negro|darke?y|darkie|injun|squaw|coon|pickaninny|chinaman|savages?|jewess|gipsy|gypsy)", re.I)
HEADING = re.compile(r"(CHAPTER|Chapter|ACT|SCENE|VOLUME|PROLOGUE|EPILOGUE|FIRST ACT|SECOND ACT|THIRD ACT|THE END|FINIS)\b")
DIRECTION = re.compile(r"(Re-?enter|Enter|Exeunt|Exit|Flourish|Alarum|Thunder|Trumpets|Dies|Sings)\b")


def get(number):
    url = f"https://www.gutenberg.org/cache/epub/{number}/pg{number}.txt"
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "bloodtype-corpus"}), timeout=60) as reply:
        return reply.read().decode("utf-8-sig").replace("\r\n", "\n")


def clean(text, first_words):
    """One line for each paragraph or speech of the author's."""
    text = re.split(r"\*\*\* ?END OF TH", text)[0]
    text = text[re.search(r"^.*" + re.escape(first_words), text, re.M).start():]
    text = re.split(r"^(?:NOTES TO THE |Notes?:|End of (?:the )?Project)", text, flags=re.M)[0]
    text = re.sub(r"\[[^\]]*\]", " ", text)  # stage directions, illustrations, footnote marks
    text = text.replace("_", "").replace("--", "—")
    out = []
    for paragraph in re.split(r"\n\s*\n", text):
        lines = [line.strip() for line in paragraph.split("\n") if line.strip()]
        # In a play the first line of a speech is the speaker's name, in capitals.
        while lines and re.fullmatch(r"[A-Z][A-Z0-9 ,.’'&—-]+", lines[0]) and len(lines[0]) > 2:
            lines.pop(0)
        if not lines or HEADING.match(lines[0]) or DIRECTION.match(lines[0]):
            continue
        line = " ".join(" ".join(lines).split())
        if len(re.findall(r"[a-z]", line)) > 3 and not SLURS.search(line):
            out.append(line)
    return out


def share(works, limit):
    """An equal part of each work, from its beginning; what a short one leaves goes to the longer ones."""
    sizes = [sum(len(p.split()) for p in w) for w in works]
    quota = [0] * len(works)
    left, open_ = limit, sorted(range(len(works)), key=lambda i: sizes[i])
    for k, i in enumerate(open_):
        quota[i] = min(sizes[i], left // (len(open_) - k))
        left -= quota[i]
    build, rest = [], []
    for work, words in zip(works, quota):
        count, cut = 0, 0
        while cut < len(work) and count < words:
            count += len(work[cut].split())
            cut += 1
        build.append("\n\n".join(work[:cut]))
        rest.append("\n\n".join(work[cut:]))
    return build, rest


def main(out):
    out = pathlib.Path(out)
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        raw = dict(zip((n for works in WORKS.values() for n, _ in works), pool.map(get, (n for works in WORKS.values() for n, _ in works))))
    for author, works in WORKS.items():
        build, rest = share([clean(raw[n], start) for n, start in works], WORDS)
        shutil.rmtree(out / author, ignore_errors=True)
        (out / author / "texts").mkdir(parents=True)
        for (number, _), text in zip(works, build):
            (out / author / "texts" / f"{author}-{number}.txt").write_text(text + "\n", encoding="utf-8")
        (out / author / "unseen.txt").write_text("\n%%\n".join(r for r in rest if r) + "\n", encoding="utf-8")
        print(f"{author:12} {[len(t.split()) for t in build]} = {sum(len(t.split()) for t in build)} words, unseen {sum(len(t.split()) for t in rest)}")
    for author in WORKS:
        (out / author / "peers").mkdir()
        for other in WORKS:
            if other != author:
                for path in (out / other / "texts").iterdir():
                    shutil.copy(path, out / author / "peers")
        shutil.copy(ROOT / "baseline/neutral.txt", out / author / "peers/neutral.txt")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ROOT / "corpora/public_domain")
