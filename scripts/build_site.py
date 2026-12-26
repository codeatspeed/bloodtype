"""Fills docs/, the public playground: patches the fonts, and writes their data.

    build_site.py            (needs fetch_fonts.py --site, fetch_public_domain.py and Blood; see the README)

Writes docs/fonts, docs/skills and docs/data.js. The pages, site.css and site.js are written by hand.
"""
import json
import pathlib
import shutil
import subprocess
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "assembler"))
import presets  # noqa: E402

DOCS, CORPUS, BASES = ROOT / "docs", ROOT / "corpora/public_domain", ROOT / "fonts"
STANDALONE = {"secrets": "JetBrainsMono", "logs": "JetBrainsMono", "trojan": "JetBrainsMono", "slop": "Inter"}
# What `custom` can do, on fonts of other kinds: the list in examples/, the font, its new name, and how it marks.
LISTS = {
    "contract": ("HankenGrotesk", "Contract", "--style", "label", "--label", "LAW"),
    "codenames": ("Onest", "Codenames", "--style", "block"),
    "deprecated": ("GeistMono", "Deprecated", "--style", "underline"),
    "nuts": ("Gabarito", "Nuts", "--style", "label", "--label", "NUTS"),
}
# Name, full name, the excerpt's source, its first words, and its length in words. It comes from the part of
# the works that the font was not built from.
VOICES = [
    ("Twain", "Mark Twain", "Adventures of Huckleberry Finn", "Sometimes we’d have that whole river", 120),
    ("Wilde", "Oscar Wilde", "The Picture of Dorian Gray", "The curiously carved mirror", 110),
    ("Austen", "Jane Austen", "Pride and Prejudice", "Elizabeth’s spirits soon rising", 130),
    ("Shakespeare", "William Shakespeare", "Hamlet", "Alas, poor Yorick", 110),
    ("Poe", "Edgar Allan Poe", "The Fall of the House of Usher", "During the whole of a dull", 90),
]
# One message for all five, written for the demo in the manner of a chatbot.
MESSAGE = """Hi team! In today's fast-paced world, a seamless checkout is crucial. After taking a closer look at our progress, we have made the strategic decision to move the launch from 3 March to 17 March.

During testing, the system paid 41 refunds twice. It is important to note that no customer lost money. This is a testament to the importance of robust testing, and Priya's team is leveraging best practices to deliver a comprehensive fix.

Moreover, the price will remain $20. Whether you're in sales or support, please don't hesitate to reach out to Priya with any questions. Ultimately, this journey will empower us to unlock our full potential!"""
# The same message, rewritten by Claude with each author's skill until it passed the skill's check. No fact may get lost on
# the way: tests/test_site.py looks for FACTS in every version.
SKILLED = {
    "Twain": """We reckoned to launch on the 3rd of March, and we ain't going to. It will be the 17th. I don't like it any better than you do.

Here is how it was. We were trying out the checkout, and it paid back 41 refunds, and then it got so pleased with itself that it went and paid the whole 41 over again. No customer lost a cent by it. But a machine that will give money away twice will do it a third time if you let it alone, so Priya's team have got it in pieces, and they are mending it.

The price is still $20. If you want to know anything more, ask Priya. I would only make it up.""",
    "Wilde": """My dear colleagues, the launch will not take place on the 3rd of March. It will take place on the 17th. To be punctual is charming, but to be right is so much rarer.

I am afraid the checkout has been generous. We tried it with 41 refunds, and it paid every one of them twice, with the air of a man who has come into money and does not intend to keep it. No customer has lost a penny. Priya's team are now curing it of the habit.

The price is still $20. Nowadays people suppose that a thing must cost more because it is late. Have you any questions? Ask Priya. I have only epigrams.""",
    "Austen": """It is with real regret that I must inform you that the launch, which had been so confidently fixed for the 3rd of March, is put off to the 17th.

The checkout is entirely to blame. Upon being tried, it was found to have paid 41 refunds, and then, from an excess of civility, to have paid them all again. No customer has lost any thing by it; but such generosity could not be long supported, and Priya's team are doing every thing in their power to correct it.

The price, you will be glad to hear, is still $20. Those who have questions had better apply to Priya, who can answer them, and not to me, who can only be sorry.""",
    "Shakespeare": """Good friends, a word. We said the 3rd of March, and the 3rd it shall not be. Look for our launch upon the 17th.

Why, what's the matter? Marry, sir, the checkout. We did but prove it, and it paid 41 refunds like an honest fellow; then, being drunk with giving, it paid the 41 again. No customer hath lost a penny by it. Yet I'll not trust a purse that opens twice to one knock, and Priya's team have the knave upon the table now, and will mend him ere we open.

The price? $20 still, as I am a true man. If thou hast more to ask, go to Priya, and ask it there. I have done.""",
    "Poe": """It will not be the 3rd of March. I had fixed my whole soul upon that day, and it is gone. The launch is now appointed for the 17th.

You will ask me why. We were trying the checkout, and it paid, one after another, 41 refunds, and then there was an interval of perfect silence; and then, at length, slowly, and with a horrible exactness, it began to pay them again, the whole 41, from the first to the very last! No customer has lost a cent. Of this I am certain. But the thing is not yet at rest, and Priya's team are at this moment bent over it, in search of the cause.

The price is still $20. If you have questions, carry them to Priya. I can say no more.""",
}
FACTS = {
    "The launch moves from 3 March to 17 March": [r"\b3(rd of)? March\b", r"\b17(th| March)\b"],
    "A test paid 41 refunds twice": [r"\b41 refunds\b", r"\b(twice|again)\b"],
    "No customer lost money": [r"\b[Nn]o customer (lost|has lost|hath lost)\b"],
    "Priya’s team is fixing it": [r"\bPriya's team\b"],
    "The price stays $20, and Priya takes questions": [r"\$20\b", r"\b(to|[Aa]sk) Priya\b"],
}


