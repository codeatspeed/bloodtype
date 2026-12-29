"""The presets: what each font looks for, and how it shows it. Adding one means adding an entry here; the compiler stays as it is.

A `standalone` font does one job, and its marks explain themselves. A `voice-system` is a font together with a meter
and a skill, because a font cannot score a whole passage.
"""
import json
import pathlib
import re
import tomllib
from dataclasses import dataclass, field, replace
from typing import Callable

from compiler import ALNUM, DIGITS, INKS, Pattern, Match, Style, Symbol, Word, literal
from shapes import Shape

HERE = pathlib.Path(__file__).resolve().parent
STANDALONE, VOICE = "standalone", "voice-system"
UPPER = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

AI = Style("ai", wave="red", tag="AI")
ANCHOR = Style("anchor", ink="teal")
ANCHORS = 180
OWN = ("rules", "name")  # options of any preset


@dataclass(frozen=True)
class Preset:
    name: str
    category: str
    suffix: str     # goes after the name of the font
    summary: str
    rules: Callable  # takes the parsed options and returns the rules
    options: tuple = ()
    # What the font has to do: (text, [(style, the part it marks), ...]). eval/test_parity.py checks these.
    examples: tuple = field(default=(), repr=False)


# -- secrets

BLOCK = Style("block", block=True)
TOKEN = ALNUM + "_-"


def secret(prefix, least, chars=TOKEN, exact=None):
    """The characters after `prefix`, once there are `least` of them. The prefix stays, to say what is hidden."""
    if exact:
        return Pattern((chars,) * exact, BLOCK, lead=tuple(prefix), not_before=ALNUM, not_after=ALNUM)
    return Pattern((chars,), BLOCK, lead=tuple(prefix), ahead=(chars,) * (least - 1), then=TOKEN, not_before=TOKEN)


def secrets(_):
    rules = [secret(p, 12) for p in ("ghp_", "gho_", "ghu_", "ghs_", "ghr_", "github_pat_")]
    rules += [secret(p, 8) for p in ("sk-ant-", "sk-proj-", "sk-svcacct-", "sk-admin-", "xoxb-", "xoxp-")]
    # A bare `sk-` begins ordinary names too. Keys have no hyphen for at least 20 characters.
    rules.append(secret("sk-", 20, ALNUM))
    rules += [secret(p, 0, UPPER + DIGITS, exact=16) for p in ("AKIA", "ASIA")]
    # The secret half of an AWS key has no prefix. The name it is usually given stands in for one.
    chars = ALNUM + "/+="
    for name in ("secret_access_key", "SECRET_ACCESS_KEY"):
        for between in ("=", '="', "='", " = ", ' = "', " = '", ": ", ': "', '": "'):
            rules.append(Pattern((chars,), BLOCK, lead=tuple(name + between), ahead=(chars,) * 19, then=chars))
    return rules


# -- logs

ERROR, WARN, OK, DIM = Style("error", ink="red"), Style("warn", ink="amber"), Style("ok", ink="green"), Style("dim", ink="gray")


def logs(_):
    rules = [Word(w, ERROR, exact=True) for w in ("ERROR", "FATAL", "PANIC", "OOMKilled", "ECONNREFUSED", "500", "502", "503")]
    rules += [Word(w, WARN, exact=True) for w in ("WARN", "WARNING", "429", "DEPRECATED")] + [Word("timeout", WARN)]
    rules += [Word(w, OK, exact=True) for w in ("200 OK", "PASS", "READY", "INFO")]
    d, rest = DIGITS, DIGITS + "TZ:.,+-"
    rules.append(Pattern((d, d, d, d, "-", d, d, "-", d, d), DIM, then=rest, not_before=ALNUM + "-"))
    rules.append(Pattern((d, d, ":", d, d, ":", d, d), DIM, then=rest, not_before=ALNUM + ":"))
    return rules


# -- trojan

