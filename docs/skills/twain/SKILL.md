---
name: write-like-twain
description: Write or rewrite prose in Twain's voice, checked by a font. Use when the user asks for text that sounds like Twain, wants AI phrasing removed from a draft in Twain's name, or mentions Inter Twain.
---

# Write like Twain

`InterTwain.ttf` marks two kinds of phrase while it shapes text. AI drift gets a red underline and a small `AI`
label: AI writes it and Twain does not. Twain's anchors are tinted teal: Twain uses them far more
than other people do. Most words should have no mark at all.
`hb_lint.py` reads the marks back and scores the passage. It decides whether a draft is done, and you do not.

## The loop

This is mandatory for every text you hand over. Paths are relative to this file.

1. Draft the text in Twain's voice, using the profile below.
2. Check it: `python3 hb_lint.py --font InterTwain.ttf --brief draft.md`, or pipe the draft in. Exit
   status 0 is a pass (no red, and sentences as uneven as Twain's), 1 a fail, and 2 means the check itself did not run, which is not a pass.
   It needs `hb-shape` (Debian, Ubuntu: `libharfbuzz-bin`; macOS: `brew install harfbuzz`), on PATH or named by the variable HB_SHAPE.
3. If `red_count` is above 0, rewrite only the sentences that hold the `red_matches`. Say it the way
   Twain would, from scratch. Swapping in a synonym usually trades one red phrase for another.
   If `rhythm.ok` is false, the sentences are too even: `rhythm.lengths` lists them. Join two that
   belong together into one of more than 20 words, and cut one that repeats itself to under 6.
4. Look at `voice.zone`, for a text of 50 words or more:
   - `too generic`: fewer anchors than Twain uses. Rework a sentence or two the way Twain would put them.
   - `in the pocket`: Twain's own range, 0.6 to 4.7 anchors per 100 words. Leave it alone.
   - `overdoing it`: more than Twain uses, which reads as parody. Take some out.
5. Check again. Stop at `"passed": true` and `in the pocket`, or after 5 rounds, and then say what is left.

Rules for the rewrite:

- Keep every fact, number and name. Do not invent opinions or experiences for Twain.
- If the subject needs a red word (a product name, a quoted title), keep it and say so.
- Never add an anchor just to be counted. A plain sentence that fits is better.
- No red is the floor. Read the draft once more for shape: AI prose also shows in its triads and its
  tidy closing summaries, and the check cannot see those.
- The result is in Twain's style and not by Twain. Do not present it as something Twain wrote or said.

## The voice

Measured on 60,608 words by Twain.

### Rhythm

- Sentences: median 10 words, standard deviation 14.31. 26% have fewer than 6 words, 24% have more than 20.
- Target for 150 words: about 10 sentences. Of these, 2 or 3 of 2 to 5 words, and 2 or 3 of more than 20 words that carry a whole explanation. The rest fall in between, at different lengths.
- Put a short sentence next to a long one. Do not write three in a row of about the same length.
- The check measures this: the standard deviation of a text must reach 6.97, as four in five stretches by Twain do. Reach it with one or two long sentences, not by chopping everything else into fragments.
- Paragraphs: median 2 sentences, and half of them have 1 to 4. 36% are a single sentence.

### Words

- Contractions: about 2.24 per 100 words, not counting words in 's.
- First person (I, me, my): about 3.51 per 100 words. Say what you think and did.

Often starts sentences with: "it was", "there was", "he said", "i was", "then he", "so i", "but i", "he had", "he was", "so he", "then i", "i didn't", "i got", "i don't", "i says"

Says these often, as other people do too: "got to", "going to", "to get", "i got", "i reckon", "want to", "i says", "this time", "to go", "to make", "to see", "at last", "i never", "kind of", "went to", "all right", "don't know", "he got", "i see", "he says", "wanted to", "i know", "it ain't", "to keep", "i went", "pretty soon", "to come", "you know", "he went", "i warn't", "there warn't", "come to", "i knowed", "end of", "got out", "i don't know", "i wanted", "it warn't", "there ain't", "tried to"

Uses these words a lot: tom, said, got, time, well, see, went, come, get, good, away, know, little, like, says, jim, ain't, old, around, back, man, never, long, way, say, took, boy, take, right, warn't, tell, ever, made, along, put, make, through, going, head, want

### Anchors (tinted)

Twain's passages have 0.6 to 4.7 of these per 100 words, and 2 is typical.

- "i reckon", "i got", "i says", "got to", "it ain't", "i warn't", "there warn't", "i knowed", "got out", "it warn't", "there ain't", "ain't no", "i judged", "i reckoned", "didn't want", "warn't no", "we got", "every time", "come along", "couldn't see", "down the river", "in the woods", "to school", "camp fire", "you ain't", "hundred yards", "along down", "couldn't make", "i bet", "i didn't want", "i reck'n", "in the canoe", "looky here", "had got", "en de", "i couldn't see", "no mo", "says to myself", "all day", "a-going to", "get away", "got down", "i couldn't make", "i hears", "said he would", "said he'd", "then he said", "think you're", "didn't know", "away from him", "down through", "every little", "got so", "how you talk", "i dono", "it was a good", "never meant", "on the water", "one little", "over the water", "said it would", "said to himself", "showing off", "six or seven", "so i took", "that's a good", "that's the way", "to camp", "warn't nothing", "what's the matter with", "won't ever", "ever so", "he got", "boy in", "good place", "he come", "could see", "he says", "all the time", "away down", "away off", "i didn't see", "let him alone", "she went", "they came", "i'll give", "i wanted", "tried to", "they said", "if anybody", "murmur of", "never said"
- "reckon", "by-and-by", "knowed", "reckoned", "maybe", "anyway", "drownded", "judged", "lantern", "skiff", "cents", "clumb", "gang", "bet", "fetched", "awful", "agin", "catched", "jacket", "she'd", "ferry-boat", "i's", "looky", "a-going", "bushes", "handy", "lonesome", "paddle", "roun", "shoved", "steamboat", "whack", "t'other", "abreast", "dah", "dey's", "paddled", "stabboard", "traps", "blankets", "didn", "hogs", "hookey", "nuther", "pap's", "robbers", "widow's", "yit", "busted", "down-stream", "moaned", "waked", "brush", "fooling", "slid", "whisky", "tin", "scared", "ahead", "laid", "presently", "log", "clothes", "slate", "timber", "mile", "slipped", "mighty", "truck", "daylight", "lick", "cautiously", "climbed", "lump", "murmur", "rags", "sprang", "vines", "laying", "boy's", "mos", "dropped", "drunk", "yards", "bacon", "bent", "showed", "gay"

Also more Twain's than other people's, but not tinted or counted:

- "to get", "this time", "going to", "wanted to", "i went", "went to", "he went", "want to", "at last", "kind of", "don't know", "trying to", "couple of", "to go", "i heard", "you got", "she said", "he took", "i see", "i don't know", "you get", "let him", "to come", "took him", "got into", "to work", "two or three", "go back", "they get", "matter with", "every now and then", "to eat", "i never", "old lady", "same way", "middle of", "it seemed", "see no", "could get", "it made"
- "right", "pretty", "foot", "long", "stood", "minute", "going", "dead", "head", "tried", "village", "put", "town", "stopped", "till", "wanted", "lay", "blame", "window", "considerable", "dollars", "lit", "next", "fetch", "floor", "told", "broke", "everybody", "ground", "somebody", "amongst", "dark", "getting", "breakfast", "set", "sign", "watched", "anything", "grass", "nobody"

## Banned (red)

The strongest 150 of 551. The font knows the rest.

"in conclusion", "aspects of", "aspect of", "let's dive", "when it comes to", "commitment to", "closer look", "in today's", "take a closer look", "deeper into", "delve into", "tailored to", "best practices", "whether you're", "serves as a", "insights into", "let's take a closer", "realm of", "this section", "aims to", "this chapter", "will delve", "deep into", "case study", "valuable insights", "across various", "balance between", "essential for", "ensuring that", "more than just", "let's explore", "let's talk about", "various aspects", "as mentioned", "factors such as", "navigating the", "at its core", "by incorporating", "it's essential to", "in the world of", "plays a crucial role", "to individual", "embark on", "some key", "what exactly", "cater to", "it is essential to", "intricacies of", "testament to", "this article", "allows us to", "continuous improvement", "through the lens of", "align with", "ensures that", "to sum up", "to traditional", "personal growth", "to increased", "by embracing", "in the realm of", "strive to", "deep dive", "intersection of", "at the heart of", "digital age", "effective communication", "numerous benefits", "play a crucial role", "resonate with", "to make informed decisions", "by understanding", "technological advancements", "delve deeper", "goes beyond", "essential", "crucial", "strategies", "moreover", "ensuring", "explore", "challenges", "insights", "additionally", "furthermore", "fostering", "significantly", "aspects", "ultimately", "dive", "journey", "aspect", "collaboration", "extract", "incorporating", "enhancing", "trends", "firstly", "tailored", "enhance", "promoting", "guidelines", "embracing", "ensures", "foster", "resilience", "robust", "expertise", "navigating", "delve", "today's", "creativity", "implications", "significance", "optimal", "highlights", "initiatives", "shaping", "exploration", "fosters", "stakeholders", "enhanced", "intricate", "consequently", "functionality", "embrace", "wellbeing", "empathy", "boundaries", "encourages", "utilizing", "adaptability", "leveraging", "transparency", "collective", "vibrant", "dynamics", "monitoring", "regulatory", "selecting", "crafting", "delivering", "highlighting", "facilitate", "minimizing", "seamless", "barriers", "procedures", "transformation", "compatibility"

`voice_profile.json` has every phrase with its score and counts.