def excerpt(slug, start, words):
    text = (CORPUS / slug / "unseen.txt").read_text(encoding="utf-8")
    found, count = [], 0
    for paragraph in text[text.index(start):].split("\n\n"):
        room = words - count
        if room <= 0:
            break
        sentences, kept = paragraph.split(". "), []
        for sentence in sentences:
            if kept and sum(len(s.split()) for s in kept) >= room:
                break
            kept.append(sentence)
        whole = len(kept) == len(sentences)
        found.append(". ".join(kept) + ("" if whole else "."))
        count += len(found[-1].split())
        if not whole:
            break
    return "\n\n".join(found)


def patch(base, *options):
    run = subprocess.run([ROOT / "bloodtype", "patch", BASES / f"{base}-Regular.ttf", *map(str, options)], capture_output=True, text=True)
    if run.returncode:
        sys.exit(run.stderr)


def standalone(preset):
    patch(STANDALONE[preset], "--preset", preset, "--out", DOCS / "fonts")


def custom(words):
    base, name, *style = LISTS[words]
    build = ROOT / "output/lists"
    patch(base, "--preset", "custom", "--words", ROOT / f"examples/{words}.txt", "--name", name, *style, "--out", build)
    shutil.copy(build / f"{base}{name}.woff2", DOCS / "fonts")  # the pages show these, and offer no download


def author(voice):
    name, full, work, start, words = voice
    slug, build = name.lower(), ROOT / "output" / name.lower()
    patch("Inter", "--preset", "author", "--name", name, "--corpus", CORPUS / slug / "texts", "--peers", CORPUS / slug / "peers", "--out", build)
    for kind in ("ttf", "woff2"):
        shutil.copy(build / f"Inter{name}.{kind}", DOCS / "fonts")
    (DOCS / "skills" / slug).mkdir()
    for file in ("SKILL.md", "voice_profile.json"):
        shutil.copy(build / "skill" / file, DOCS / "skills" / slug)
    # The whole skill, with the linter and the font that SKILL.md calls for. Fixed dates keep the file the same.
    with zipfile.ZipFile(DOCS / "skills" / f"{slug}.zip", "w", zipfile.ZIP_DEFLATED) as bundle:
        for path in [*sorted((build / "skill").iterdir()), BASES / "OFL-Inter.txt"]:
            info = zipfile.ZipInfo(f"write-like-{slug}/{path.name}", (2026, 1, 1, 0, 0, 0))
            info.compress_type, info.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
            bundle.writestr(info, path.read_bytes())
    profile = json.loads((build / "voice_profile.json").read_text(encoding="utf-8"))
    return {"slug": slug, "name": name, "full": full, "work": work, "usual": profile["usual"], "skilled": SKILLED[name],
            "excerpt": excerpt(slug, start, words), "red": [p["phrase"] for p in profile["red"]], "anchors": profile["anchors"]}


def main():
    subprocess.run(["bash", "-c", "command -v blood"], check=True, stdout=subprocess.DEVNULL)
    for folder in ("fonts", "skills"):
        shutil.rmtree(DOCS / folder, ignore_errors=True)
        (DOCS / folder).mkdir(parents=True)
    for licence in BASES.glob("OFL-*.txt"):
        shutil.copy(licence, DOCS / "fonts")
    author_first = author(VOICES[0])  # compiles the brain, which the others then find ready
    with ThreadPoolExecutor(4) as pool:
        others, made, listed = pool.map(author, VOICES[1:]), pool.map(standalone, STANDALONE), pool.map(custom, LISTS)
        voices, _, _ = [author_first, *others], list(made), list(listed)
    data = {"message": MESSAGE, "facts": list(FACTS), "slop": presets.lines(presets.HERE / "slop.txt"), "voices": voices}
    (DOCS / "data.js").write_text(f"window.DATA = {json.dumps(data, ensure_ascii=False)}\n", encoding="utf-8")
    (DOCS / ".nojekyll").touch()
    print(f"docs: {len(STANDALONE)} standalone fonts, {len(LISTS)} lists, {len(voices)} voices, {sum(f.stat().st_size for f in DOCS.rglob('*') if f.is_file()) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