DANGER = Style("danger", wave="red")
CYRILLIC = Style("cyr", ink="red", box="CYR")
INVISIBLE = {"\u200b": "ZWSP", "\u200c": "ZWNJ", "\u200d": "ZWJ", "\u200e": "LRM", "\u200f": "RLM", "\u202a": "LRE", "\u202b": "RLE", "\u202c": "PDF",
             "\u202d": "LRO", "\u202e": "RLO", "\u2060": "WJ", "\u2066": "LRI", "\u2067": "RLI", "\u2068": "FSI", "\u2069": "PDI", "\ufeff": "BOM"}
LOOKALIKES = "аеорсухіјѕАВЕКМНОРСТХІЈЅ"  # Cyrillic
# A word with one of these is Cyrillic in earnest, and its other letters are fine.
DISTINCT = "".join(chr(c) for c in range(0x400, 0x460) if chr(c) not in LOOKALIKES)


def trojan(_):
    rules = [Symbol(char, Style(name.lower(), ink="red", box=name, replace=True)) for char, name in INVISIBLE.items()]
    rules += [Symbol(char, CYRILLIC, unless_near=DISTINCT) for char in LOOKALIKES]
    name = ALNUM + "_"
    rules.append(literal("eval(", DANGER, not_before=name + "."))  # `model.eval()` is no danger
    rules += [literal(t, DANGER, not_before=name, not_after=DIGITS) for t in ("chmod 777", "chmod -R 777")]
    rules.append(literal("dangerouslySetInnerHTML", DANGER, not_before=name, not_after=name))
    rules += [literal(t, DANGER, not_before=name, not_after=name) for t in ("verify=False", "verify = False")]
    rules.append(literal("0.0.0.0", DANGER, not_before=name + ".", not_after=DIGITS))
    return rules


# -- slop, custom, author

def lines(path):
    text = pathlib.Path(path).read_text(encoding="utf-8")
    found = [" ".join(line.split()).replace("’", "'") for line in text.splitlines() if line.strip() and not line.startswith("#")]
    return list(dict.fromkeys(found))


def phrase(text, style):
    """A phrase of plain words, or, if it has other characters, a run of characters."""
    simple = all(c in ALNUM + " '-._" for c in text) and all(w[0] in ALNUM and w[-1] in ALNUM for w in text.split())
    if simple:
        return Word(text, style)
    edge = lambda c: ALNUM if c.isalnum() else ""
    return literal(text, style, not_before=edge(text[0]), not_after=edge(text[-1]), exact=False)


def slop(_):
    return [phrase(text, AI) for text in lines(HERE / "slop.txt")]


CUSTOM = {"underline": lambda _: Style("mark", wave="red"), "block": lambda _: BLOCK, "label": lambda label: Style("mark", wave="red", tag=label)}


LOOKS = {"ink", "line", "hide", "label", "replace", "swap", "leave"}


def look(name, values):
    """A style of a rules file."""
    if set(values) - LOOKS:
        raise ValueError(f"look {name!r}: no {', '.join(sorted(set(values) - LOOKS))}; there are {', '.join(sorted(LOOKS))}")
    ink, line, swap = values.get("ink", ""), values.get("line", ""), values.get("swap", {})
    if ink and ink not in INKS and not re.fullmatch(r"#[0-9a-fA-F]{6}( #[0-9a-fA-F]{6})?", ink):
        raise ValueError(f"look {name!r}: ink is one of {', '.join(INKS)}, or like #0a7d5c")
    if line not in ("", "wave", "under", "over", "strike"):
        raise ValueError(f"look {name!r}: line is wave, under, over or strike")
    if any(len(a) != 1 or len(b) != 1 for a, b in swap.items()):
        raise ValueError(f"look {name!r}: swap goes from one character to one")
    key = re.sub(r"[^A-Za-z0-9]", "", name).lower() or "look"
    wave = (ink or "red") if line == "wave" else ""
    return Style(key, ink=ink or ("red" if values.get("label") or values.get("replace") else "gray"), wave=wave, line="" if wave else line, block=bool(values.get("hide")), tag=values.get("label", ""),
                 box=values.get("replace", ""), replace=bool(values.get("replace")), swap=tuple(swap.items()), leave=bool(values.get("leave")))


