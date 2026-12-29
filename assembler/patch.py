"""bloodtype patch: compiles rules into a copy of a font.

    patch.py JetBrainsMono.ttf --preset secrets
    patch.py Inter.ttf --preset custom --words banned.txt --style label --label NO --name Contract
    patch.py Inter.ttf --preset secrets --rules mine.toml
    patch.py Inter.ttf --preset author --name Ada --corpus path/to/adas/writing
"""
import argparse
import pathlib
import re
import sys

from fontTools.ttLib import TTFont, TTLibError

import presets
from compiler import patch

ROOT = pathlib.Path(__file__).resolve().parent.parent
OPEN = re.compile(r"Open Font Licen[sc]e|\bOFL\b|Apache Licen[sc]e|Ubuntu Font Licen[sc]e|Bitstream Vera|\bCC0\b|\bMIT Licen[sc]e", re.I)
RESTRICTED = 0x0002  # OS/2 fsType: "must not be modified [...] without first obtaining explicit permission of the legal owner"
compact = lambda text: re.sub(r"[^A-Za-z0-9]", "", text)


def arguments(argv):
    parser = argparse.ArgumentParser(prog="bloodtype patch", description="Compiles rules into a copy of a .ttf font. The original is not changed. Use fonts whose licence allows changes.",
                                     formatter_class=argparse.RawDescriptionHelpFormatter,
                                     epilog="presets:\n" + "\n".join(f"  {p.name:9} {p.summary}" for p in presets.PRESETS.values()))
    parser.add_argument("font", type=pathlib.Path, help="the .ttf to start from")
    parser.add_argument("--preset", required=True, choices=presets.PRESETS)
    parser.add_argument("--out", type=pathlib.Path, help="folder to write to (default: output/, or output/<name>/ for author)")
    parser.add_argument("--name", help="what to add to the font's name; author: whose voice it is")
    parser.add_argument("--words", type=pathlib.Path, help="custom: a file with one word or phrase a line")
    parser.add_argument("--rules", type=pathlib.Path, help="a file of your own rules, with templates like BUG-{digits}, on top of any preset (experimental)")
    parser.add_argument("--style", choices=presets.CUSTOM, help="custom: how to mark them (default: underline)")
    parser.add_argument("--label", help="custom: the text of --style label, up to 6 letters or digits (default: FLAG)")
    parser.add_argument("--corpus", type=pathlib.Path, help="author: a folder of their writing, .txt or .md")
    parser.add_argument("--peers", type=pathlib.Path, help="author: a folder of texts by other people in their field")
    parser.add_argument("--imitation", type=pathlib.Path, help="author: AI texts written in their voice, from scripts/imitate.py")
    parser.add_argument("--have-permission", action="store_true", help="for a font marked as restricted: its owner lets you change it")
    options = parser.parse_args(argv)
    preset = presets.PRESETS[options.preset]
    for name in ("name", "words", "rules", "style", "label", "corpus", "peers", "imitation"):
        if getattr(options, name) and name not in preset.options:
            parser.error(f"--{name} does not go with --preset {preset.name}")
    options.style, options.label = options.style or "underline", options.label or "FLAG"
    if not re.fullmatch(r"[A-Za-z0-9]{1,6}", options.label):
        parser.error("--label takes 1 to 6 letters or digits")
    if preset.name == "author" and not (options.corpus and options.corpus.is_dir() and compact(options.name or "")):
        parser.error("--preset author needs --name, and --corpus with a folder of .txt or .md files")
    for name in ("words", "rules", "imitation"):
        if getattr(options, name) and not getattr(options, name).is_file():
            parser.error(f"no file at {getattr(options, name)}")
    return options, preset


def check_licence(font, permitted):
    """Stops at a font that forbids changes, and returns a note for one that does not say it allows them. It reads what the
    font says about itself, which is no substitute for its licence."""
    text = " ".join(str(font["name"].getDebugName(i) or "") for i in (0, 13, 14))
    if permitted:
        return ""
    if "OS/2" in font and font["OS/2"].fsType & 0x000F == RESTRICTED:
        raise ValueError("this font is marked as restricted: it must not be changed without its owner's permission. If you have that, add --have-permission")
    if not OPEN.search(text):
        return "this font names no open licence. Many commercial fonts do not allow changes: read its licence before you use or share the patched one."
    if re.search(r"with Reserved Font Name", text, re.I):
        return "this font reserves its name. You may use the patched one, but share it only under a different name."
    return ""


def main(argv=None):
    options, preset = arguments(argv)
    try:
        font = TTFont(options.font)
        note = check_licence(font, options.have_permission)
        voice = preset.category == presets.VOICE
        options.out = options.out or ROOT / "output" / (compact(options.name).lower() if voice else "")
        options.out.mkdir(parents=True, exist_ok=True)
        if voice:
            import author
            author.mine(options)
        rules = preset.rules(options)
        own = presets.own(options, rules)
        font, family, file = patch(font, options.name or preset.suffix + (" Mine" if own else ""), rules, own)
        path = options.out / f"{file}.ttf"
        if path.resolve() == options.font.resolve():
            raise ValueError("this would overwrite the original font; choose another --out")
        font.save(path)
        font = TTFont(path)
        font.flavor = "woff2"
        font.save(path.with_suffix(".woff2"))
        if voice:
            author.skill(options, family, path)
    except (OSError, ValueError, TTLibError) as error:
        print(f"bloodtype: {error}", file=sys.stderr)
        return 1
    if note:
        print(f"bloodtype: {note}", file=sys.stderr)
    print(f"{path}\nIn your editor, set the font to: {family}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
