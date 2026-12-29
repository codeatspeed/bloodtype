"""Secrets: covers what looks like a key, by how it begins, by the name it is given, and by where it stands.

    ghp_a1B2..                     a prefix from secrets.txt, and enough characters after it
    api_key = "9f8e7d.."           a name that says so, and a value
    postgres://ada:hunter2@host    a password in an address
    MIIEvQIBADANBgkqhkiG9w0..      a long line of base64, as private keys are

All of these are rare in a text, and so is where they are looked for. The character before a secret, the `_` of `ghp_` or the `=` after a name, is
swapped for a twin, if all that stands before and after it fits. Then one rule covers what follows a twin, for as long as the characters allow.
"""
import pathlib
import string
from dataclasses import dataclass, replace

LETTERS, DIGITS = string.ascii_letters, string.digits
ALNUM = LETTERS + DIGITS
TOKEN = ALNUM + "_-"
VISIBLE = "".join(chr(c) for c in range(33, 127))
WITHIN = 28   # a digit this near the start tells a key from a word
FAR = 24      # as many characters as a prefix is checked for


@dataclass(frozen=True)
class Prefix:
    text: str
    least: int
    chars: str   # what may follow
    more: str = ""  # characters beside letters, digits, `_` and `-` that go on being covered
    digit: bool = False  # there has to be a digit near the start
    exact: bool = False  # no more than `least` characters may follow


def prefixes():
    """The list, and some that it does not have, or has with too long a beginning."""
    out = {}
    for line in (pathlib.Path(__file__).with_name("secrets.txt")).read_text(encoding="utf-8").splitlines():
        if line[0] in "#=":
            continue
        text, least, kind, more, _ = line.split("\t")
        more = "" if more == "-none-" else more
        chars = (string.hexdigits if kind == "hex" else ALNUM) + more
        # A short or plain beginning is a word as well: `key_`, `sk-`, `pat`. It takes all the characters, and a digit among them.
        plain = len(text) < 6 or text[-1].isalnum()
        wordy = ("-" in more or "_" in more or int(least) < 30) and int(least) < 60  # what follows could be a name in code
        out[text] = Prefix(text, min(int(least), FAR if plain else 16), chars, "".join(c for c in more if c not in "_-"), digit=wordy)
    def add(texts, least, chars=TOKEN, more="", digit=False):
        out.update((t, Prefix(t, least, chars, more, digit)) for t in texts)
    add(("ghp_", "gho_", "ghu_", "ghs_", "ghr_", "github_pat_"), 12)
    add(("sk-ant-", "sk-proj-", "sk-svcacct-", "sk-admin-", *(f"xox{c}-" for c in "abceoprs"), "xoxe.xoxp-", "xoxe.xoxb-", "xapp-"), 8, digit=True)
    add(("sk-",), 20, ALNUM)  # it begins ordinary names too, but a key has no hyphen for a while
    add(("sk_live_", "sk_test_", "rk_live_", "rk_test_", "sk_prod_", "rk_prod_", "whsec_"), 10, ALNUM + "+/=", "+/=")
    out.update((t, Prefix(t, 16, string.ascii_uppercase + DIGITS, exact=True)) for t in ("AKIA", "ASIA", "ABIA", "ACCA"))
    add(("eyJ",), 17, TOKEN, ".+/=")
    add(("hvs.", "hvb.", "hvr."), 20)
    add(("hooks.slack.com/services/", "hooks.slack.com/workflows/", "hooks.slack.com/triggers/"), 16, TOKEN + "/", "/")
    add(("discord.com/api/webhooks/", "discordapp.com/api/webhooks/"), 16, TOKEN + "/", "/")
    add(("webhook.office.com/webhookb2/",), 16, TOKEN + "/@", "/@")
    add(("SharedAccessKey=", "AccountKey=", "SharedAccessSignature=", "&sig=", "?sig="), 16, ALNUM + "+/=%", "+/=%")
    add(("Authorization: Basic ", "authorization: Basic ", "Authorization: Bearer ", "authorization: Bearer "), 8, TOKEN + "+/=.", "+/=.")
    add((f"{a}uthorization: {b}oken " for a in "Aa" for b in ("T", "t", "Api-T", "API-T")), 12, TOKEN + "+/=.", "+/=.", digit=True)
    add(("s.", "p."), 24, ALNUM, digit=True)
    add(("sq0csp-", "sq0idp-", "GOCSPX-", "ya29.", "cfut_", "cfat_", "cfk_", "ApiKey-v1 ", "FlyV1 "), 16, TOKEN + ",+/=.", ",+/=.")
    add(("xoxd-",), 16, TOKEN + "+/=%", "+/=%\\")
    add(("Bearer ", "bearer ", "Basic ", "basic "), 16, TOKEN + "+/=.", "+/=.", digit=True)
    longer = lambda p: "".join(dict.fromkeys(p.more + "".join(q.more for q in out.values() if q.text != p.text and q.text.startswith(p.text) and len(p.text) > 3)))
    return sorted((replace(p, more=longer(p)) for p in out.values()), key=lambda p: (-len(p.text), p.text))


