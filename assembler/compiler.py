"""Puts rules into a font: which characters to look for, and how to redraw them.

This file knows nothing of presets. It takes `Word`, `Pattern` and `Symbol` rules and the `Style` of each, draws
the glyphs, writes the rules as OpenType substitutions, and sets them before those the font already has, so its
own ligatures keep working.
"""
import re
from dataclasses import dataclass

from fontTools.colorLib.builder import buildCOLR, buildCPAL
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables import otTables
from fontTools.varLib import instancer

import keys
from shapes import WORD

ALNUM = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
DIGITS = "0123456789"
ACCENTED = "".join(chr(c) for c in range(0xC0, 0x100) if c not in (0xD7, 0xF7))
SAME = {" ": " \u00a0", "'": "'’", "-": "-‑"}  # characters that count as one in a word list
JOINT = "'’-‑._"  # between two letters these make one word: `game-changer`, `e.g`, `ERROR_CODE`

# Colours as (red, green, blue). Many editors only ever use the first palette, so its colours have to be
# readable on white and on black. An app that asks for the dark palette gets brighter ones.
INKS = {"red": ((.88, .20, .22), (1, .42, .42)), "amber": ((.76, .46, .02), (.95, .69, .25)), "green": ((.13, .58, .38), (.30, .78, .53)),
        "teal": ((.12, .55, .56), (.38, .76, .76)), "gray": ((.50, .50, .50), (.58, .58, .58)), "white": ((1, 1, 1), (.08, .08, .08))}
TEXT = 0xFFFF
RULES_IN_SUBTABLE = 150  # a subtable has 16-bit offsets


@dataclass(frozen=True)
class Style:
    """How a match is drawn. `ink` recolours the letters, `wave` underlines them, `block` hides each one, `tag` adds a
    small raised label after the match, and `box` adds a solid one, or replaces the match with it if `replace` is set."""
    key: str
    ink: str = ""
    wave: str = ""
    block: bool = False
    tag: str = ""
    box: str = ""
    replace: bool = False
    line: str = ""      # `under`, `over` or `strike`, in the colour of `ink`
    swap: tuple = ()    # pairs of characters: what to draw in place of which
    leave: bool = False  # draws nothing, and keeps later rules away


@dataclass(frozen=True)
class Word:
    """A word or phrase, matched as whole words, in any mix of cases unless `exact`."""
    text: str
    style: Style
    exact: bool = False


@dataclass(frozen=True)
class Pattern:
    """A run of characters. `body` is a list of the characters allowed at each place. It has to follow `lead`, which is
    not redrawn, and come before `ahead`. The style then runs on over the characters in `then`."""
    body: tuple
    style: Style
    lead: tuple = ()
    ahead: tuple = ()
    then: str = ""
    not_before: str = ""
    not_after: str = ""


@dataclass(frozen=True)
class Symbol:
    """A single character. With `unless_near`, it is left alone in a word that has any of those characters."""
    char: str
    style: Style
    unless_near: str = ""


@dataclass(frozen=True)
class Match:
    """A template; see shapes.py. Rules run in order, and what one has marked is not marked again."""
    shape: object
    style: Style


def literal(text, style, not_before="", not_after="", exact=True):
    either = lambda c: c if exact else "".join(dict.fromkeys(c.lower() + c.upper()))
    return Pattern(tuple(SAME.get(c, either(c)) for c in text), style, not_before=not_before, not_after=not_after)