def rules_file(path, taken=()):
    """Rules of one's own, as TOML: `[look.NAME]` says how to draw, and each `[[rule]]` what to `match`, a template or a list of
    them (see shapes.py), or `words`, a list. `[kinds]` names sets of characters for the templates."""
    data = tomllib.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    looks, keys = {}, {"end", "safe", *taken}  # glyphs are named after the key, so no two looks may share one
    for name, values in data.get("look", {}).items():
        style = look(name, values)
        while style.key in keys:
            style = replace(style, key=style.key + "x")
        keys.add(style.key)
        looks[name] = style
    out = []
    for rule in data.get("rule", ()):
        if rule.get("look") not in looks or ("match" in rule) == ("words" in rule) or set(rule) - {"match", "words", "look", "case"}:
            raise ValueError(f"a rule needs `match` or `words`, and a `look` that is in the file: {rule}")
        style, exact = looks[rule["look"]], rule.get("case", True)
        if "match" in rule:
            templates = [rule["match"]] if isinstance(rule["match"], str) else rule["match"]
            out += [Match(Shape(text, data.get("kinds"), fold=not exact), style) for text in templates]
        elif style.leave or style.line or style.swap or style.box:
            raise ValueError(f"look {rule['look']!r}: `words` take ink, a wave, hide or a label only; use `match` for the rest")
        else:
            out += [Word(text, style, exact=exact) for text in rule["words"]]
    if not out:
        raise ValueError(f"{path} has no [[rule]] in it")
    return out


def custom(options):
    if getattr(options, "rules", None) and not options.words:
        return rules_file(options.rules)
    if not options.words:
        raise ValueError("--preset custom needs --words, a file with one word or phrase a line, or --rules, a file of rules")
    style = CUSTOM[options.style](options.label)
    seen = dict.fromkeys(text.lower() for text in lines(options.words))
    if not seen:
        raise ValueError(f"{options.words} has no words in it")
    return [phrase(text, style) for text in seen]


def own(options, rules):
    """The rules of `--rules`, to go on top of those of a preset."""
    if not options.rules or options.preset == "custom" and not options.words:
        return []
    return rules_file(options.rules, {r.style.key for r in rules})


def anchors(profile):
    """The phrases that say most about the author: far more frequent than in other people's texts, and not rare."""
    size, others = profile["author_words"], profile["peer_words"] or profile["baseline_words"]
    count = "peer_count" if profile["peer_words"] else "baseline_count"

    def sharpness(p):
        lift = (p["author_count"] / size) / ((p[count] + .5) / others)
        return min(lift, 40) * p["author_count"] ** .5
    return [p["phrase"] for p in sorted(profile["green"], key=lambda p: (-sharpness(p), p["phrase"]))[:ANCHORS]]


def author(options):
    profile = json.loads((pathlib.Path(options.out) / "voice_profile.json").read_text(encoding="utf-8"))
    return [phrase(p["phrase"], AI) for p in profile["red"]] + [phrase(p, ANCHOR) for p in profile["anchors"]]


