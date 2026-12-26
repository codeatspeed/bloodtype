"""Rebuilds baseline/ai_baseline.txt and baseline/neutral.txt. Both are committed, so this is only
needed to change them.

AI prose: baseline/curated_slop.txt, then documents of Cosmopedia, which Mixtral wrote (Apache-2.0).
Neutral prose: Dolly 15k, which Databricks employees and Wikipedia wrote (CC BY-SA 3.0).
"""
import concurrent.futures
import json
import re
import urllib.parse
import urllib.request

ROWS = "https://datasets-server.huggingface.co/rows?"
WORDS_PER_DOC = 600


def rows(dataset, offset):
    query = urllib.parse.urlencode({"dataset": dataset, "config": "default", "split": "train", "offset": offset, "length": 100})
    request = urllib.request.Request(ROWS + query, headers={"User-Agent": "bloodtype-corpus"})
    with urllib.request.urlopen(request, timeout=60) as reply:
        return [r["row"] for r in json.load(reply)["rows"]]


def head(text, words):
    """The first paragraphs of `text`, up to about `words` words."""
    keep, count = [], 0
    for line in text.strip().splitlines():
        keep.append(line.strip())
        count += len(line.split())
        if count >= words:
            break
    return re.sub(r"\n{3,}", "\n\n", "\n".join(keep)).strip()


def main():
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        cosmo = list(pool.map(lambda o: rows("HuggingFaceTB/cosmopedia-100k", o), range(2000, 3600, 100)))
        dolly = list(pool.map(lambda o: rows("databricks/databricks-dolly-15k", o), range(0, 13000, 1300)))
    ai = [open("baseline/curated_slop.txt", encoding="utf-8").read().strip()]
    # Stories and children's lessons are another register than the prose people paste from a chatbot,
    # and texts that speak of a "course unit" repeat the prompt they were written from.
    ai += [head(r["text"], WORDS_PER_DOC) for page in cosmo for r in page
           if re.match(r"blogpost|textbook|wikihow", r["format"]) and "children" not in r["audience"]
           and "course unit" not in r["text"].lower()]
    neutral = [f'{r["response"]}\n\n{r["context"]}'.strip() for page in dolly for r in page]
    for path, docs in (("baseline/ai_baseline.txt", ai), ("baseline/neutral.txt", neutral)):
        with open(path, "w", encoding="utf-8") as out:
            out.write("\n%%\n".join(docs) + "\n")
        print(path, len(docs), "documents,", sum(len(d.split()) for d in docs), "words")


if __name__ == "__main__":
    main()
