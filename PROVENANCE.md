# Where the published fonts come from

The five voices in the playground were made from the 12 books below, and from no other writing by or about these authors. We checked each of them on 26 December 2026.
This is a record of what we checked. It is not legal advice, and no lawyer has reviewed it.

## The books

| Author | Died | Work | First published | Project Gutenberg | Status given there |
|---|---|---|---|---|---|
| Mark Twain | 1910 | The Adventures of Tom Sawyer | 1876 | [74](https://www.gutenberg.org/ebooks/74) | Public domain in the USA |
| | | Adventures of Huckleberry Finn | 1884 | [76](https://www.gutenberg.org/ebooks/76) | Public domain in the USA |
| Oscar Wilde | 1900 | The Picture of Dorian Gray | 1890 | [174](https://www.gutenberg.org/ebooks/174) | Public domain in the USA |
| | | The Importance of Being Earnest | 1899 | [844](https://www.gutenberg.org/ebooks/844) | Public domain in the USA |
| Jane Austen | 1817 | Pride and Prejudice | 1813 | [1342](https://www.gutenberg.org/ebooks/1342) | Public domain in the USA |
| | | Emma | 1815 | [158](https://www.gutenberg.org/ebooks/158) | Public domain in the USA |
| William Shakespeare | 1616 | Romeo and Juliet | 1597 | [1513](https://www.gutenberg.org/ebooks/1513) | Public domain in the USA |
| | | Hamlet | 1603 | [1524](https://www.gutenberg.org/ebooks/1524) | Public domain in the USA |
| | | Macbeth | 1623 | [1533](https://www.gutenberg.org/ebooks/1533) | Public domain in the USA |
| | | The Tempest | 1623 | [1540](https://www.gutenberg.org/ebooks/1540) | Public domain in the USA |
| Edgar Allan Poe | 1849 | Works, volume 1 | tales of 1833 to 1850 | [2147](https://www.gutenberg.org/ebooks/2147) | Public domain in the USA |
| | | Works, volume 2 | tales of 1833 to 1850 | [2148](https://www.gutenberg.org/ebooks/2148) | Public domain in the USA |

## What we checked

- **In the United States:** Project Gutenberg lists all 12 as public domain.
- **Elsewhere:** most countries protect a work until 50 to 70 years after its author's death, and the longest general term we know of is 100. The last of the five died in 1910.
  Project Gutenberg states the status for the United States only. For other countries we rely on these dates.
- **Only the author's words.** Some of these editions have introductions, notes and captions by other people, such as George Saintsbury's preface to *Pride and Prejudice*.
  Each text starts at the author's first line, and illustrations, captions, stage directions and speakers' names are cut. We searched the results for editors' names,
  copyright lines and Gutenberg's notices, and found none.
- **It can be repeated.** [`scripts/fetch_public_domain.py`](scripts/fetch_public_domain.py) holds this same list and downloads nothing else. Running it again gave identical files. A test
  fails if the script and this page name different books, or if the repository holds a font of anyone else.

## What else went into the fonts

Phrases only stand out against other text. These texts are compared with the authors, and are not presented as theirs:

- the other four authors, from the same list;
- everyday English from [Dolly 15k](https://huggingface.co/datasets/databricks/databricks-dolly-15k), under [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/);
- AI prose from [Cosmopedia](https://huggingface.co/datasets/HuggingFaceTB/cosmopedia-100k), under [Apache 2.0](baseline/LICENSE-Apache-2.0.txt), and short AI texts written for this project.

[`baseline/SOURCES.md`](baseline/SOURCES.md) has the details. The fonts and skills hold words, short phrases and counts, and none of the books' text. The playground also shows one short excerpt by each author.

No model was trained, and no language model was called to make these fonts. The messages rewritten with the skills were written by Claude and are not by the authors.
Neither Project Gutenberg nor anyone connected with the authors has endorsed this project.

## The letter shapes

They come from [Inter](https://github.com/rsms/inter) and [JetBrains Mono](https://github.com/JetBrains/JetBrainsMono), under the SIL Open Font License, which allows changed versions.
The four lists on the home page use [Hanken Grotesk](https://github.com/marcologous/hanken-grotesk), [Onest](https://github.com/simpals/onest), [Geist Mono](https://github.com/vercel/geist-font) and
[Gabarito](https://github.com/naipefoundry/gabarito), under the same licence. None of the six reserves its name. The licence is beside the fonts in [`docs/fonts/`](docs/fonts) and in every skill download.

## Your own fonts

What you put into `--preset author` is up to you: use your own writing, or texts you have the right to use. Nothing is uploaded.
