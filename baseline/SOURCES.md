# Baseline texts

| File | What | Source | Licence |
|---|---|---|---|
| `curated_slop.txt` | 26 short texts in the style of chatbots and LinkedIn, mostly about software | written for this project with Claude | MIT, as the code |
| `ai_baseline.txt` | the above, then 924 blog posts, textbook pages and how-tos, cut to about 600 words each | [Cosmopedia 100k](https://huggingface.co/datasets/HuggingFaceTB/cosmopedia-100k), written by Mixtral-8x7B | [Apache-2.0](LICENSE-Apache-2.0.txt) |
| `neutral.txt` | 1,000 answers and passages of everyday English | [Dolly 15k](https://huggingface.co/datasets/databricks/databricks-dolly-15k), by Databricks employees and Wikipedia | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/), and so is this file |
| `modern_ai.txt` | 48 batches of short developer pieces, with no style asked; used to test the fonts, and not to make them | written for this project with Claude Sonnet 5.6, Claude Haiku 5.5 and GPT-6.3 Astra | MIT, as the code |

`scripts/fetch_baseline.py` rebuilds `ai_baseline.txt` and `neutral.txt`, and `scripts/imitate.py --out baseline --themes 16` the modern one. A line holding only `%%` separates two texts.

Changes to the originals: a selection of the documents, in one file; those of Cosmopedia are cut short.
