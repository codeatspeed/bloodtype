"""The voice system of the `author` preset: mines the texts, measures how often the author uses the phrases the font
tints, and writes the skill."""
import json
import math
import pathlib
import re
import shutil
import string
import subprocess
import sys
import tempfile
from collections import Counter

import presets

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import hb_lint  # noqa: E402
import phrases  # noqa: E402

RED_SHOWN, PASSAGE, HELD_OUT = 150, 150, .2
# How many times more often than people AI has to use a phrase for the font to call it AI. Texts that imitate the author
# are about the author's own subjects, so less is enough there.
LIFT, IMITATION_LIFT = 40, 15


def brain(options, corpus, out):
    command = [ROOT / "brain/brain", "build", "--author-dir", corpus, "--baseline", ROOT / "baseline/ai_baseline.txt", "--neutral", ROOT / "baseline/neutral.txt",
               "--name", options.name, "--out-dir", out]
    for flag in ("peers", "imitation"):
        if getattr(options, flag):
            command += [f"--{flag}", getattr(options, flag)]
    run = subprocess.run([str(c) for c in command], capture_output=True, text=True)
    if run.returncode:
        raise ValueError(run.stderr.strip())
    profile = json.loads((pathlib.Path(out) / "voice_profile.json").read_text(encoding="utf-8"))
    written = "\n\n".join(p.read_text(encoding="utf-8") for p in texts(corpus))
    profile["red"] = drift(profile, written)
    names = proper(written)
    profile["green"] = [p for p in profile["green"] if not names.intersection(p["phrase"].split())]
    profile["anchors"] = presets.anchors(profile)
    return profile, run.stdout


def texts(folder):
    return sorted(p for p in folder.iterdir() if p.suffix in (".txt", ".md"))


def times(found, text):
    """How often each phrase is in the text."""
    match = phrases.Matcher({"red": [{"phrase": p} for p in found], "green": []})
    return Counter(m.phrase.lower().replace("’", "'") for m in match.find(phrases.plain(text)))


def drift(profile, written):
    """What the font calls AI. The label is a claim, so a word that people use too, or a mere topic, is not enough: this
    takes the reviewed list, without what the author does write, and those mined phrases that hardly any person uses."""
    baseline, neutral = ((ROOT / f"baseline/{name}.txt").read_text(encoding="utf-8") for name in ("ai_baseline", "neutral"))
    mined = {p["phrase"]: p for p in profile["red"]}
    listed = [p.lower() for p in presets.lines(presets.HERE / "slop.txt")]
    people = times(mined, neutral)

    def lift(p):
        human = (p["author_count"] + p["peer_count"] + people[p["phrase"]] + 1) / (profile["author_words"] + profile["peer_words"] + profile["neutral_words"])
        return max(p["baseline_count"] / profile["baseline_words"] / LIFT, p["imitation_count"] / max(profile["imitation_words"], 1) / IMITATION_LIFT) / human
    own, by_ai = times(listed, written), times(listed, baseline)
    found = [mined.get(p) or {"phrase": p, "author_count": own[p], "baseline_count": by_ai[p]} for p in listed if own[p] < 2]
    found += [p for p in mined.values() if p["phrase"] not in set(listed) and lift(p) >= 1]
    return sorted(found, key=lambda p: (-p["baseline_count"], p["phrase"]))


def proper(text):
    """Words that are nearly always capitalised: names say what a text is about, and not how it is written."""
    forms = {}
    for word in phrases.WORD.findall(text):
        for form in {word, re.sub(r"['’]s$", "", word)}:
            forms.setdefault(form.lower().replace("’", "'"), []).append(form[0].islower())
    return {w for w, lower in forms.items() if sum(lower) < .2 * len(lower) and not re.match(r"i\b", w)}


def paragraphs(text):
    return [p for p in re.split(r"\n\s*\n|^(?=%%)", text, flags=re.M) if p.strip()]


def split(corpus, folder):
    """Writes four fifths of the texts to `folder` and returns the paragraphs of the rest: every fifth file, or, if there
    are only a few files, the end of each."""
    rest, files = [], texts(corpus)
    for i, path in enumerate(files):
        parts = paragraphs(path.read_text(encoding="utf-8"))
        if len(files) >= 10:
            cut = 0 if i % 5 == 4 else len(parts)
        else:
            total, seen, cut = sum(len(p.split()) for p in parts), 0, 0
            while cut < len(parts) and seen < (1 - HELD_OUT) * total:
                seen += len(parts[cut].split())
                cut += 1
        if cut:
            (folder / path.name).write_text("\n\n".join(parts[:cut]) + "\n", encoding="utf-8")
        rest += parts[cut:]
    return rest


def passages(parts):
    """Pieces of about 150 words, across paragraphs."""
    out, current = [], []
    for part in parts:
        current += re.sub(r"^%%.*\n?", "", part).split()
        while len(current) >= PASSAGE:
            out.append(" ".join(current[:PASSAGE]))
            current = current[PASSAGE:]
    return out


def rates(profile, passages):
    """Anchors per 100 words in each text."""
    match = phrases.Matcher({"red": profile["red"], "green": [{"phrase": p} for p in profile["anchors"]]})
    return [100 * sum(not m.red for m in match.find(phrases.plain(t))) / hb_lint.count_words(t) for t in passages]