def services():
    """Names of services that give out keys with no beginning of their own."""
    return [line[1:] for line in pathlib.Path(__file__).with_name("secrets.txt").read_text(encoding="utf-8").splitlines() if line.startswith("=")]


# What stands inside a key and nowhere else: covered from there on, wherever it is.
INSIDE = (*(Prefix(f"{d}:A", 33, TOKEN) for d in DIGITS), *(Prefix(f"{d}|", 27, TOKEN) for d in DIGITS), Prefix("T3BlbkFJ", 16, TOKEN), Prefix(".atlasv1.", 20, TOKEN + "=", "="), Prefix("8Q~", 20, TOKEN + ".~", ".~"), Prefix("7Q~", 20, TOKEN + ".~", ".~"))
KEYS = ("api", "access", "secret", "private", "_auth", "auth", "account", "encryption", "signing", "master", "license", "client", "app", "admin", "service", "shared", "storage", "subscription", "integration", "consumer", "session", "project", "write", "read", "live", "server")
NAMES = tuple(dict.fromkeys(["token", "secret", "tokens", "secrets", "apikey", "credential", "credentials", "appkey", "authkey", "secretkey", "accesskey", "privatekey", "secretstring", "bearer", "authorization", "jwt", "_pat", "_key", "-key", "webhook", "private", "_auth", *(f"{k}{s}key" for k in KEYS for s in " ")]))
PASSWORDS = ("password", "passwd", "passphrase", "pwd", "passcode", "_pass", "-pass", "_pw", "-pw", ".pw", "psw")


class Keys:
    """The rule for all of this. `style` is how to draw it."""

    def __init__(self, style):
        self.style = style


