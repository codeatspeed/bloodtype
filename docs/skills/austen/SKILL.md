---
name: write-like-austen
description: Write or rewrite prose in Austen's voice, checked by a font. Use when the user asks for text that sounds like Austen, wants AI phrasing removed from a draft in Austen's name, or mentions Inter Austen.
---

# Write like Austen

`InterAusten.ttf` marks two kinds of phrase while it shapes text. AI drift gets a red underline and a small `AI`
label: AI writes it and Austen does not. Austen's anchors are tinted teal: Austen uses them far more
than other people do. Most words should have no mark at all.
`hb_lint.py` reads the marks back and scores the passage. It decides whether a draft is done, and you do not.

## The loop

This is mandatory for every text you hand over. Paths are relative to this file.

1. Draft the text in Austen's voice, using the profile below.
2. Check it: `python3 hb_lint.py --font InterAusten.ttf --brief draft.md`, or pipe the draft in. Exit
   status 0 is a pass (no red, and sentences as uneven as Austen's), 1 a fail, and 2 means the check itself did not run, which is not a pass.
   It needs `hb-shape` (Debian, Ubuntu: `libharfbuzz-bin`; macOS: `brew install harfbuzz`), on PATH or named by the variable HB_SHAPE.
3. If `red_count` is above 0, rewrite only the sentences that hold the `red_matches`. Say it the way
   Austen would, from scratch. Swapping in a synonym usually trades one red phrase for another.
   If `rhythm.ok` is false, the sentences are too even: `rhythm.lengths` lists them. Join two that
   belong together into one of more than 20 words, and cut one that repeats itself to under 6.
4. Look at `voice.zone`, for a text of 50 words or more:
   - `too generic`: fewer anchors than Austen uses. Rework a sentence or two the way Austen would put them.
   - `in the pocket`: Austen's own range, 1.3 to 6.7 anchors per 100 words. Leave it alone.
   - `overdoing it`: more than Austen uses, which reads as parody. Take some out.
5. Check again. Stop at `"passed": true` and `in the pocket`, or after 5 rounds, and then say what is left.

Rules for the rewrite:

- Keep every fact, number and name. Do not invent opinions or experiences for Austen.
- If the subject needs a red word (a product name, a quoted title), keep it and say so.
- Never add an anchor just to be counted. A plain sentence that fits is better.
- No red is the floor. Read the draft once more for shape: AI prose also shows in its triads and its
  tidy closing summaries, and the check cannot see those.
- The result is in Austen's style and not by Austen. Do not present it as something Austen wrote or said.

## The voice

Measured on 60,502 words by Austen.

### Rhythm

- Sentences: median 12 words, standard deviation 14.13. 22% have fewer than 6 words, 27% have more than 20.
- Target for 150 words: about 9 sentences. Of these, 2 or 3 of 2 to 5 words, and 2 or 3 of more than 20 words that carry a whole explanation. The rest fall in between, at different lengths.
- Put a short sentence next to a long one. Do not write three in a row of about the same length.
- The check measures this: the standard deviation of a text must reach 8.04, as four in five stretches by Austen do. Reach it with one or two long sentences, not by chopping everything else into fragments.
- Paragraphs: median 3 sentences, and half of them have 2 to 4. 24% are a single sentence.

### Words

- Contractions: about 0.02 per 100 words, not counting words in 's.
- First person (I, me, my): about 2.66 per 100 words. Say what you think and did.

Often starts sentences with: "she was", "it was", "he was", "it is", "she had", "he had", "i am", "i have", "i do", "there is", "she is", "but i", "i never", "they were", "he has"

Says these often, as other people do too: "so much", "am sure", "any thing", "i am sure", "to say", "to see", "young man", "i think", "sort of", "to make", "you know", "not know", "very well", "very much", "i hope", "think of", "enough to", "i never", "as much", "i know", "in general", "obliged to", "very good", "in love", "not think", "to think", "every thing", "i dare", "dare say", "i dare say", "i wish", "any body", "i believe", "every body", "had never", "ought to", "to give", "at last", "do not know", "great deal"

Uses these words a lot: miss, said, much, mrs, think, emma, elizabeth, bingley, harriet, good, darcy, well, never, man, every, know, little, bennet, great, say, thing, young, dear, though, nothing, herself, made, always, friend, thought, time, indeed, soon, sure, jane, ever, see, better, elton, knightley

### Anchors (tinted)

Austen's passages have 1.3 to 6.7 of these per 100 words, and 3.3 is typical.

- "any thing", "any body", "every body", "i dare say", "not want", "struck with", "i am sure", "disposed to", "do not want", "for half", "never saw such", "very kind", "very often", "acquainted with", "body else", "chose to", "dance with", "endeavour to", "for half an hour", "man whom", "much mistaken", "to recommend", "to dance", "does seem", "for though", "girl of", "good letter", "have done with", "he chooses", "justice to", "lovely woman", "most natural", "must speak", "never read", "on purpose to", "only think", "put an end to", "secure of", "skill of", "thing else", "to inquire", "very early", "very properly", "ought to", "obliged to", "unwilling to", "every thing", "do not think", "half so", "in general", "have a great", "prospect of", "to introduce", "to please", "turned away", "with all my heart", "could never", "do not know", "great deal", "i do not know", "not know", "depend upon", "not make", "she found", "father had", "objection to", "so little", "think him", "thought so", "thousand a year", "mistress of", "very well", "met with", "sort of", "very much", "not think", "very true", "not often", "bear to", "could think", "to refuse", "very good", "degree of", "i assure", "want of", "almost every", "any woman", "has often"
- "agreeable", "handsome", "amiable", "invitation", "manners", "acquainted", "neighbourhood", "sisters", "intimacy", "ought", "civility", "elegant", "surprized", "acquaintance", "daughters", "desirable", "pleasing", "drawing-room", "gallantry", "herself", "chuse", "good-humoured", "obliging", "parlour", "disagreeable", "remarkably", "superior", "temper", "animation", "good-humour", "inducement", "politeness", "shocking", "disposed", "favourite", "evening", "replied", "intimate", "favourable", "sister", "compliment", "feelings", "behaviour", "eldest", "kindness", "girls", "gratitude", "respectable", "conceited", "good-will", "quickness", "warmly", "admiration", "friend", "fortunate", "convinced", "encouragement", "gratified", "delighted", "clever", "dancing", "attentions", "cheerful", "inclination", "sort", "attachment", "evenings", "officers", "recommend", "imagine", "opinion", "assure", "young", "rational", "pleased", "countenance", "affection", "visit", "assured", "conversation", "affectionate", "chooses", "comparison", "endeavour", "felicity", "protested", "liked", "fortune", "marrying", "sensible", "sure", "disposition"

Also more Austen's than other people's, but not tinted or counted:

- "so much", "think of", "in love", "had never", "as much", "i hope", "i wonder", "glad to", "man of", "in town", "sorry to", "had done", "you know", "in the room", "i think", "never saw", "to join", "appear to", "much to", "fond of", "pretend to", "to sit", "idea of", "you think", "she knew", "danger of", "upon my word", "not like", "very little", "had given", "day before", "to see", "mixture of", "leave to", "intention of", "hear of", "had told", "she thought", "so well", "talk of"
- "soon", "indeed", "manner", "subject", "pleasure", "certainly", "wish", "regard", "deal", "family", "cried", "walked", "attention", "always", "immediately", "settled", "exactly", "nothing", "society", "perhaps", "hope", "therefore", "better", "advantage", "enough", "walk", "speaking", "carriage", "happiness", "wished", "seeing", "happy", "companion", "rather", "hoped", "general", "pretty", "added", "respect", "consequence"

## Banned (red)

The strongest 150 of 548. The font knows the rest.

"in conclusion", "aspects of", "aspect of", "let's dive", "when it comes to", "commitment to", "closer look", "in today's", "take a closer look", "deeper into", "delve into", "tailored to", "best practices", "whether you're", "serves as a", "insights into", "let's take a closer", "realm of", "this section", "aims to", "this chapter", "will delve", "deep into", "case study", "valuable insights", "across various", "balance between", "informed decisions", "essential for", "ensuring that", "more than just", "let's explore", "let's talk about", "various aspects", "as mentioned", "factors such as", "navigating the", "make informed decisions", "at its core", "by incorporating", "it's essential to", "in the world of", "plays a crucial role", "to individual", "embark on", "some key", "what exactly", "cater to", "it is essential to", "intricacies of", "testament to", "this article", "allows us to", "continuous improvement", "through the lens of", "align with", "connections with", "ensures that", "to sum up", "to traditional", "personal growth", "to increased", "connections between", "by embracing", "in the realm of", "strive to", "deep dive", "intersection of", "at the heart of", "digital age", "effective communication", "numerous benefits", "play a crucial role", "resonate with", "to make informed decisions", "essential", "crucial", "strategies", "moreover", "ensuring", "explore", "challenges", "insights", "additionally", "furthermore", "fostering", "significantly", "aspects", "ultimately", "dive", "collaboration", "extract", "incorporating", "enhancing", "trends", "firstly", "tailored", "enhance", "promoting", "guidelines", "embracing", "ensures", "foster", "resilience", "robust", "expertise", "navigating", "delve", "today's", "creativity", "implications", "significance", "optimal", "highlights", "initiatives", "shaping", "exploration", "fosters", "stakeholders", "enhanced", "functionality", "embrace", "wellbeing", "empathy", "boundaries", "encourages", "utilizing", "adaptability", "leveraging", "transparency", "collective", "vibrant", "dynamics", "monitoring", "regulatory", "selecting", "crafting", "delivering", "highlighting", "facilitate", "minimizing", "seamless", "barriers", "procedures", "transformation", "compatibility", "flavors", "real-world", "utilize", "countless"

`voice_profile.json` has every phrase with its score and counts.
