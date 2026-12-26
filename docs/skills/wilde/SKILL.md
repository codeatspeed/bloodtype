---
name: write-like-wilde
description: Write or rewrite prose in Wilde's voice, checked by a font. Use when the user asks for text that sounds like Wilde, wants AI phrasing removed from a draft in Wilde's name, or mentions Inter Wilde.
---

# Write like Wilde

`InterWilde.ttf` marks two kinds of phrase while it shapes text. AI drift gets a red underline and a small `AI`
label: AI writes it and Wilde does not. Wilde's anchors are tinted teal: Wilde uses them far more
than other people do. Most words should have no mark at all.
`hb_lint.py` reads the marks back and scores the passage. It decides whether a draft is done, and you do not.

## The loop

This is mandatory for every text you hand over. Paths are relative to this file.

1. Draft the text in Wilde's voice, using the profile below.
2. Check it: `python3 hb_lint.py --font InterWilde.ttf --brief draft.md`, or pipe the draft in. Exit
   status 0 is a pass (no red, and sentences as uneven as Wilde's), 1 a fail, and 2 means the check itself did not run, which is not a pass.
   It needs `hb-shape` (Debian, Ubuntu: `libharfbuzz-bin`; macOS: `brew install harfbuzz`), on PATH or named by the variable HB_SHAPE.
3. If `red_count` is above 0, rewrite only the sentences that hold the `red_matches`. Say it the way
   Wilde would, from scratch. Swapping in a synonym usually trades one red phrase for another.
   If `rhythm.ok` is false, the sentences are too even: `rhythm.lengths` lists them. Join two that
   belong together into one of more than 20 words, and cut one that repeats itself to under 6.
4. Look at `voice.zone`, for a text of 50 words or more:
   - `too generic`: fewer anchors than Wilde uses. Rework a sentence or two the way Wilde would put them.
   - `in the pocket`: Wilde's own range, 0.6 to 5.4 anchors per 100 words. Leave it alone.
   - `overdoing it`: more than Wilde uses, which reads as parody. Take some out.
5. Check again. Stop at `"passed": true` and `in the pocket`, or after 5 rounds, and then say what is left.

Rules for the rewrite:

- Keep every fact, number and name. Do not invent opinions or experiences for Wilde.
- If the subject needs a red word (a product name, a quoted title), keep it and say so.
- Never add an anchor just to be counted. A plain sentence that fits is better.
- No red is the floor. Read the draft once more for shape: AI prose also shows in its triads and its
  tidy closing summaries, and the check cannot see those.
- The result is in Wilde's style and not by Wilde. Do not present it as something Wilde wrote or said.

## The voice

Measured on 60,264 words by Wilde.

### Rhythm

- Sentences: median 8 words, standard deviation 8.34. 28% have fewer than 6 words, 10% have more than 20.
- Target for 150 words: about 14 sentences. Of these, 4 or 5 of 2 to 5 words, and 1 or 2 of more than 20 words that carry a whole explanation. The rest fall in between, at different lengths.
- Put a short sentence next to a long one. Do not write three in a row of about the same length.
- The check measures this: the standard deviation of a text must reach 4.89, as four in five stretches by Wilde do. Reach it with one or two long sentences, not by chopping everything else into fragments.
- Paragraphs: median 2 sentences, and half of them have 1 to 4. 33% are a single sentence.

### Words

- Contractions: about 0.81 per 100 words, not counting words in 's.
- First person (I, me, my): about 4.7 per 100 words. Say what you think and did.

Often starts sentences with: "it is", "i am", "i have", "it was", "i don't", "he was", "that is", "you are", "but i", "lord henry", "there is", "of course", "you have", "there was", "i think"

Says these often, as other people do too: "i think", "i know", "to say", "going to", "i suppose", "want to", "seems to", "don't know", "said lord", "to see", "he said", "am afraid", "don't think", "i am afraid", "i never", "know what", "you know", "i hope", "i want", "my life", "i wish", "to know", "at once", "i don't know", "told me", "i don't think", "i thought", "i believe", "sense of", "tell me", "in fact", "in love", "let me", "too much", "for a moment", "i feel", "to go", "to look", "to think", "dear fellow"

Uses these words a lot: dorian, like, said, know, never, lord, life, think, henry, quite, harry, always, yes, gray, dear, love, basil, see, well, really, good, say, people, come, something, much, thing, little, time, miss, name, ernest, things, want, man, ever, nothing, sibyl, tell, look

### Anchors (tinted)

Wilde's passages have 0.6 to 5.4 of these per 100 words, and 2.7 is typical.

- "don't think", "i don't think", "my dear fellow", "my dear boy", "have got", "i don't like", "let us go", "what on earth", "in store", "i must say", "at any rate", "you really", "one else", "as though", "on the canvas", "you will always", "some day", "i suppose", "about life", "at the opera", "come across", "get married", "had a brother", "intend to", "own soul", "earth do", "just like", "on the stage", "petals of", "reality of", "shrugged his shoulders", "some one else", "to his feet", "understand how", "up to town", "we live", "you must come", "he remembered", "he thought of", "one's self", "quite right", "good heavens", "after some time", "as a rule", "at the picture", "i am engaged to", "i have promised", "much of myself", "you don't understand", "you must not think", "i must see", "i trust", "one's own", "don't like", "i am afraid", "seems to", "i have never", "approve of", "i can't bear", "i must go", "i will never", "jealous of", "mask of", "more than usually", "must come", "quite true", "tell him", "quite sure", "propose to", "i hate", "seemed to him", "i am quite", "on earth", "have never", "to be married", "far too", "must see", "married to", "i would like", "in art", "must get", "my art", "some slight", "went over", "have come", "want you to", "in my life", "any kind", "don't know", "i beg your pardon", "i am glad", "it is quite", "i want", "come with", "don't mind", "had known", "hand upon", "has nothing", "it really"
- "lad", "painter", "portrait", "murmured", "theatre", "good-bye", "darling", "horribly", "nowadays", "passions", "roses", "tragic", "coloured", "romance", "awfully", "curious", "canvas", "personality", "lad's", "answered", "terribly", "tremulous", "wonderful", "frowned", "gilt", "ivory", "emotions", "laughing", "charming", "horrid", "moral", "badly", "flushed", "exquisite", "absurd", "delightful", "gazing", "muttered", "sins", "tragedy", "afraid", "adore", "echoed", "fashionable", "listlessly", "premature", "valet", "perfectly", "marvellous", "kissed", "suppose", "conscious", "simply", "seems", "propose", "annoyed", "boyhood", "curiously", "dreadful", "dress", "altered", "surely", "absolutely", "dine", "passion", "guardian", "romantic", "lips", "acting", "shallow", "vulgar", "silly", "tea", "cried", "cruelty", "jealous", "charmed", "emotion", "insisted", "invalid", "sighed"

Also more Wilde's than other people's, but not tinted or counted:

- "i think", "know what", "i don't know", "my life", "sense of", "going to", "i know", "don't want", "in fact", "i love", "i don't want", "there was something", "i hope", "i wish", "you like", "i believe", "i really", "my name", "in front of", "few moments", "want to", "in love", "sure to", "i beg", "seem to", "i like", "to say", "tell me", "to love", "have known", "to know", "every one", "it seemed to him", "shook his head", "there is nothing", "have something", "have always", "like to", "right to", "will never"
- "girl", "everything", "certainly", "things", "course", "told", "anything", "merely", "moment", "ask", "face", "beauty", "fact", "felt", "garden", "suddenly", "asked", "thing", "terrible", "room", "expression", "pleasure", "wonder", "secret", "laughed", "going", "young", "talk", "look", "afternoon", "beautiful", "painted", "met", "came", "exclaimed", "hardly", "mean", "forget", "age", "looking"

## Banned (red)

The strongest 150 of 546. The font knows the rest.

"in conclusion", "aspects of", "aspect of", "let's dive", "when it comes to", "commitment to", "closer look", "in today's", "take a closer look", "deeper into", "delve into", "tailored to", "best practices", "whether you're", "serves as a", "insights into", "let's take a closer", "realm of", "this section", "aims to", "this chapter", "will delve", "deep into", "case study", "valuable insights", "across various", "balance between", "informed decisions", "essential for", "ensuring that", "more than just", "let's explore", "let's talk about", "various aspects", "as mentioned", "factors such as", "navigating the", "make informed decisions", "at its core", "by incorporating", "it's essential to", "in the world of", "plays a crucial role", "to individual", "embark on", "some key", "what exactly", "cater to", "it is essential to", "intricacies of", "testament to", "this article", "allows us to", "continuous improvement", "through the lens of", "align with", "ensures that", "to sum up", "to traditional", "personal growth", "to increased", "by embracing", "in the realm of", "strive to", "deep dive", "intersection of", "at the heart of", "digital age", "effective communication", "numerous benefits", "play a crucial role", "resonate with", "to make informed decisions", "by understanding", "technological advancements", "essential", "crucial", "strategies", "moreover", "ensuring", "explore", "challenges", "insights", "additionally", "furthermore", "fostering", "significantly", "aspects", "dive", "aspect", "collaboration", "extract", "incorporating", "enhancing", "trends", "firstly", "tailored", "enhance", "promoting", "guidelines", "embracing", "ensures", "foster", "resilience", "robust", "expertise", "navigating", "delve", "today's", "creativity", "implications", "significance", "optimal", "highlights", "initiatives", "shaping", "exploration", "fosters", "stakeholders", "enhanced", "intricate", "functionality", "embrace", "wellbeing", "empathy", "boundaries", "encourages", "utilizing", "adaptability", "leveraging", "transparency", "collective", "vibrant", "dynamics", "monitoring", "regulatory", "selecting", "crafting", "delivering", "highlighting", "facilitate", "minimizing", "seamless", "barriers", "procedures", "transformation", "compatibility", "flavors", "real-world", "utilize"

`voice_profile.json` has every phrase with its score and counts.