KEY = "a1B2c3D4e5F6g7H8i9J0k1L2"  # invented
PRESETS = {p.name: p for p in (
    Preset("secrets", STANDALONE, "Secrets", "Blocks out API keys on screen, for screen sharing and recordings.", secrets, options=OWN, examples=(
        *((f"{p}{KEY}", [("block", KEY)]) for p in ("ghp_", "gho_", "github_pat_", "sk-ant-", "sk-proj-", "sk-", "xoxb-")),
        (f'KEY="ghp_{KEY}"', [("block", KEY)]), (f"sk-ant-api03-{KEY}-{KEY}_x", [("block", f"api03-{KEY}-{KEY}_x")]), ("github_pat_" + KEY * 4, [("block", KEY * 4)]),
        ("AKIAABCDEFGHIJKLMNOP", [("block", "ABCDEFGHIJKLMNOP")]), ("AKIAABCDEFGHIJKLMNOPQ", []), ("AKIAABCDEFGHIJKLMNO", []),
        ("AWS_SECRET_ACCESS_KEY=wJalr/K7MDENG+bPxRfiCYEXAMPLEKEY=", [("block", "wJalr/K7MDENG+bPxRfiCYEXAMPLEKEY=")]),
        ("ghp_short", []), ("sk-learn", []), ("risk-assessment-for-the-whole-company", []), (f"task-{KEY}", []), ("sk-toggleable__content-arrow", []), ("not a secret", []))),
    Preset("logs", STANDALONE, "Logs", "Colours levels, status codes and timestamps in plain logs.", logs, options=OWN, examples=(
        ("2026-12-26T08:02:18.234Z ERROR x", [("dim", "2026-12-26T08:02:18.234Z"), ("error", "ERROR")]), ("I1226 08:02:18.234159 x", [("dim", "08:02:18.234159")]),
        ("2026-12-26 08:02:18+01:00 [WARN] slow", [("dim", "2026-12-26"), ("dim", "08:02:18+01:00"), ("warn", "WARN")]),
        ('"GET / HTTP/1.1" 200 OK', [("ok", "200 OK")]), ("level=ERROR status=500", [("error", "ERROR"), ("error", "500")]),
        ("OOMKilled, ECONNREFUSED: 503", [("error", "OOMKilled"), ("error", "ECONNREFUSED"), ("error", "503")]), ("Timeout after 429", [("warn", "Timeout"), ("warn", "429")]),
        ("ERRORS ERROR_CODE 5000 500ms 10.0.0.500 INFORMATION timeouts PASSED 200", []), ("1.2.3-4 12:30 2026-12", []))),
    Preset("trojan", STANDALONE, "Trojan", "Shows invisible characters, letters that pose as others, and risky calls.", trojan, options=OWN, examples=(
        *((f"a{char}b", [(name.lower(), char)]) for char, name in INVISIBLE.items()),
        *((f"{char} x", [("cyr", char)]) for char in LOOKALIKES), ("pаypal", [("cyr", "а")]),
        ("привет, как дела", []), ("Москва", []), ("eval(x)", [("danger", "eval(")]), (" = eval(", [("danger", "eval(")]), ("model.eval() medieval( evaluate(", []),
        ("chmod 777 x", [("danger", "chmod 777")]), ("chmod -R 777 /", [("danger", "chmod -R 777")]), ("chmod 7770 chmod 755", []),
        ("<p dangerouslySetInnerHTML={x}>", [("danger", "dangerouslySetInnerHTML")]), ("get(u, verify=False)", [("danger", "verify=False")]), ("verify=Falsey", []),
        ("0.0.0.0:80 0.0.0.0/0", [("danger", "0.0.0.0"), ("danger", "0.0.0.0")]), ("10.0.0.0 0.0.0.01", []))),
    Preset("slop", STANDALONE, "Slop", "Labels the phrases that chatbots lean on.", slop, options=OWN, examples=(
        ("We delve into it", [("ai", "delve into")]), ("a TESTAMENT TO x", [("ai", "a TESTAMENT TO")]), ("delved pre-delve journeyman", []))),
    Preset("custom", STANDALONE, "Custom", "Marks the words in a file of your own.", custom, options=("words", "rules", "style", "label", "name")),
    Preset("author", VOICE, "", "Marks AI phrasing and tints an author's own phrases; comes with a meter and a skill.", author,
           options=("corpus", "name", "peers", "imitation", "rules")),
)}