def compile(c, rule):
    """Adds the lookups to a Compiler, `c`."""
    from fontTools.pens.ttGlyphPen import TTGlyphPen
    have = {chr(u): g for u, g in c.cmap.items() if 32 <= u < 127}
    named, classes = {}, []

    def names(chars):
        key = frozenset(chars)
        if key not in named:
            named[key] = f"@K{len(named)}"
            classes.append(f"{named[key]} = {c.group(dict.fromkeys(have[x] for x in sorted(key)))};")
        return named[key]
    empty = lambda name: c.add(name, TTGlyphPen(None).glyph(), 0)
    fold = lambda text: [names({x.lower(), x.upper()} | ({"_", "-", " "} if x == " " else set())) for x in text]
    exact = lambda text: [names(x) for x in text]
    cut = lambda lines: [part for i, line in enumerate(lines) for part in (["subtable;"] if i and i % 150 == 0 else []) + [line]]
    at = len(c.fea)

    # What a secret goes on over. For each, twins of the characters that may stand before it, and a glyph for what is covered so far.
    runs, twins, wait, checks = {}, {}, {}, {}

    def twin(more, char, digit=""):
        """The lookup that marks `char` as the last one before a secret. With `digit`, the characters among which there has to be a
        digit, it only waits for that check."""
        k = runs.setdefault(more, len(runs))
        twins.setdefault((k, have[char]), empty(f"bt.key{k}.{have[char]}"))
        if not digit:
            return f"KEY_T{k}"
        j = checks.setdefault("".join(sorted(set(digit))), len(checks))
        wait.setdefault((j, k, have[char]), empty(f"bt.wait{j}.{k}.{have[char]}"))
        return f"KEY_W{j}_{k}"

    letters = {}  # the last letters of names, once they are marked
    loose = lambda chars: c.group([names(chars), *(g for (_, x), g in letters.items() if x in chars)])

    def check(step):
        """One rule for each place where the first digit may be. What has none goes back."""
        lines = []
        for chars, j in checks.items():
            mine = {w: twins[k, g] for (n, k, g), w in wait.items() if n == j}
            c.lookup(f"KEY_FOUND{step}{j}", [f"sub {c.group(mine)} by {c.group(mine.values())};"], top=False)
            lines += [f"sub {c.group(mine)}' lookup KEY_FOUND{step}{j} {' '.join([loose(chars)] * i)} {names(DIGITS)};" for i in range(WITHIN)]
        c.lookup(f"KEY_DIGIT{step}", cut(lines))
        c.lookup(f"KEY_NONE{step}", [f"sub {c.group(wait.values())} by {c.group(g for _, _, g in wait)};"])

    # HarfBuzz tries the rules of a step in order, at each character, and stops at the first that fits. So each step begins with rules that
    # do nothing, and fit almost everywhere: they are what keeps a page of plain text fast.
    c.glue("KEY_GLUE", ([have[x] for x in TOKEN + "\"'`=: "], [have[x] for x in TOKEN]))

    # 1. By the way it begins.
    after = "".join(sorted({x for p in (*INSIDE, *prefixes()) for x in p.chars}))
    other = "".join(x for x in " " + VISIBLE if x not in after)
    lines = [f"ignore sub {names(' ' + VISIBLE)}' {' '.join([names(after)] * n)} {names(other)};" for n in range(8)]
    for p, inside in [*((p, True) for p in INSIDE), *((p, False) for p in prefixes())]:
        before, last = " ".join(exact(p.text[:-1])), names(p.text[-1])
        if not inside and p.text[0].isalnum():
            lines.append(f"ignore sub {names(TOKEN)} {before} {last}';")
        if p.exact:
            lines.append(f"ignore sub {before} {last}' {' '.join([names(p.chars)] * p.least)} {names(ALNUM)};")
        lines.append(f"sub {before} {last}' lookup {twin(p.more, p.text[-1], p.chars if p.digit else '')} {' '.join([names(p.chars)] * p.least)};")
    c.lookup("KEY_PREFIX", cut(lines))
    check("A")

    # 2. By its name. First the sign after the name, `=` or `:`, then all up to the value. The less a name says, the more a value has to look like a key.
    signs, quotes = "=:>?", "\"'`"
    known = {"P": PASSWORDS, "K": NAMES, "S": ("key", "login", *services())}
    gap, close = names(" "), names(quotes + "]")
    signed = [(f"bt.sign{kind}.{have[s]}", s) for kind in "PKSU" for s in signs + " ,"]
    for kind in "PKSU":
        c.lookup(f"KEY_SIGN{kind}", [f"sub {c.group(have[s] for s in signs + ' ,')} by {c.group(empty(f'bt.sign{kind}.{have[s]}') for s in signs + ' ,')};"], top=False)
    # Fewer rules: a first step marks the last letter of a name, a second goes on to the sign.
    ends = {}
    for kind, words in known.items():
        for word in words:
            ends.setdefault(word[-1], []).append((kind, word))
    letters |= {(kind, x): empty(f"bt.name{kind}.{have[x]}") for last, found in ends.items() for kind, _ in found for x in dict.fromkeys((last, last.upper()))}
    for kind in known:
        mine = {have[x]: g for (k, x), g in letters.items() if k == kind}
        c.lookup(f"KEY_END{kind}", [f"sub {c.group(mine)} by {c.group(mine.values())};"], top=False)
    beyond = c.group(have[x] for x in signs + quotes + "] ")
    c.lookup("KEY_WORD", cut([f"ignore sub {names(ALNUM + '_-')}' {names(ALNUM + '_-')};"] + [f"sub {' '.join(fold(word)[:-1])} {fold(word)[-1]}' lookup KEY_END{kind} {beyond};"
                              for last, found in ends.items() for kind, word in sorted(found, key=lambda f: ("PKS".index(f[0]), -len(f[1])))]))
    lines = [f"ignore sub {names(ALNUM + '_-.,;:/')} {names(signs + ' ,')}';"]
    for kind in known:
        name = c.group(g for (k, _), g in letters.items() if k == kind)
        lines += [f"sub {name} {closing} {space} {names(signs)}' lookup KEY_SIGN{kind};" for closing in ("", close, f"{close} {close}") for space in ("", gap, f"{gap} {gap}")]
        lines.append(f"sub {name} {gap}' lookup KEY_SIGNS {names(quotes)};")  # set api-key "abc"
        lines.append(f"sub {name} {names(quotes)} {names(',')}' lookup KEY_SIGN{kind};")  # get("token", "abc")
    # `--token abc`
    option = " ".join([names("-")] * 2)
    for n in range(0, 20):
        for kind in known:
            name = c.group(g for (k, _), g in letters.items() if k == kind)
            lines.append(f"sub {option} {' '.join([names(ALNUM + '_-')] * n)} {name} {gap}' lookup KEY_SIGN{'P' if kind == 'P' else 'S'};")
    c.lookup("KEY_NAME", cut(lines))

    quoted = "".join(x for x in VISIBLE if x not in quotes)
    bare = "".join(x for x in VISIBLE if x not in quotes + "()[]{}<>,;$&|\\")
    word, solid = "".join(x for x in bare if x not in ".:@"), ALNUM + "+/=_-"
    lines = []
    for kind in known:
        sign = c.group(f"bt.sign{kind}.{have[s]}" for s in signs + " ,")
        for second in (0, 1, 2, 3):  # `:=`, `=>`, `:::=`
            for spaces in range(3):
                for quote in (True, False):
                    parts = [(sign, "")] + [(names("=:>"), "=:>")] * second + [(gap, " ")] * spaces + ([(names(quotes), quotes)] if quote else [])
                    after, least, digit = (solid, 20, True) if kind == "S" else (quoted + " ", 6, False) if quote and kind == "P" else (quoted, 12, True) if quote else (bare, 6, True) if kind == "P" else (word, 12, True)
                    first = "".join(x for x in (quoted if quote else bare) if x not in "$<{%")  # `${..}` and `<your key>` stand for a value
                    more = quoted + (" " if kind == "P" else "") if quote else bare
                    for s in (parts[-1][1] or signs + " ,"):
                        mark = twin(more, s, after if digit else "")
                    line = "".join(f"{glyphs}'" + (f" lookup {mark} " if i == len(parts) - 1 else " ") for i, (glyphs, _) in enumerate(parts))
                    lines.append(f"sub {line}{names(set(first) & set(after))} {' '.join([loose(after)] * (least - 1))};")
    c.lookup("KEY_VALUE", cut(lines))
    check("B")

    # 3. A password in an address, or after `curl -u`: from the `:` after the name of the user. First that, then what follows up to the `@`.
    user, word = "".join(x for x in VISIBLE if x not in quotes + ":/@"), "".join(x for x in VISIBLE if x not in quotes + "/@")
    whom = [" ".join([names(user)] * n) for n in range(0, 25)]
    slashes = " ".join(exact("://"))
    lines = [f"sub {slashes} {who} {names(':')}' lookup KEY_SIGNU {names(word)};" for who in whom]
    mail = [" ".join([names(user + "@")] * n) for n in range(0, 25)]
    lines += [f"sub {' '.join(exact(flag))} {quote} {who} {names(':')}' lookup {twin(quoted, ':')} {names(word)};" for flag in (" -u ", "-user ", "-user  ") for quote in ("", names(quotes)) for who in mail]
    c.lookup("KEY_USER", cut(lines))
    c.lookup("KEY_ADDRESS", [f"sub bt.signU.{have[':']}' lookup {twin(word, ':')} {' '.join([names(word)] * n)} {names('@')};" for n in range(3, 60)])

    # 4. Cover: what follows a twin, and what follows that.
    covered, marks, rules, starts = [], [], [], []
    marked = {}  # twins that stand inside a secret, and what they stand for
    for t, char in [*((t, g) for (_, g), t in twins.items()), *((s, have[x]) for s, x in signed), *((g, have[x]) for (_, x), g in letters.items())]:
        marked.setdefault(char, []).append(t)
    for more, k in sorted(runs.items(), key=lambda run: len(run[0])):
        over = set(more) if len(more) > 20 else set(TOKEN + more)
        mine = {g: t for (n, g), t in twins.items() if n == k}
        also = {s: mine[have[char]] for s, char in signed if have[char] in mine}
        c.lookup(f"KEY_T{k}", [f"sub {c.group([*mine, *also])} by {c.group([*mine.values(), *also.values()])};"], top=False)
        marks.append(c.fea.pop())
        for j in checks.values():
            late = {g: w for (n, m, g), w in wait.items() if (n, m) == (j, k)}
            signs_late = {s: late[have[char]] for s, char in signed if have[char] in late}
            if late:
                c.lookup(f"KEY_W{j}_{k}", [f"sub {c.group([*late, *signs_late])} by {c.group([*late.values(), *signs_late.values()])};"], top=False)
                marks.append(c.fea.pop())
        hot = empty(f"bt.covered{k}")
        inside = c.group([*(x for g in dict.fromkeys(have[x] for x in sorted(over)) for x in (g, *marked.get(g, ()))), *covered])
        covered.append(hot)
        c.lookup(f"KEY_HOT{k}", [f"sub {inside} by {hot};"], top=False)
        starts += [*mine.values(), hot]
        rules.insert(0, f"sub {c.group([*mine.values(), hot])} {inside}' lookup KEY_HOT{k};")  # what goes on over the most characters is tried first
    calm = c.group(g for g in dict.fromkeys(c.cmap.values()) if g not in starts)
    c.lookup("KEY_COVER", [f"ignore sub {calm} {c.group(dict.fromkeys([*have.values(), *(t for found in marked.values() for t in found), *covered]))}';", *rules])
    # 5. A line of a private key. Three looks at its first character: is it long enough, has it a digit, a letter that is not hex and a capital?
    base = ALNUM + "+/"
    steps = [have[x] for x in base]
    stage = lambda n: {g: empty(f"bt.line{n}.{g}") for g in steps}
    a, b, d = stage(0), stage(1), stage(2)
    for name, x, y in (("0", {g: g for g in steps}, a), ("1", a, b), ("2", b, d)):
        c.lookup(f"KEY_LINE_{name}", [f"sub {c.group(x.values())} by {c.group(y.values())};"], top=False)
    c.lookup("KEY_LINE", [f"ignore sub {names(base + '=_-.:~')} {names(base)}';", f"sub {names(base)}' lookup KEY_LINE_0 {' '.join([names(base)] * 59)};",
                          *(f"sub {names(base)}' lookup KEY_LINE_0 {' '.join([names(base)] * n)} {names('=')};" for n in range(58, 18, -1))])  # the last line is shorter, and most end in `=`
    c.lookup("KEY_LINE_DIGIT", [f"sub {c.group(a.values())}' lookup KEY_LINE_1 {' '.join([names(base)] * n)} {names(DIGITS)};" for n in range(0, 40)])
    c.lookup("KEY_LINE_LETTER", [f"sub {c.group(b.values())}' lookup KEY_LINE_2 {' '.join([names(base)] * n)} {names('GHIJKLMNOPQRSTUVWXYZ')};" for n in range(0, 40)])
    lines = empty("bt.coveredline")
    covered.append(lines)
    c.lookup("KEY_HOTLINE", [f"sub {names(base + '=')} by {lines};"], top=False)
    c.lookup("KEY_COVERLINE", [f"sub {c.group([*d.values(), lines])} {names(base + '=')}' lookup KEY_HOTLINE;"])
    block = c.drawn(have["0"], rule.style)
    back = {t: g for (_, g), t in twins.items()} | {s: have[char] for s, char in signed} | {t: g for x in (a, b) for g, t in x.items()} | {g: have[x] for (_, x), g in letters.items()} | {t: block for t in d.values()} | {h: block for h in covered}
    c.lookup("KEY_DONE", [f"sub {c.group(back)} by {c.group(back.values())};"])
    c.fea.insert(at, "\n".join(classes + marks) + "\n")
