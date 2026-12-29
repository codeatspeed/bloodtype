# 1. Rules of one's own are templates, not regular expressions

Status: accepted, December 2026. Experimental, like the feature itself.

## The question

A list of words covers much of what people want to mark, but not `BUG-1042`, an email address or "was finished". They need a way to say
what a match looks like. The obvious one is a regular expression: many people know them, and every tool has them. We built that first, twice.

## What makes a font different

A font runs no code. It has a list of substitutions, "draw this glyph in place of that one, if these stand next to it", and the browser or
editor applies them to every line it lays out. There is no variable to keep a state in, and no instruction to look at many characters at once.

A regular expression is matched by a machine that remembers where it is in every match that may be under way. To do that, a font has to add
invisible glyphs to the text that stand for the state, read them back from the other end to see which matches were completed, and remove them.
The cost is there for every place where a match *could* begin, not only where one does.

## What we tried

Milliseconds to lay out 20,000 characters in 40 paragraphs, Chromium / Firefox, on one Linux machine. Plain Inter takes about 10 / 11. Runs
differ by a fifth or so.

| | 10 rules | 50 rules | 100 words in one rule | 400 words in one rule |
|---|---|---|---|---|
| 1. A machine for each expression (`5d7c3f9`) | 361 / 375 | 1,932 / 1,828 | refused | refused |
| 2. One machine for all, only where a match may be alive (`f18a239`) | 27 / 28 | 101 / 104 | 43 / 40 | refused |
| 3. Templates (`c2453e1`) | 13 / 15 | 30 / 37 | not measured | 14 / 15 |

The rules were `\bword\w*x\b` for the first two, and `word{word}x` for templates, which mean nearly the same.

The second took its ideas from the `regex` package of Blood: one automaton for all patterns, and a cheap test before the full one. That made it
18 times faster with 50 rules, and right: it agreed with Python on 25 expressions and 1,700 texts each. It was still several times slower than
templates, and an expression for email addresses stayed slow, since almost any word may be the start of one.

We also looked at these:

- **`morx`**, the state machines Apple put into fonts. They would be the right tool. In our test Chromium and Firefox ran one from an installed
  font, but not from a web font. Browsers check web fonts and [leave out the tables they do not know](https://bugzilla.mozilla.org/show_bug.cgi?id=602411).
- **Faster engines**, such as [RE#](https://arxiv.org/abs/2407.20479). They are programs, and a font cannot run one.
- **Languages that are easier to read**, such as [Pomsky](https://docs.rs/crate/pomsky/latest), which compiles to regular expressions, and
  [Rosie](https://rosie-lang.gitlab.io/about), which has an engine of its own. They change how a rule is written, not what it costs in a font.
- **Finding the fixed part first and then looking around it**, the way of [Hyperscan](https://www.usenix.org/conference/nsdi19/presentation/wang-xiang).
  A font can do that well.

## The decision

Rules are templates, such as `BUG-<{digits}>`, `{is|was} {word}ed` or `{mail}@{host}.{word}`. [`assembler/shapes.py`](../assembler/shapes.py) says how they work.

Each becomes plain substitutions that see a whole match at once, with no state. A run inside a template is written out once for each length, up to 24. A run
of whole-word characters at an end may have any length: the rule needs one character of it, and the mark spreads from there.

## What we gain

- Fonts with templates take little longer to lay out than the font they were made from.
- A template reads like what it finds, and marks whole words unless told otherwise. With `\b` that is easy to forget.
- The part that understands the rules went from 415 lines to 131.

## What we give up

- **It is not a regular expression.** There is no repeated group, no nesting and no `.*`, and rules cannot be pasted from elsewhere.
- A run inside a template ends at 24 characters, and a match, apart from runs at its ends, at 60.
- Several open runs in one template multiply. `{digits}.{digits}.{digits}` is refused; `{digits 1-3}.{digits 1-3}.{digits 1-3}` is fine.
- Grouping the digits of a number takes a template for each length.
- Many rules still make a large font that is slow to build: 50 took 13 to 17 seconds and 1.5 MB.

Neither way can find a repeated word, look across lines or know what a text means. No font can.

## Rules on top of a preset

`--preset secrets --rules mine.toml` puts someone's own rules into the font of a preset. The preset marks first, and what it has marked is not marked again.
Otherwise a rule that colours digits would break up an API key, and `secrets` would no longer see it. The one exception is a look with `leave = true`: it
goes first, since its only purpose is to keep the preset away from something.

## When to look at this again

- If browsers let `morx`, or [WebAssembly in fonts](https://github.com/harfbuzz/harfbuzz/blob/main/docs/wasm-shaper.md), through from web fonts. Then regular expressions could be fast.
- If people keep asking for something that templates cannot say. The second engine is in the history at `f18a239`, and works.
