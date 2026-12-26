"""Finds a profile's phrases in text by the rules the font follows. The font is the authority; this is
for measuring many texts quickly, and tests check that the two agree."""
import re
from collections import namedtuple

Match = namedtuple("Match", "start end phrase red")

LETTER = "A-Za-z0-9À-ÖØ-öø-ÿ"
JOINT = "'’\\-‑._"
WORD = re.compile(f"[{LETTER}]+(?:[{JOINT}][{LETTER}]+)*")
MAX_WORDS = 4


def plain(text):
    """Text as the brain reads it: no code, links, mentions or Markdown marks."""
    text = re.sub(r"```.*?(```|\Z)", "\n", text, flags=re.S)
    text = re.sub(r"`[^`\n]*`|https?://\S+|(?<!\w)@\w+", ";", text)
    text = re.sub(r"\]\([^)\n]*\)", "", text)
    return re.sub(r"[*~\\\[]", "", text)


class Matcher:
    def __init__(self, profile):
        self.red = {p["phrase"]: True for p in profile["red"]}
        self.red.update({p["phrase"]: False for p in profile["green"]})

    def find(self, text):
        words = [(m.start(), m.end()) for m in WORD.finditer(text)]
        out, i = [], 0
        while i < len(words):
            best = None
            for n in range(MAX_WORDS):
                if i + n >= len(words) or (n and text[words[i + n - 1][1]:words[i + n][0]] not in (" ", "\u00a0")):
                    break
                start, end = words[i][0], words[i + n][1]
                phrase = text[start:end].lower().replace("’", "'").replace("‑", "-").replace("\u00a0", " ")
                if phrase in self.red:
                    best = Match(start, end, text[start:end], self.red[phrase]), n
            if best:
                out.append(best[0])
                i += best[1]
            i += 1
        return out
