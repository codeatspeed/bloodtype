<h1><img src="docs/brand/social.png" alt="Bloodtype: program your font"></h1>

[![CI](https://github.com/codeatspeed/bloodtype/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/codeatspeed/bloodtype/actions/workflows/ci.yml)

Bloodtype is a command-line tool that compiles rules into a font you already use. Tell it what to look for and how to show it, and the font marks
it as you type: with an underline, a label, a solid block or a colour. No plugin, no network, no change to your files.

**[Site](https://codeatspeed.github.io/bloodtype/)** · **[Playground](https://codeatspeed.github.io/bloodtype/playground.html)** · **[Guide](https://codeatspeed.github.io/bloodtype/guide.html)** · **[How it works](https://codeatspeed.github.io/bloodtype/how-it-works.html)**

## Try it

No install: open the [playground](https://codeatspeed.github.io/bloodtype/playground.html).

On your own machine you need Python 3 and git, on Linux or macOS. Debian and Ubuntu may also need the package `python3-venv`.

```sh
git clone https://github.com/codeatspeed/bloodtype
cd bloodtype
./bloodtype setup    # installs into this folder, without root, and fetches two open fonts
```

Make a font from one of the example presets:

```sh
./bloodtype patch fonts/JetBrainsMono-Regular.ttf --preset secrets
# output/JetBrainsMonoSecrets.ttf
```

Or from your own rule:

```sh
echo asap > forbidden-words.txt
./bloodtype patch fonts/Inter-Regular.ttf --preset custom --words forbidden-words.txt --style label --label NO --name Mine
# output/InterMine.ttf
```

Then use it:

1. Open the new `.ttf` file in `output/` and install it like any other font.
2. Quit your editor completely and start it again.
3. Set its font to the new name, such as `JetBrains Mono Secrets` or `Inter Mine`.

It works in VS Code's editor and in Chrome. Most terminals do not show the marks: see [where the fonts work](#where-the-fonts-work).

**Only patch fonts whose licence allows changes.** Open fonts do. Many commercial ones do not, even if you paid for them. Bloodtype is only a tool, and you are responsible for the fonts you patch. [More on licences](#licences)

## Thank you, Slop Sans

Bloodtype started with [Slop Sans](https://slopsans.context.dev/) by Context.dev, a font that underlines overused AI phrases as you type. It is a wonderful idea, and seeing it work
made us ask what else a font could do. Our `slop` preset is a nod to it, and `author` takes the idea on to what sounds like you. If you only want to catch AI phrases, start with theirs.
Bloodtype is a separate project, and not affiliated with Context.dev.

## Your own rules

Put words or phrases in a file, one on each line:

```sh
./bloodtype patch fonts/Inter-Regular.ttf --preset custom --words words.txt --style label --label NO --name Mine
```

`--style` is `underline`, `block` or `label`. `--name` is what goes after the font's name. These four use the lists in [`examples/`](examples):

![Four fonts made from lists: contract terms with a LAW label, a covered project name, underlined old calls, and nuts on a menu with a NUTS label](assets/lists.png)

**Experimental: rules of your own.** Write what a match looks like, and how to draw it:

```toml
[look.ticket]
ink = "teal"

[[rule]]
match = 'BUG-<{digits}>'
look = "ticket"
```

```sh
./bloodtype patch fonts/Inter-Regular.ttf --preset custom --rules examples/rules/writing.toml --name Mine
```

| In a template | It stands for |
|---|---|
| `BUG-` | itself |
| `{digits}` | a run of a kind: `digits`, `letters`, `capitals`, `small`, `hex`, `word`, or your own from `[kinds]` |
| `{digits 4}`, `{digits 2-5}`, `{digits 5+}` | a run of that length |
| `{is\|was}` | one of these |
| `<..>` | mark only this part |
| `*sh*` | the word may go on there; without `*`, a match is a whole word |

**On top of a preset:** any preset takes your rules too. This makes `Inter Secrets Mine`:

```sh
./bloodtype patch fonts/Inter-Regular.ttf --preset secrets --rules mine.toml
```

The preset marks first, so your colours cannot uncover part of a key. A look with `leave = true` goes before it, to keep the preset away from something: with `secrets`, whatever it matches stays readable.

These are not regular expressions, which are slow in a font; [why we chose templates](adr/0001-templates-not-regular-expressions.md) has the numbers. A run inside a template has at most 24 characters. A font cannot find a word that is repeated, look across lines, or know what a text means. [`examples/rules`](examples/rules) has five files.

For patterns, single characters and other colours, [write a preset](https://codeatspeed.github.io/bloodtype/guide.html#own-preset). It is a few lines of Python.

## Example presets

Five sets of rules come with Bloodtype to show what it can do. None is complete: `secrets` misses some keys, and `trojan` is no scanner.
Take them as a start, and add what you need in [`assembler/presets.py`](assembler/presets.py).

| Preset | What it does |
|---|---|
| `secrets` | Turns keys, tokens and passwords into solid blocks. It knows how over 350 kinds of key begin, such as `ghp_` or `AKIA`, and names such as `api_key =` or `DB_PASSWORD:`. It also covers passwords in addresses, and private keys. A known beginning stays, to say what is hidden. |
| `logs` | Log colours with no plugin, for VS Code and raw log pages in a browser. Red for `ERROR`, `FATAL`, `OOMKilled`, `500` and their like, amber for `WARN`, `429`, `timeout`, green for `200 OK`, `READY`, `INFO`; timestamps are dimmed. |
| `trojan` | Shows zero-width and direction-changing characters as red labels, and marks Cyrillic letters that pose as Latin ones. Underlines `eval(`, `chmod 777`, `dangerouslySetInnerHTML`, `verify=False` and `0.0.0.0`. |
| `slop` | Underlines 434 phrases chatbots lean on, each with a small `AI` label. |
| `author` | Learns its rules from one person's writing, and comes with a score and an agent skill. |

![A .env file set in JetBrains Mono Secrets: every key is a solid block after its prefix](assets/secrets.png)

![A Kubernetes log set in JetBrains Mono Logs](assets/logs.png)

![A pull request set in JetBrains Mono Trojan. Red labels show the hidden characters](assets/trojan.png)

![A launch post set in Inter Slop, with eleven AI phrases underlined and labelled](assets/slop.png)

## The `author` preset

```sh
./bloodtype patch fonts/Inter-Regular.ttf --preset author --name Ada --corpus path/to/adas/writing    # .txt and .md
```

⚠️ This preset is built in pre-alpha [Blood](https://blood-lang.org), which runs the text mining. Expect rough edges. It takes about 15 seconds. You get three things in `output/ada/`:

1. **The font.** AI phrasing has a red underline and an `AI` label. Ada's 180 sharpest phrases, her *anchors*, are tinted teal with no
   underline: a few in a paragraph. **Most words have no mark, and that is right.**
2. **The score.** `./bloodtype lint Ada draft.md` compares the whole passage with how often Ada herself uses her anchors, measured on text
   they were not picked from: *too generic*, *in the pocket*, or *overdoing it*. The playground shows the same as a meter, and turns green when a
   text is in the pocket with nothing red.
3. **The skill.** `output/ada/skill/` has a `SKILL.md` with her vocabulary, anchors and sentence rhythm, and the check an agent's draft has to pass:
   `cp -r output/ada/skill ~/.claude/skills/write-like-ada`

Bring 30,000 words or more, and **only text the person wrote themselves**. Two options make it sharper:

- `--peers DIR`: texts by other people in her field. Without it the anchors set her apart from AI, and not from other people.
- `--imitation FILE`: what models write when told to imitate her, from `scripts/imitate.py`, which uses the `claude` and `codex` command line tools. For anyone who writes today this matters most.

[![One message twice in the Mark Twain font: a chatbot's draft, with 17 AI phrases labelled in red, and the same message after the Twain skill, in the pocket](assets/voice.png)](https://codeatspeed.github.io/bloodtype/#twain)

Both texts hold the same message and the same facts. Claude rewrote the left one with the Twain skill until the skill's check passed. The site shows it for
five authors; these are examples, and no measurement of how well the skill works.

The five voices are all from Project Gutenberg: Mark Twain, Oscar Wilde, Jane Austen, William Shakespeare and Edgar Allan Poe.

## Where the fonts work

Install the font, quit the editor completely, start it again, and set its font to the new name, such as `JetBrains Mono Secrets`.
It takes an app that applies OpenType substitutions and draws `COLR` colours.

| | |
|---|---|
| VS Code, editor | Works with its default settings; tested in 1.151 on Linux. Ligatures can be on or off |
| VS Code, terminal | Works only with `"terminal.integrated.gpuAcceleration": "off"`. With it on there are no marks, and `secrets` covers nothing |
| kitty 0.51, WezTerm | `secrets` covers keys. The colours of `logs` do not appear, and `trojan` is not reliable |
| Alacritty 0.13, xterm | No marks, and `secrets` covers nothing |
| Firefox 162 | Works, but `trojan` misses zero-width characters, which Firefox hides from the font |
| Raw log pages in Chrome and Firefox | Work once `JetBrains Mono Logs` is the fixed-width font in the browser's settings |
| CloudWatch, GitHub Actions, github.com | They use their own font, so there are no marks unless you override it with a user style; not tested on these sites |
| Chrome, Edge and other Chromium browsers | Works; tested in Chromium, also while typing |
| TextEdit on macOS | An earlier version of the `author` font worked |
| Obsidian and other Chromium-based editors | Should work, as the same engine draws them; not tested in the apps |
| Google Docs | No: it does not take font files of your own |
| Other terminals, Word, Safari, JetBrains IDEs | Not tested. Try a line that should be marked before you rely on it |

The guide says [what to set up for each preset](https://codeatspeed.github.io/bloodtype/guide.html#use-secrets): a shortcut for `secrets` before you share your screen, and `logs` over SSH, where the font goes on your
own computer and nothing on the server.

**Why not Alacritty, kitty or WezTerm?** Alacritty and xterm draw one character at a time, so no rule can match. kitty and WezTerm do apply the rules, but draw the result in a single text colour:
kitty keeps `COLR` colours for emoji. VS Code's GPU terminal also draws character by character.

## Limits

- **`secrets` is for screens, not for security.** Copying, searching, another font and the file itself all show the key. It misses what has neither a known beginning
  nor a telling name, and very short passwords. A key is readable until enough of it is typed. If word wrap splits a key, the end on the next line is readable: keep wrap off.
- `trojan` finds what is on its list. It is no scanner, and it knows Cyrillic look-alikes only. A Russian word of one letter can get a label.
- `slop` misses AI text that avoids clichés, and current models often do: 84% of passages by models of 2026 had no red in the Twain font, against 2% for
  Mixtral. No label does not mean that a person wrote it, and a label does not mean that a machine did.
- **`author` is no humanizer.** A match compares a text with one author's phrases. Pangram and other AI detectors can still call it AI-generated.
- The rules match exact characters, in English. "delve" and "delves" are two entries, and a phrase that wraps onto a second line loses its mark.
- Only `.ttf` fonts with TrueType outlines, and one preset for each copy. Variable fonts are fixed at their default weight.

## Does it work?

**Do the rules fire, and nothing else?** Yes. `eval/test_parity.py` reads the glyphs back from HarfBuzz for all six presets, in capitals, in quotes, next to
punctuation and inside longer words. Every rule matches, and CI checks it on each push. Other tests type the text key by key in Chromium.

**Does `secrets` cover keys?** Most of them. We took 1,080 sample keys from the tests of two scanners, Betterleaks and Kingfisher, and the font covers 96% up to the last character.
We had seen most of the samples by then. The first time, it covered 87% of the Betterleaks samples that we had set aside, and 71% of Kingfisher's, whose rules it did not have yet:
expect about that for kinds of key that are new to it. In 120,000 lines of ordinary code and text, it covered something by mistake in 3.

**Does the `author` font know its author?** On the five public-domain voices, yes. Passages of 150 words that the fonts were not made from:

| Shown as a match | Twain | Wilde | Austen | Shakespeare | Poe |
|---|---|---|---|---|---|
| The author's own | 86% | 87% | 88% | 89% | 74% |
| The other four authors | 16–24% | 27–50% | 10–16% | 6–15% | 16–40% |
| Mixtral, 2023 | 0% | 0% | 0% | 0% | 0% |
| Models of 2026, on software | 17% | 17% | 3% | 0% | 22% |

**These are easy cases**: the authors differ in century and subject. For people who write today it is much weaker. In private tests on two of them,
53% and 68% of their own unseen passages counted as a match, but so did 28% and 50% of passages by others in their field, and about 60% of plain AI text on the
subjects of one. For a living writer, a match says little by itself. The skill's effect on an agent's drafts has not been measured for this version.

To rerun the five voices, fetch the books with `.venv/bin/python scripts/fetch_public_domain.py`, then run `./bloodtype eval --public-domain`. Try your own with
`./bloodtype eval Ada --corpus DIR`. Both need Blood.

## How it works

```text
preset (rules + style) ──> compiler ──> your font + GSUB rules + COLR colours ──> JetBrainsMonoSecrets.ttf
      ▲
author's texts ──> brain (Blood) ──> voice_profile.json ──> SKILL.md, and the baseline of the score
```

- **[`assembler/presets.py`](assembler/presets.py)** is the registry. A preset is data: its category, its rules, and how a match is drawn.
- **[`assembler/compiler.py`](assembler/compiler.py)** knows no preset. It draws the marks to fit your font, and puts its rules before the font's own, so ligatures still work.
  The rules run from `calt` and `ccmp`, since editors that turn ligatures off leave `ccmp` on.
- **[`assembler/keys.py`](assembler/keys.py)** holds the rules of `secrets`: the beginnings of keys, their names, and where they stand.
- **Whole words** without guards: the rules first swap the last letter of every word for an identical twin. `d e l v e.end` cannot match in "delved".
- **Typing**: browsers reuse the glyphs of a line while one types at its end, and a half-typed key looks finished. A rule that changes nothing tells HarfBuzz
  that these places are not safe to reuse.
- **[`brain/`](brain)** counts phrases of one to four words and scores them with the weighted log-odds ratio of Monroe et al., *Fightin' Words*.
- **[`scripts/hb_lint.py`](scripts/hb_lint.py)** shapes a text with `hb-shape` and reads the marked glyphs back, so an agent is judged by the font you see.

## The name

It began with the `author` preset. A lab takes a few drops of blood and tells you your type. Bloodtype takes your writing and does the same, though it needs 30,000 words. And yes, that part is
written in Blood. We could not leave that one lying there.

## Develop

Run `./bloodtype setup` first. The linter also needs `hb-shape`: Debian and Ubuntu get it from `setup`; on macOS, `brew install harfbuzz`.
The author preset and the steps marked below need [Blood](https://blood-lang.org). Patching with any other preset needs neither.

```sh
.venv/bin/python -m playwright install chromium
.venv/bin/python -m unittest discover -s tests    # tests of the author preset are skipped without Blood
(export PATH="$PWD/.tools/bin:$PATH"; cd brain && blood test)    # needs Blood; the path adds the clang that setup fetched

.venv/bin/python scripts/fetch_fonts.py --site    # rebuild the site's fonts and data
.venv/bin/python scripts/fetch_public_domain.py
.venv/bin/python scripts/build_site.py            # needs Blood
.venv/bin/python scripts/build_pictures.py        # and the pictures

# the beginnings of keys, from checkouts of Betterleaks and Kingfisher
.venv/bin/python scripts/secret_prefixes.py betterleaks/config/betterleaks.toml kingfisher/crates/kingfisher-rules/generated/rules/kingfisher.yml
```

## Legal & Scope

*"Bloodtype is a Bring-Your-Own-Corpus tool intended for your own writing or public-domain/licensed texts. No third-party corpora, scrapers, or pre-built fonts of living authors are distributed in this repository. The live playground exclusively uses worldwide public-domain works from Project Gutenberg."*

[PROVENANCE.md](PROVENANCE.md) lists the 12 books behind the five voices, their copyright status, and what else went into the fonts.

Do not pass off what a font or skill helps you write as the work of the person it was built from.

## Licences

The code is under the [MIT License](LICENSE). These files in the repository keep their own:

| Files | Licence |
|---|---|
| Fonts in `docs/`, also inside the skill downloads | [SIL Open Font License 1.1](docs/fonts/OFL-Inter.txt), with the notice of each font beside it |
| `assembler/secrets.txt`, from the rules of [Betterleaks](https://github.com/betterleaks/betterleaks) and [Kingfisher](https://github.com/mongodb/kingfisher) | [MIT and Apache 2.0](assembler/LICENSES-secrets.txt) |
| `baseline/neutral.txt`, from Dolly 15k | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) |
| `baseline/ai_baseline.txt`, from Cosmopedia | [Apache 2.0](baseline/LICENSE-Apache-2.0.txt) |

It uses [fontTools](https://github.com/fonttools/fonttools) and [Brotli](https://github.com/google/brotli) (both MIT), and Playwright for the tests (Apache 2.0). `setup` installs them; they are not in the repository.

**Patching changes a font, so its licence has to allow that.** Owning a copy is not enough. Fonts under the SIL Open Font License or the Apache License may be changed. Many
commercial fonts, and fonts that come with an operating system, may not: read the licence, or ask the maker. A patched font stays under the licence of the font it came from. If you
share one that is under the Open Font License, include the licence text, and give the font a new name if the original's is reserved.

Bloodtype refuses a font that is marked as restricted, unless you say with `--have-permission` that its owner agreed. It prints a note if a font names no open licence or
reserves its name. It only knows what the font says about itself, so no note does not mean yes. This is general information, and not legal advice.

**Your fonts, your responsibility.** You choose which font to patch, and you are responsible for having the right to change, use and share it. A check that Bloodtype passes, or a note that
it prints, gives you no such right. Bloodtype is provided as it is, without warranty of any kind. To the extent the law allows, its authors and contributors are not liable for any claim,
damage or cost that comes from patching, using or sharing a font against its licence. Bloodtype is not meant for that, and we do not encourage it.

The published fonts are modified versions of [JetBrains Mono](https://www.jetbrains.com/lp/mono/), [Inter](https://rsms.me/inter/),
[Hanken Grotesk](https://github.com/marcologous/hanken-grotesk), [Onest](https://github.com/simpals/onest), [Geist Mono](https://github.com/vercel/geist-font) and
[Gabarito](https://github.com/naipefoundry/gabarito). The site is set in [Bricolage Grotesque](https://github.com/ateliertriay/bricolage). All seven are under the SIL Open Font License
and reserve no name, and a test checks this for each published file. JetBrains Mono and Inter are trademarks of their owners, who have no part in Bloodtype.

[baseline/SOURCES.md](baseline/SOURCES.md) has the sources of the baseline texts, and what was changed.
