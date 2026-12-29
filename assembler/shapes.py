"""Templates: what a match looks like, written out, in place of a regular expression.

    BUG-{digits}      {mail}@{host}.{word}      {is|was} {word}ed      <{digits 4}>-{digits 4}      *sh*

Text stands for itself. `{digits}` is a run of a kind, `{digits 4}`, `{digits 2-5}` and `{digits 5+}` one of that length, `{a|b}` one
of some texts. A match is a whole word, or a whole run; a `*` at an end lets the word go on there. `<..>` marks only a part.

A regular expression needs a machine that follows every match that may be under way, and a font has to keep its state in extra glyphs.
A template has none. A run inside it is written out once for each length, up to RUN, so a rule of the font sees a whole match at once,
and is tried only where its first characters are. A run of whole-word characters at an end may have any length: the rule needs one
character of it, and the mark then spreads from there. It is the way of Hyperscan: find what is fixed, and look around it.
"""
import itertools
import re
import string

WORD = frozenset(string.ascii_letters + string.digits + "_" + "".join(chr(c) for c in range(0xC0, 0x100) if c not in (0xD7, 0xF7)))
KINDS = {"digits": frozenset(string.digits), "word": WORD, "letters": WORD - frozenset(string.digits + "_"), "capitals": frozenset(c for c in WORD if c.isupper()),
         "small": frozenset(c for c in WORD if c.islower()), "hex": frozenset(string.hexdigits)}
RUN = 24       # the longest run inside a template
LONGEST = 60   # HarfBuzz reads 64 glyphs at most
VARIANTS = 1500


class Unsupported(ValueError):
    pass


def kind(text):
    """A kind of one's own, from others and from characters: `word . + -`, or `a-f 0-9`."""
    out = frozenset()
    for part in text.split():
        out |= KINDS.get(part) or frozenset(chr(c) for c in range(ord(part[0]), ord(part[-1]) + 1)) if len(part) == 3 and part[1] == "-" or part in KINDS else frozenset(part)
    return out


class Shape:
    """A template as `variants`, in the order to try them: [(characters allowed at each place, places that are marked), ..].
    With `left`, a set, the match goes on to the left of the first place over those characters, and with `right` after the last."""

    def __init__(self, text, kinds=None, fold=False):
        kinds, self.text = {**KINDS, **{k: kind(v) for k, v in (kinds or {}).items()}}, text
        both = lambda chars: frozenset(c for x in chars for c in ((x, x.lower(), x.upper()) if fold else (x,)) if len(c) == 1)
        self.open = [text.startswith("*"), text.endswith("*") and not text.endswith("\\*")]
        body = text[self.open[0]:len(text) - self.open[1]]
        parts, marked, some = [], False, False  # (choices, marked), each a list of tuples of sets, or a run (set, least, most)
        for token in re.findall(r"\\.|\{[^{}]*\}|.", body, re.S):
            if token in "<>":
                if marked == (token == "<"):
                    raise Unsupported(f"{text!r}: `<` and `>` go in pairs")
                marked, some = token == "<", True
            elif token[0] == "{" and len(token) > 1:
                inner = token[1:-1]
                run = re.fullmatch(r"(\w+)(?: (\d+)(?:(\+)|-(\d+))?)?", inner)
                if "|" in inner:
                    parts.append(([tuple(both(c) for c in choice) for choice in inner.split("|")], marked))
                elif run and run[1] in kinds:
                    least = int(run[2] or 1)
                    most = int(run[4]) if run[4] else least if run[2] and not run[3] else None
                    if not 1 <= least <= (most or RUN) <= RUN:
                        raise Unsupported(f"{text!r}: a run has 1 to {RUN} characters")
                    parts.append(((both(kinds[run[1]]), least, most), marked))
                else:
                    raise Unsupported(f"{text!r}: no kind {inner!r}; there are {', '.join(sorted(kinds))}")
            elif token in "{}*":
                raise Unsupported(f"{text!r}: put a backslash before a {token!r} that stands for itself")
            else:
                parts.append(([(both(token[-1]),)], marked))
        if marked or not parts:
            raise Unsupported(f"{text!r}: " + ("`<` and `>` go in pairs" if marked else "is empty"))
        self.parts = parts = [(what, m or not some) for what, m in parts]
        endless = lambda part: isinstance(part[0], tuple) and part[0][2] is None and part[0][0] >= WORD
        self.left = parts[0][0][0] if endless(parts[0]) and not self.open[0] else None
        self.right = parts[-1][0][0] if endless(parts[-1]) and not self.open[1] else None
        if len(parts) == 1 and self.left:
            self.left = None  # from the first character on
            self.before = parts[0][0][0]
        else:
            self.before = None
        if self.left and self.open[1]:
            raise Unsupported(f"{text!r}: a run at the start and a `*` at the end leave open where a match stops")
        choices = []
        for n, (what, m) in enumerate(parts):
            if isinstance(what, list):
                choices.append([([(chars, m) for chars in choice], None) for choice in what])
            else:
                chars, least, most = what
                once = n == 0 and self.left or n == len(parts) - 1 and self.right
                choices.append([([(chars, m)] * size, chars) for size in ([least] if once else range(most or RUN, least - 1, -1))])
        total = 1
        for c in choices:
            total *= len(c)
        if total > VARIANTS:
            raise Unsupported(f"{text!r} stands for {total} rules, more than {VARIANTS}; give its runs a length, or use fewer of them")
        self.variants = []
        for picked in itertools.product(*choices):
            places = [place for part, _ in picked for place in part]
            if not places or len(places) > LONGEST:
                continue
            first, last = next((c for p, c in picked if p), None), next((c for p, c in reversed(picked) if p), None)
            # What may not stand beside a match: more of the run, or of the word.
            before = frozenset() if self.left else self.beside(places[0][0], None if self.open[0] else first, self.open[0])
            after = frozenset() if self.right else self.beside(places[-1][0], None if self.open[1] else last, self.open[1])
            if (places, before, after) not in self.variants:
                self.variants.append((places, before, after))
        if not self.variants or not any(m for places, _, _ in self.variants for _, m in places):
            raise Unsupported(f"{text!r} marks nothing, or is longer than {LONGEST} characters")
        if any(" " in places[-1][0] or " " in places[0][0] for places, _, _ in self.variants):
            raise Unsupported(f"{text!r} starts or ends with a space")

    @staticmethod
    def beside(chars, run, open_):
        if open_:
            return frozenset()
        return (WORD if chars & WORD else frozenset()) | (run or frozenset())

    def regex(self):
        """The same as a regular expression, for the tests."""
        some = lambda chars: "[" + "".join(re.escape(c) for c in sorted(chars)) + "]"
        out, sides = "", []
        for n, (what, m) in enumerate(self.parts):
            if isinstance(what, list):
                item = "(?:" + "|".join("".join(some(c) for c in choice) for choice in what) + ")"
            else:
                chars, least, most = what
                endless = n == 0 and (self.left or self.before) or n == len(self.parts) - 1 and self.right
                item = some(chars) + f"{{{least},{'' if endless else most or RUN}}}"
            out += f"({item})" if m else f"(?:{item})"
        _, before, after = self.variants[0]
        before, after = before | (self.left or frozenset()), after | (self.right or frozenset())
        return (f"(?<!{some(before)})" if before else "") + out + (f"(?!{some(after)})" if after else "")