class Compiler:
    def __init__(self, font):
        if "glyf" not in font:
            raise ValueError("this font has no TrueType outlines; use the .ttf version")
        if "COLR" in font:
            raise ValueError("this font already has colours, or was patched before; start from the original")
        if "fvar" in font:
            font = instancer.instantiateVariableFont(font, {a.axisTag: a.defaultValue for a in font["fvar"].axes})
        for tag in ("DSIG", "hdmx", "LTSH", "VDMX"):  # a signature and per-glyph tables that new glyphs would break
            if tag in font:
                del font[tag]
        self.font, self.em = font, font["head"].unitsPerEm
        font["post"].formatType = 2.0  # the linter reads glyph names
        self.order, self.glyf, self.hmtx = list(font.getGlyphOrder()), font["glyf"], font["hmtx"]
        self.cmap = font.getBestCmap()
        self.letters = font.getGlyphSet()
        self.fixed = self.width("i") == self.width("m")
        self.layers, self.inks, self.fea, self.top, self.labels = {}, [], [], [], {}

    # -- drawing

    def width(self, char):
        return self.hmtx[self.cmap[ord(char)]][0]

    def add(self, name, glyph, width):
        if name not in self.hmtx.metrics:
            self.order.append(name)
        self.glyf[name] = glyph
        glyph.recalcBounds(self.glyf)
        self.hmtx[name] = (width, getattr(glyph, "xMin", 0) or 0)
        return name

    def ink(self, name):
        if name not in self.inks:
            self.inks.append(name)
        return self.inks.index(name)

    def colours(self, name):
        """A colour by name, or as `#0a7d5c`, or as `#0a7d5c #5fd3b0`: on a light page, and on a dark one."""
        if name in INKS:
            return INKS[name]
        parts = [tuple(int(part[i:i + 2], 16) / 255 for i in (1, 3, 5)) for part in name.split()]
        return parts[0], parts[-1]

    def rule(self, width, where):
        name = f"bt.{where}.{width}"
        if name not in self.hmtx.metrics:
            y = {"under": -.14, "over": .92, "strike": .25}[where] * self.em
            self.add(name, self.rectangle(0, round(y), width, round(y + .06 * self.em)), width)
        return name

    def composite(self, *parts):
        pen = TTGlyphPen(self.hmtx.metrics)
        for part in parts:
            pen.addComponent(part, (1, 0, 0, 1, 0, 0))
        return pen.glyph()

    def rectangle(self, x0, y0, x1, y1, hole=0):
        pen = TTGlyphPen(None)
        corners = [(x0, y0), (x0, y1), (x1, y1), (x1, y0)]
        inner = [(x0 + hole, y0 + hole), (x1 - hole, y0 + hole), (x1 - hole, y1 - hole), (x0 + hole, y1 - hole)]
        for points in (corners, inner) if hole else (corners,):
            pen.moveTo(points[0])
            for point in points[1:]:
                pen.lineTo(point)
            pen.closePath()
        return pen.glyph()

    def wave(self, width):
        """A squiggle with a whole number of waves, so that it joins the next letter's."""
        name = f"bt.wave.{width}"
        if name in self.hmtx.metrics:
            return name
        y, height, stroke, length = (round(v * self.em / 1000) for v in (-178, 38, 64, 190))
        halves = 2 * max(1, round(width / length))
        xs = [round(width * i / halves) for i in range(halves + 1)]
        crest = [(round((a + b) / 2), y + (2 * height if i % 2 == 0 else -2 * height)) for i, (a, b) in enumerate(zip(xs, xs[1:]))]
        up, down = stroke - stroke // 2, stroke // 2
        pen = TTGlyphPen(None)
        pen.moveTo((xs[0], y - down))
        pen.lineTo((xs[0], y + up))
        for (cx, cy), x in zip(crest, xs[1:]):
            pen.qCurveTo((cx, cy + up), (x, y + up))
        pen.lineTo((xs[-1], y - down))
        for (cx, cy), x in zip(reversed(crest), reversed(xs[:-1])):
            pen.qCurveTo((cx, cy - down), (x, y - down))
        pen.closePath()
        return self.add(name, pen.glyph(), width)

    def lettering(self, name, text, scale, x, y):
        """`text` in the font's own letters, scaled. Returns the glyph and where it ends."""
        pen = TTGlyphPen(None)
        for char in text:
            glyph = self.cmap[ord(char)]
            recording = DecomposingRecordingPen(self.letters)
            self.letters[glyph].draw(recording)
            recording.replay(TransformPen(pen, (scale, 0, 0, scale, x, y)))
            x += self.hmtx[glyph][0] * scale
        return self.add(name, pen.glyph(), round(x)), round(x)

    def tag(self, style):
        """A raised label. In a fixed-width font it takes no room, so columns stay aligned."""
        em = self.em
        ink, end = self.lettering(f"bt.tag.{style.key}.ink", style.tag, .5, .03 * em, .42 * em)
        name = self.add(f"bt.tag.{style.key}", self.composite(ink), 0 if self.fixed else round(end + .03 * em))
        self.layers[name] = [(ink, self.ink(style.wave or style.ink))]
        return name

    def box(self, style):
        """A solid label. In a fixed-width font it takes a whole number of columns."""
        em, scale, pad = self.em, .56, .07 * self.em
        text = sum(self.width(c) for c in style.box) * scale
        width = text + 2 * pad + .06 * em
        if self.fixed:
            column = self.width("m")
            width = -(-width // column) * column
        left, right, low = (width - text) / 2 - pad, (width + text) / 2 + pad, -.06 * em
        high = low + .72 * em
        words, _ = self.lettering(f"bt.box.{style.key}.text", style.box, scale, (width - text) / 2, .10 * em)
        fill = self.add(f"bt.box.{style.key}.fill", self.rectangle(*map(round, (left, low, right, high))), round(width))
        frame = self.add(f"bt.box.{style.key}.frame", self.rectangle(*map(round, (left, low, right, high)), hole=round(.03 * em)), round(width))
        name = self.add(f"bt.box.{style.key}", self.composite(words, frame), round(width))  # what an app without colour shows
        self.layers[name] = [(fill, self.ink(style.ink)), (words, self.ink("white"))]
        return name

    def drawn(self, glyph, style):
        """The glyph a match turns `glyph` into."""
        if style.block:
            width = self.width("0")
            name = "bt.block"
            if name not in self.hmtx.metrics:
                over, hhea = self.em // 30, self.font["hhea"]
                self.add(name, self.rectangle(-over, round(hhea.descent * .55), width + over, round(hhea.ascent * .86)), width)
            return name
        name = f"{glyph}.bt.{style.key}"
        if name not in self.hmtx.metrics:
            width = self.hmtx[glyph][0]
            swaps = {self.cmap.get(ord(a)): self.cmap.get(ord(b)) for a, b in style.swap}
            if style.leave:
                return self.add(name, self.composite(glyph), width)
            if style.line or swaps:
                shown = swaps.get(glyph) or glyph
                line = [self.rule(self.hmtx[shown][0], style.line)] if style.line else []
                self.add(name, self.composite(shown, *line), self.hmtx[shown][0])
                self.layers[name] = [*((part, self.ink(style.ink or "red")) for part in line), (shown, self.ink(style.ink) if style.ink and not line else TEXT)]
            elif style.wave:
                wave = self.wave(width)
                self.add(name, self.composite(glyph, wave), width)
                self.layers[name] = [(wave, self.ink(style.wave)), (glyph, TEXT)]
            else:
                self.add(name, self.composite(glyph), width)
                self.layers[name] = [(glyph, self.ink(style.ink))]
        return name

    # -- rules

    def glyphs(self, chars, optional=False):
        found = [self.cmap.get(ord(c)) for c in chars]
        if not optional and not any(found):
            raise ValueError(f"the font has no {chars!r}")
        return list(dict.fromkeys(g for g in found if g))

    def group(self, glyphs):
        return "[" + " ".join(glyphs) + "]"

    def lookup(self, name, lines, top=True):
        self.fea.append(f"lookup {name} useExtension {{\n" + "\n".join(f"    {line}" for line in lines) + f"\n}} {name};\n")
        if top:
            self.top.append(name)

    def glue(self, name, *pairs):
        """Browsers keep the glyphs of a line while one types at its end, and shape only what is new, from the last place that
        HarfBuzz calls safe to break. A half-typed match looks safe, so its end would stay unmarked. These rules do nothing, but
        HarfBuzz takes no place where a rule applied for safe."""
        self.lookup(name, [f"ignore sub {self.group(a)} {self.group(b)}';" for a, b in pairs])

    def paint(self, name, style, glyphs, twins=()):
        """A lookup that redraws any of `glyphs`. `twins` are pairs of a glyph and the one it stands for."""
        pairs = dict([(g, self.drawn(g, style)) for g in glyphs] + [(twin, self.drawn(g, style)) for twin, g in twins])
        self.lookup(name, [f"sub {self.group(pairs)} by {self.group(pairs.values())};"], top=False)
        return list(dict.fromkeys(pairs.values()))

    def label(self, name, style, painted):
        """Adds the label once, after the last glyph of a match."""
        after = self.tag(style) if style.tag else self.box(style)
        self.lookup(f"{name}_ADD", [f"sub {g} by {g} {after};" for g in painted], top=False)
        painted = self.group(painted)
        self.lookup(f"{name}_LABEL", [f"ignore sub {painted}' [{painted[1:-1]} {after}];", f"sub {painted}' lookup {name}_ADD;"])

    def words(self, words):
        """Phrases. The last letter of every word is first swapped for a twin, `e.bt.end`. A phrase is then one rule, `d e l v e.bt.end`,
        that cannot match in `delved`, instead of a rule and two guards. The twins no phrase used are swapped back."""
        twin = {}
        for char in ALNUM:
            glyph = self.cmap[ord(char)]
            twin[glyph] = self.add(f"{glyph}.bt.end", self.composite(glyph), self.hmtx[glyph][0])
        plain, ends = self.group(twin), self.group(twin.values())
        self.fea.append(f"@Letter = {plain};\n@End = {ends};\n@Any = [@Letter @End];\n@Word = [@Letter {' '.join(self.glyphs(ACCENTED, True))}];\n"
                        f"@Joint = {self.group(self.glyphs(JOINT, True))};\n")
        letters = [*twin, *self.glyphs(ACCENTED, True)]
        self.glue("GLUE_WORDS", ([*letters, *self.glyphs(JOINT + "".join(SAME.values()), True)], letters), (letters, self.glyphs(JOINT + "".join(SAME.values()), True)))
        styles = list(dict.fromkeys(w.style for w in words))
        extra = self.glyphs("".join(SAME.values()) + "._", True)
        painted = {s: self.paint(f"WORD_{s.key.upper()}", s, [*twin, *extra], [(v, k) for k, v in twin.items()]) for s in styles}
        self.lookup("WORD_END", ["ignore sub @Letter' @Word;", "ignore sub @Letter' @Joint @Word;", f"sub {plain}' by {ends};"])
        rules = ["ignore sub @Word @Any';", "ignore sub @Word @Joint @Any';"]
        # Only phrases with the same first letter compete for a place, and there the longest goes first.
        ordered = sorted(words, key=lambda w: (w.text[0].lower(), -w.text.count(" "), -len(w.text), w.text))
        for i, word in enumerate(ordered):
            if i % RULES_IN_SUBTABLE == 0:
                rules.append("subtable;")
            text = word.text if word.exact else word.text.lower()
            parts = []
            for at, char in enumerate(text):
                found = self.glyphs(SAME.get(char, char if word.exact else char + char.upper()))
                if char.isalnum() and (at + 1 == len(text) or text[at + 1] == " "):
                    found = [twin[g] for g in found]
                parts.append(f"{self.group(found)}' lookup WORD_{word.style.key.upper()}")
            rules.append(f"sub {' '.join(parts)};")
        self.lookup("WORDS", rules)
        self.lookup("CLEAN_UP", [f"sub {ends} by {plain};"])
        for style in styles:
            self.labels.setdefault(style, []).extend(painted[style])

    def patterns(self, patterns):
        """One lookup for each style and `then`: its first rule carries a match on for as long as the characters allow."""
        groups = {}
        for pattern in patterns:
            groups.setdefault((pattern.style, pattern.then), []).append(pattern)
        for i, ((style, then), found) in enumerate(groups.items()):
            chars = "".join(dict.fromkeys("".join("".join(p.body) for p in found) + then))
            paint = f"RUN{i}_{style.key.upper()}"
            painted = self.paint(paint, style, self.glyphs(chars))
            involved = self.glyphs("".join(dict.fromkeys(chars + "".join("".join(p.lead + p.ahead) + p.not_before + p.not_after for p in found))))
            self.glue(f"GLUE{i}", (involved, involved))
            rules = [f"sub {self.group(painted)} {self.group(self.glyphs(then))}' lookup {paint};"] if then else []
            for p in found:
                lead, ahead = (" ".join(self.group(self.glyphs(c)) for c in part) for part in (p.lead, p.ahead))
                body = [self.group(self.glyphs(c)) + "'" for c in p.body]
                if p.not_before:
                    rules.append(f"ignore sub {self.group(self.glyphs(p.not_before))} {lead} {' '.join(body)} {ahead};")
                if p.not_after:
                    rules.append(f"ignore sub {lead} {' '.join(body)} {ahead} {self.group(self.glyphs(p.not_after))};")
                rules.append(f"sub {lead} {' '.join(f'{b} lookup {paint}' for b in body)} {ahead};")
            self.lookup(f"RUNS{i}", rules)
            self.labels.setdefault(style, []).extend(painted)

    def symbols(self, symbols):
        """Characters that are invisible or look like others. Each gets a glyph of its own first, since fonts leave
        invisible ones out, and one the font lacks would be drawn from another font, without a mark."""
        tables = [t for t in self.font["cmap"].tables if t.isUnicode()]
        guarded = {}
        for s in symbols:
            if s.style.replace:
                raw = self.add(f"bt.u{ord(s.char):04X}", TTGlyphPen(None).glyph(), 0)
                for table in tables:
                    table.cmap[ord(s.char)] = raw
                self.cmap[ord(s.char)] = raw
                self.lookup(f"SHOW_{ord(s.char):04X}", [f"sub {raw} by {self.box(s.style)};"])
            else:
                if ord(s.char) not in self.cmap:
                    raise ValueError(f"the font has no {s.char!r}")
                guarded.setdefault((s.style, s.unless_near), []).append(self.cmap[ord(s.char)])
        for i, ((style, near), found) in enumerate(guarded.items()):
            # A word that has a letter of `near` is safe as a whole. The first two lookups spread that from letter to letter, right and then left.
            safe = {g: self.add(f"{g}.bt.safe", self.composite(g), self.hmtx[g][0]) for g in found}
            here, fine = self.group(safe), self.group(safe.values())
            near = " ".join(self.glyphs(near, True))
            if near:
                self.glue(f"SAFE{i}_GLUE", (near.split() + found, near.split() + found))
                self.lookup(f"SAFE{i}_RIGHT", [f"sub [{near} {fine[1:-1]}] {here}' by {fine};"])
                self.lookup(f"SAFE{i}_LEFT", [f"rsub {here}' [{near} {fine[1:-1]}] by {fine};"])
            painted = self.paint(f"LOOK{i}", style, found)
            self.lookup(f"LOOKS{i}", [f"sub {here}' lookup LOOK{i};"])
            if near:
                self.lookup(f"SAFE{i}_BACK", [f"sub {fine} by {here};"])
            if style.tag or style.box:
                self.label(f"LOOK{i}", style, painted)

    def matches(self, rules, step="M"):
        """Templates, in the steps of shapes.py. Each is a rule that sees a whole match."""
        text = {c: g for c, g in ((c, self.cmap.get(ord(c))) for c in map(chr, [*range(0x20, 0x7F), *range(0xA0, 0x100), 0x2019, 0x2013, 0x2014])) if g}
        every, named, styles = list(self.order), {}, dict.fromkeys(r.style for r in rules)
        shown = {}  # what an earlier rule may have turned a glyph into
        for g in self.order:
            if ".bt." in g:
                shown.setdefault(g.partition(".bt.")[0], {})[g] = None
        if "bt.block" in self.hmtx.metrics:
            for c in WORD & text.keys():
                shown.setdefault(text[c], {})["bt.block"] = None

        def names(chars, drawn=False, beside=False):
            """A class of the glyphs of `chars`. With `drawn`, also when they are marked already; with `beside`, all others, and the end."""
            key = frozenset(chars), drawn, beside
            if key not in named:
                named[key] = f"@{step}{len(named)}", list(dict.fromkeys(text[c] for c in sorted(chars) if c in text))
                if not named[key][1]:
                    raise ValueError(f"the font has none of {''.join(sorted(chars))!r}")
            return named[key][0]
        end = self.add("bt.end", TTGlyphPen(None).glyph(), 0)
        gone = self.add("bt.gone", TTGlyphPen(None).glyph(), 0)
        at = len(self.fea)
        # An empty glyph for the end of a line. It goes after words only: what looks at a space and beyond makes all of a line one piece.
        variants = [places for r in rules for places, _, _ in r.shape.variants]
        lasts = {c for places in variants for cs, _ in places for c in cs} - {" "}
        self.lookup(f"{step}_END_ADD", [f"sub {g} by {g} {end};" for g in self.glyphs(sorted(lasts), True)], top=False)
        self.lookup(f"{step}_END", [f"ignore sub {names(lasts)}' @{step}ANY;", f"sub {names(lasts)}' lookup {step}_END_ADD;"])
        # See `glue`. Here only the last characters of a line are kept together, as many as a template has, and the start of one up to a space.
        longest = max(map(len, variants))
        self.lookup(f"{step}_END_GLUE", [f"ignore sub {f'@{step}ANY ' * n}{end}';" for n in range(longest, 0, -1)])
        starts = dict.fromkeys(tuple(cs for cs, _ in places[:i + 1]) for places in variants for i, (cs, _) in enumerate(places) if i and " " in cs)
        if starts:
            lines = [f"ignore sub {' '.join(names(cs, drawn=True) for cs in start[:-1])} {names(start[-1])}';" for start in starts]
            self.lookup(f"{step}_SPACE_GLUE", [part for i, line in enumerate(lines) for part in (["subtable;"] if i and i % RULES_IN_SUBTABLE == 0 else []) + [line]])
        for n, rule in enumerate(rules):
            shape, style, tag = rule.shape, rule.style, f"{step}{n}"
            chars = {c for places, _, _ in shape.variants for cs, m in places if m for c in cs}
            chars |= (shape.left or set() if shape.parts[0][1] else set()) | (shape.right or set() if shape.parts[-1][1] else set())
            glyphs = self.glyphs(sorted(chars), True)
            paint = f"{tag}_PAINT"
            if style.box and style.replace:
                box = self.box(style)
                self.lookup(f"{tag}_BOX", [f"sub {self.group(glyphs)} by {box};"], top=False)
                self.lookup(paint, [f"sub {self.group(glyphs)} by {gone};"], top=False)
                painted = [box, gone]
            else:
                painted = self.paint(paint, style, glyphs)
                for g in glyphs:
                    shown.setdefault(g, {})[self.drawn(g, style)] = None
                if style.leave:
                    self.left = getattr(self, "left", {}) | {self.drawn(g, style): g for g in glyphs}
                if style.tag or style.box:
                    self.labels.setdefault(style, []).extend(painted)
            # A mark that spreads has glyphs of its own until it is done, so that it cannot go on from another match.
            spread = {}
            for side, more, m in (("L", shape.left, shape.parts[0][1]), ("R", shape.right, shape.parts[-1][1])):
                if more and m:
                    twins = {g: self.add(f"bt.{tag}.{side}.{g}", TTGlyphPen(None).glyph(), 0) for g in self.glyphs(sorted(more), True)}
                    self.lookup(f"{tag}_{side}", [f"sub {self.group(twins)} by {self.group(twins.values())};"], top=False)
                    spread[side] = names(more), twins
                    for g, twin in twins.items():
                        shown.setdefault(g, {})[twin] = None
            groups = {}
            for places, before, after in shape.variants:
                marked = [i for i, (_, m) in enumerate(places) if m]
                line = []
                for i, (cs, m) in enumerate(places):
                    inside = marked[0] <= i <= marked[-1]
                    how = paint
                    if i == 0 and "L" in spread:
                        how = f"{tag}_L"
                    elif i == len(places) - 1 and "R" in spread:
                        how = f"{tag}_R"
                    elif style.box and style.replace and i == marked[0]:
                        how = f"{tag}_BOX"
                    line.append(names(cs, drawn=not m) + ("'" if inside else "") + (f" lookup {how}" if m else ""))
                firsts = groups.setdefault(before, [set(), []])
                firsts[0] |= places[0][0]
                firsts[1].append((marked[0], places, f"sub {' '.join(line)}{' ' + names(after, beside=True) if after else ''};"))
            for k, (before, (_, found)) in enumerate(groups.items()):
                # `ignore` looks at the glyph that is marked first, so what may not come before is checked with all that stands between.
                # A longer part before the mark goes first, so that a shorter one does not stop it.
                lines = {}
                for first, places, line in found:
                    if before:
                        lines[f"ignore sub {names(before, drawn=True)} {' '.join(names(cs, drawn=not m) + (chr(39) if i == first else '') for i, (cs, m) in enumerate(places[:first + 1]))};"] = None
                    lines[line] = None
                self.lookup(f"{tag}_FIND{k}", [part for i, line in enumerate(lines) for part in (["subtable;"] if i and i % RULES_IN_SUBTABLE == 0 else []) + [line]])
            if "R" in spread:
                more, twins = spread["R"]
                self.lookup(f"{tag}_RIGHT", [f"sub {self.group(twins.values())} {more}' lookup {tag}_R;"])
            if "L" in spread:
                more, twins = spread["L"]
                self.lookup(f"{tag}_LEFT", [f"rsub {more}' {self.group(twins.values())} by {self.group(twins.values())};"])
            if spread:
                to = {twin: g for _, twins in spread.values() for g, twin in twins.items()}
                if style.box and style.replace:
                    self.lookup(f"{tag}_SHUT", [f"sub {self.group(to)} by {gone};"], top=False)
                    self.lookup(f"{tag}_OPEN", [f"sub {self.group(to)} by {box};"], top=False)
                    # Backwards, so that the first is still told from the rest when its turn comes.
                    self.lookup(f"{tag}_DONE", [f"sub [{' '.join([*to, box, gone])}] {self.group(to)}' lookup {tag}_SHUT;", f"sub {self.group(to)}' lookup {tag}_OPEN;"])
                else:
                    self.lookup(f"{tag}_DONE", [f"sub {self.group(to)} by {self.group(self.drawn(g, style) for g in to.values())};"])
        self.lookup(f"{step}_END_GONE", [f"sub {end} by NULL;"])
        also = lambda glyphs: [x for g in glyphs for x in (g, *shown.get(g, ()))]
        classes = [f"@{step}ANY = {self.group(g for g in self.order if g != end)};"]
        for (_, drawn, beside), (name, glyphs) in named.items():
            if beside:
                bad = set(also(glyphs))
                glyphs = [g for g in [*every, *(x for g in every for x in shown.get(g, ())), end] if g not in bad]
            classes.append(f"{name} = {self.group(dict.fromkeys(also(glyphs) if drawn else glyphs))};")
        self.fea.insert(at, "\n".join(classes) + "\n")

    # -- putting it together

    def merge(self, before):
        """Sets the new lookups before those of `before`, the font's own table, and runs them from two features.
        Editors turn `calt` off together with ligatures, but never `ccmp`, so the rules work without a setting."""
        new = self.font["GSUB"].table
        ours = next(r.Feature.LookupListIndex for r in new.FeatureList.FeatureRecord)
        if before is None:
            table = new
        else:
            table, shift = before.table, len(new.LookupList.Lookup)
            before.ensureDecompiled(recurse=True)
            seen = set()

            def renumber(item):
                if isinstance(item, (list, tuple)):
                    for one in item:
                        renumber(one)
                elif isinstance(item, dict):
                    renumber(list(item.values()))
                elif hasattr(item, "__dict__") and id(item) not in seen:
                    seen.add(id(item))
                    if isinstance(item, otTables.Feature):
                        item.LookupListIndex = [n + shift for n in item.LookupListIndex]
                    elif isinstance(item, otTables.SubstLookupRecord):
                        item.LookupListIndex += shift
                    else:
                        renumber(list(vars(item).values()))
            renumber(table)
            table.LookupList.Lookup = new.LookupList.Lookup + table.LookupList.Lookup
            table.LookupList.LookupCount = len(table.LookupList.Lookup)
            self.font["GSUB"] = before
        records = table.FeatureList.FeatureRecord
        if before is not None:
            for record in records:
                if record.FeatureTag in ("calt", "ccmp"):
                    record.Feature.LookupListIndex = list(ours) + record.Feature.LookupListIndex
                    record.Feature.LookupCount = len(record.Feature.LookupListIndex)
        for script in table.ScriptList.ScriptRecord:
            for system in [script.Script.DefaultLangSys, *(r.LangSys for r in script.Script.LangSysRecord or [])]:
                if system is None:
                    continue
                for tag in ("calt", "ccmp"):
                    if all(records[i].FeatureTag != tag for i in system.FeatureIndex):
                        record = otTables.FeatureRecord()
                        record.FeatureTag, record.Feature = tag, otTables.Feature()
                        record.Feature.FeatureParams, record.Feature.LookupListIndex, record.Feature.LookupCount = None, list(ours), len(ours)
                        records.append(record)
                        system.FeatureIndex.append(len(records) - 1)
        # Records go by tag, and the scripts name them by number.
        order = sorted(range(len(records)), key=lambda i: records[i].FeatureTag)
        place = {old: at for at, old in enumerate(order)}
        table.FeatureList.FeatureRecord = [records[i] for i in order]
        table.FeatureList.FeatureCount = len(records)
        for script in table.ScriptList.ScriptRecord:
            for system in [script.Script.DefaultLangSys, *(r.LangSys for r in script.Script.LangSysRecord or [])]:
                if system is not None:
                    system.FeatureIndex = sorted(place[i] for i in system.FeatureIndex)
                    system.FeatureCount = len(system.FeatureIndex)
        if getattr(table, "FeatureVariations", None):
            table.FeatureVariations, table.Version = None, 0x00010000

    def compile(self, rules, own=()):
        """`own` are someone's rules on top of a preset. The preset marks first, so that no rule can uncover a part of what it hides.
        Only what they want left alone goes before it."""
        words = [r for r in (*rules, *own) if isinstance(r, Word)]
        patterns, symbols = ([r for r in rules if isinstance(r, kind)] for kind in (Pattern, Symbol))
        if symbols:
            self.symbols(symbols)
        leave, more = ([r for r in own if isinstance(r, Match) and r.style.leave == when] for when in (True, False))
        if leave:
            self.matches(leave, "L")
        for rule in rules:
            if isinstance(rule, keys.Keys):
                keys.compile(self, rule)
        if patterns:
            self.patterns(patterns)
        templates = [r for r in rules if isinstance(r, Match)]
        if templates:
            self.matches(templates)
        if words:
            self.words(words)
        if more:
            self.matches(more, "O")
        if getattr(self, "left", None):
            self.lookup("LEFT", [f"sub {self.group(self.left)} by {self.group(self.left.values())};"])
        # One step for each style, once all is painted: a word and a pattern may share letters, and `Buffer(` needs one label.
        for style, painted in self.labels.items():
            if style.tag or style.box:
                self.label(f"MATCH_{style.key.upper()}", style, list(dict.fromkeys(painted)))
        self.fea.append("feature calt {\n" + "\n".join(f"    lookup {name};" for name in self.top) + "\n} calt;\n")
        font = self.font
        font.setGlyphOrder(self.order)
        if "GDEF" in font and font["GDEF"].table.GlyphClassDef:
            font["GDEF"].table.GlyphClassDef.classDefs.update({g: 1 for g in self.order if ".bt." in g or g.startswith("bt.")})
        before = font["GSUB"] if "GSUB" in font else None
        if before is not None:
            del font["GSUB"]
        addOpenTypeFeaturesFromString(font, "languagesystem DFLT dflt;\nlanguagesystem latn dflt;\n" + "\n".join(self.fea), tables=["GSUB"])
        self.merge(before)
        if self.layers:
            font["COLR"] = buildCOLR(self.layers, version=0, glyphMap=font.getReverseGlyphMap())
            font["CPAL"] = buildCPAL([[(*self.colours(ink)[dark], 1.0) for ink in self.inks] for dark in (0, 1)], paletteTypes=[1, 2])
        return font


def rename(font, suffix):
    """Adds `suffix` to the family, `JetBrains Mono` to `JetBrains Mono Secrets`, and returns (family, file name)."""
    table = font["name"]
    text = lambda i: str(table.getDebugName(i) or "")
    family, style = text(16) or text(1) or "Font", text(17) or text(2) or "Regular"
    new = f"{family} {suffix}"
    names = {1: text(1).replace(family, new, 1) if family in text(1) else new, 2: text(2) or "Regular", 3: f"Bloodtype: {new} {style}", 4: f"{new} {style}",
             6: re.sub(r"[^A-Za-z0-9]", "", new) + "-" + re.sub(r"[^A-Za-z0-9]", "", style), 10: f"{family}, patched by Bloodtype."}
    if text(16):
        names |= {16: new, 17: style}
    table.names = [n for n in table.names if n.nameID not in (*names, 7, 16, 17, 18, 21, 22, 25)]  # and the trademark
    for i, value in names.items():
        table.setName(value, i, 3, 1, 0x409)
        table.setName(value, i, 1, 0, 0) if value.isascii() else None
    return new, re.sub(r"[^A-Za-z0-9]", "", new) + ("" if style == "Regular" else "-" + re.sub(r"[^A-Za-z0-9]", "", style))


def patch(font, suffix, rules, own=()):
    """`font` with `rules` in it, and then `own`. Returns (font, family, file name)."""
    font = Compiler(font).compile(rules, own)
    return (font, *rename(font, suffix))