def mine(options):
    """Writes voice_profile.json. The author's usual rate comes from a fifth of the texts that the phrases it counts were
    not picked from: on the texts they were picked from, any phrases do well."""
    print("mining the texts")
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        (tmp / "first").mkdir()
        held = passages(split(options.corpus, tmp / "first"))
        if len(held) < 10:
            raise ValueError(f"the texts are too short: a fifth of them makes {len(held)} passages of {PASSAGE} words, and 10 are needed")
        found = sorted(rates(brain(options, tmp / "first", tmp / "trial")[0], held))
    profile, said = brain(options, options.corpus, options.out)
    at = lambda share: found[int(share * len(found))]
    # Rounded outwards. Without a single anchor nothing speaks for the author, however plain their own passages can be.
    low, middle, high = math.floor(10 * max(at(.1), 100 / PASSAGE)) / 10, round(at(.5), 1), math.ceil(10 * at(.9)) / 10
    profile["usual"] = {"low": low, "middle": middle, "high": high, "passages": len(found)}
    (options.out / "voice_profile.json").write_text(json.dumps(profile, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(said.strip() + f"; the font marks {len(profile['red'])} as AI and {len(profile['anchors'])} as the author's, usually {low} to {high} per 100 words")
    if not options.peers:
        print("bloodtype: no --peers, so the anchors set the author apart from AI, and not from other people", file=sys.stderr)
    return profile


def quoted(found):
    return ", ".join(f'"{p}"' for p in found)


def count(share, sentences):
    """A share of the sentences as a range a writer can aim at: `3 or 4`, or `at most 1`."""
    n = share / 100 * sentences
    return "at most 1" if n < 0.75 else f"{max(1, int(n))} or {max(1, int(n)) + 1}"


def rhythm_lines(s, name):
    sentences = 150 / s["words_per_sentence"]
    low, middle, high = (f"{s[k]:g}" for k in ("paragraph_low", "paragraph_median", "paragraph_high"))
    return "\n".join([
        f"- Sentences: median {s['median_sentence']:g} words, standard deviation {s['sentence_deviation']:g}. "
        f"{s['short_sentences']:.0f}% have fewer than 6 words, {s['long_sentences']:.0f}% have more than 20.",
        f"- Target for 150 words: about {sentences:.0f} sentences. Of these, {count(s['short_sentences'], sentences)} of 2 to 5 words, and "
        f"{count(s['long_sentences'], sentences)} of more than 20 words that carry a whole explanation. The rest fall in between, at different lengths.",
        "- Put a short sentence next to a long one. Do not write three in a row of about the same length.",
        f"- The check measures this: the standard deviation of a text must reach {s['deviation_floor']:g}, as four in five stretches by {name} do. "
        "Reach it with one or two long sentences, not by chopping everything else into fragments.",
        f"- Paragraphs: median {middle} sentence{'' if middle == '1' else 's'}, and half of them have {low} to {high}. "
        f"{s['one_sentence_paragraphs']:.0f}% are a single sentence.",
    ])


def style_lines(s):
    return (f"- Contractions: about {s['contractions']:g} per 100 words, not counting words in 's.\n"
            f"- First person (I, me, my): about {s['first_person']:g} per 100 words." + (" Say what you think and did." if s["first_person"] >= 2 else ""))


def skill(options, family, path):
    """The folder an agent needs: SKILL.md, the linter, and the font and profile it reads."""
    folder = options.out / "skill"
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir()
    profile = json.loads((options.out / "voice_profile.json").read_text(encoding="utf-8"))
    several = lambda found, n: [p for p in found if " " in p][:n]
    single = lambda found, n: [p for p in found if " " not in p][:n]
    red, anchors = [p["phrase"] for p in profile["red"]], profile["anchors"]
    others = [p["phrase"] for p in profile["green"] if p["phrase"] not in set(anchors)]
    # Phrases say more about the habit than single words do, so they fill half of the list.
    shown = several(red, RED_SHOWN // 2)
    shown += single(red, RED_SHOWN - len(shown))
    usual = profile["usual"]
    template = string.Template((ROOT / "templates/SKILL.md.tmpl").read_text(encoding="utf-8"))
    text = template.substitute(
        name=options.name, slug=re.sub(r"[^a-z0-9]", "", options.name.lower()), family=family, font=path.name, author_words=f"{profile['author_words']:,}",
        others="other people do" if profile["peer_words"] else "AI prose does", low=f"{usual['low']:g}", middle=f"{usual['middle']:g}", high=f"{usual['high']:g}",
        style=style_lines(profile["style"]), rhythm=rhythm_lines(profile["style"], options.name), openers=quoted(o["text"] for o in profile["openers"][:15]),
        anchors=f"- {quoted(several(anchors, 100))}\n- {quoted(single(anchors, 100))}", more=f"- {quoted(several(others, 40))}\n- {quoted(single(others, 40))}",
        vocabulary=", ".join(v["text"] for v in profile["vocabulary"][:40]), habits=quoted(h["text"] for h in profile["habits"][:40]),
        red_shown=len(shown), red_total=len(red), red=quoted(shown))
    (folder / "SKILL.md").write_text(text, encoding="utf-8")
    for source in (path, options.out / "voice_profile.json", ROOT / "scripts/hb_lint.py"):
        shutil.copy(source, folder)
