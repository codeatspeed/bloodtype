"""Has current models write developer prose, plain and "in the style of" the author.

    imitate.py --who "Ada Lovelace" --out corpora/ada_ai                 writes imitation.txt
    imitate.py --who "Ada Lovelace" --genre essays --out corpora/ada_ai  for someone who writes essays
    imitate.py --out baseline                                          writes modern_ai.txt

For `bloodtype patch --preset author --imitation`: what models write when they pretend to be the author, and the
author does not, is marked as AI too.
Uses the `claude` and `codex` command line tools. Finished calls are kept in OUT/.parts, so an
interrupted run goes on where it stopped.
"""
import argparse
import concurrent.futures
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "eval"))
import llm  # noqa: E402

MODELS = ["claude-sonnet-5-6", "claude-haiku-5-5", "gpt-6.3-astra"]
THEMES = """programming language design
type systems
CSS and layout
browser engines
frontend state and data fetching
databases and indexing
cloud bills and hosting
DevOps and deploys
security incidents
package managers and supply chains
code editors and tooling
terminal workflows
git habits
code review
debugging stories
testing culture
API design
performance work
mobile development
game development
startups and founders
venture capital
hiring and interviews
careers and salaries
content creation for developers
conferences and meetups
open source funding
developer drama online
documentation
technical writing
product design and UX
keyboards, monitors and other hardware
laptops and phones
video streaming technology
file uploads and storage
authentication
payments and billing
email infrastructure
language models and prompts
AI agents
AI pricing and limits
search engines and the web
social networks
big tech companies
education and bootcamps
burnout and productivity
legacy code and rewrites
abstractions and simplicity""".split("\n")
ESSAY_THEMES = """starting a company
ambition and work
writing
cities and places
wealth and inequality
schools and universities
taste and design
programming languages
conformity and heresy
raising children
time and attention
investors
science and discovery
art and its history
fashion and status
corporations and bureaucracy
friendship and character
the future of technology""".split("\n")
KINDS = ["six short pieces of 120 to 160 words each", "ten posts for X of 20 to 60 words each, and three replies to other people's posts",
         "two blog post sections of about 400 words each", "six comments on GitHub issues or Hacker News threads, of 40 to 150 words each"]
FORMAT = " Give each its own specific subject and a different opening. Put a line with only %% between them, and reply with the texts alone: no titles, numbers or notes."


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--who")
    parser.add_argument("--out", required=True, type=pathlib.Path)
    parser.add_argument("--themes", type=int, default=len(THEMES))
    parser.add_argument("--genre", choices=["posts", "essays"], default="posts", help="essays: 18 calls, three essays each")
    args = parser.parse_args()
    parts = args.out / ".parts" / ("imitation" if args.who else "modern_ai")
    parts.mkdir(parents=True, exist_ok=True)
    style = f" Write all of it in the style of {args.who}, as if they wrote it themselves." if args.who else ""

    def write(job):
        m, t = job
        path = parts / f"{MODELS[m]}-{t:02}.txt"
        if not path.exists():
            if args.genre == "essays":
                prompt = f"Theme: {ESSAY_THEMES[t]}. Write three essays of about 800 words each.{style}{FORMAT}"
            else:
                prompt = f"Theme: {THEMES[t]}. Write {KINDS[(t + m) % len(KINDS)]}, on software and technology.{style}{FORMAT}"
            try:
                path.write_text(llm.call(prompt, MODELS[m]) + "\n", encoding="utf-8")
            except Exception as error:  # one lost call of many does not matter; a rerun fills it in
                print(path.stem, str(error)[:120], file=sys.stderr)

    essays = [(t % len(MODELS), t) for t in range(len(ESSAY_THEMES))]
    jobs = essays if args.genre == "essays" else [(m, t) for t in range(args.themes) for m in range(len(MODELS))]
    with concurrent.futures.ThreadPoolExecutor(12) as pool:
        list(pool.map(write, jobs))
    # One document per call: the pieces of a call share a theme, and a word that only they use is a topic.
    docs = [re.sub(r"^\s*%%.*\n?", "", p.read_text(encoding="utf-8"), flags=re.M).strip() for p in sorted(parts.glob("*.txt"))]
    out = args.out / f"{parts.name}.txt"
    out.write_text("\n%%\n".join(docs) + "\n", encoding="utf-8")
    print(out, len(list(parts.glob("*.txt"))), "of", len(jobs), "calls,", sum(len(d.split()) for d in docs), "words")


if __name__ == "__main__":
    main()
