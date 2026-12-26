---
name: write-like-poe
description: Write or rewrite prose in Poe's voice, checked by a font. Use when the user asks for text that sounds like Poe, wants AI phrasing removed from a draft in Poe's name, or mentions Inter Poe.
---

# Write like Poe

`InterPoe.ttf` marks two kinds of phrase while it shapes text. AI drift gets a red underline and a small `AI`
label: AI writes it and Poe does not. Poe's anchors are tinted teal: Poe uses them far more
than other people do. Most words should have no mark at all.
`hb_lint.py` reads the marks back and scores the passage. It decides whether a draft is done, and you do not.

## The loop

This is mandatory for every text you hand over. Paths are relative to this file.

1. Draft the text in Poe's voice, using the profile below.
2. Check it: `python3 hb_lint.py --font InterPoe.ttf --brief draft.md`, or pipe the draft in. Exit
   status 0 is a pass (no red, and sentences as uneven as Poe's), 1 a fail, and 2 means the check itself did not run, which is not a pass.
   It needs `hb-shape` (Debian, Ubuntu: `libharfbuzz-bin`; macOS: `brew install harfbuzz`), on PATH or named by the variable HB_SHAPE.
3. If `red_count` is above 0, rewrite only the sentences that hold the `red_matches`. Say it the way
   Poe would, from scratch. Swapping in a synonym usually trades one red phrase for another.
   If `rhythm.ok` is false, the sentences are too even: `rhythm.lengths` lists them. Join two that
   belong together into one of more than 20 words, and cut one that repeats itself to under 6.
4. Look at `voice.zone`, for a text of 50 words or more:
   - `too generic`: fewer anchors than Poe uses. Rework a sentence or two the way Poe would put them.
   - `in the pocket`: Poe's own range, 0.6 to 4 anchors per 100 words. Leave it alone.
   - `overdoing it`: more than Poe uses, which reads as parody. Take some out.
5. Check again. Stop at `"passed": true` and `in the pocket`, or after 5 rounds, and then say what is left.

Rules for the rewrite:

- Keep every fact, number and name. Do not invent opinions or experiences for Poe.
- If the subject needs a red word (a product name, a quoted title), keep it and say so.
- Never add an anchor just to be counted. A plain sentence that fits is better.
- No red is the floor. Read the draft once more for shape: AI prose also shows in its triads and its
  tidy closing summaries, and the check cannot see those.
- The result is in Poe's style and not by Poe. Do not present it as something Poe wrote or said.

## The voice

Measured on 61,013 words by Poe.

### Rhythm

- Sentences: median 19 words, standard deviation 19.38. 16% have fewer than 6 words, 45% have more than 20.
- Target for 150 words: about 7 sentences. Of these, 1 or 2 of 2 to 5 words, and 2 or 3 of more than 20 words that carry a whole explanation. The rest fall in between, at different lengths.
- Put a short sentence next to a long one. Do not write three in a row of about the same length.
- The check measures this: the standard deviation of a text must reach 9.03, as four in five stretches by Poe do. Reach it with one or two long sentences, not by chopping everything else into fragments.
- Paragraphs: median 3 sentences, and half of them have 2 to 5. 23% are a single sentence.

### Words

- Contractions: about 0.12 per 100 words, not counting words in 's.
- First person (I, me, my): about 3.47 per 100 words. Say what you think and did.

Often starts sentences with: "it was", "in the", "it is", "i was", "i had", "in this", "i now", "i have", "at length", "do you", "when i", "but this", "i did", "i knew", "in a"

Says these often, as other people do too: "at length", "to say", "to make", "seemed to", "part of", "surface of", "at least", "at once", "as well", "i found", "i say", "began to", "means of", "so much", "no doubt", "state of", "appeared to", "end of", "i felt", "i knew", "i thought", "less than", "my mind", "no means", "so far", "account of", "at first", "idea of", "in fact", "point of", "portion of", "bottom of", "impossible to", "in question", "no longer", "for example", "i made", "to take", "i said", "in the first"

Uses these words a lot: said, great, little, even, say, made, much, time, matter, well, however, found, first, thus, whole, through, far, length, three, although, man, never, like, still, balloon, moon, indeed, earth, mind, seemed, day, every, long, thought, course, make, nearly, nothing, good, car

### Anchors (tinted)

Poe's passages have 0.6 to 4 of these per 100 words, and 1.3 is typical.

- "at length", "surface of", "in proportion", "in regard to", "at all events", "in proportion to", "in the meantime", "not fail to", "did not fail to", "feet in", "consideration of", "from the earth", "i perceived", "i threw", "in supposing", "i began", "action of", "endeavored to", "first instance", "i soon", "inhabitants of", "limits of", "my great", "rays of", "this nature", "above the surface", "dis here", "four feet", "i gazed", "i reflected", "my departure", "possessed of", "rate of ascent", "to the northward", "vicinity of", "within the chamber", "within the limits of", "i began to", "mass of", "nature of", "angle of", "i still", "in a state", "necessity of", "purposes of", "portion of", "belt of", "in other words", "no inconsiderable", "one hundred", "with the exception", "rate of", "i presume", "appeared to", "impossible to", "led me to", "matters of", "on my part", "three feet", "not the slightest", "rim of", "account of", "my friend", "quantity of"
- "diameter", "apparatus", "attained", "velocity", "length", "prodigious", "occasioned", "perceived", "respiration", "ballast", "rapidity", "beneath", "possessed", "experiment", "nevertheless", "abyss", "ascertained", "arose", "ascension", "endeavored", "slightest", "ascended", "barometer", "difficulty", "condenser", "departure", "foam", "singular", "distinctness", "fastened", "headlong", "hurricane", "identical", "interior", "terrified", "apparently", "eastward", "uneasiness", "proceeded", "condensation", "enveloped", "especial", "lustre", "startling", "conception", "intense", "interval", "smack", "circular", "hitherto", "premises", "intervals", "sufficient", "bodies", "deposited", "remarkable", "latter", "portion", "afterward", "agitation", "amid", "ascent", "creditors", "drawer", "precise", "voyage", "altogether", "apparent", "vast", "elevation", "contents", "precisely", "nearly", "proportion", "astronomy", "scrutiny", "unaccountable", "descent", "although", "diminished", "conceived", "examination", "vicinity", "evident", "extreme", "farther", "rendered", "horizon", "labor", "comparatively", "peculiar", "condition", "endeavor", "overhead", "violently", "distance", "astronomers", "attempting", "attraction", "exertion"

Also more Poe's than other people's, but not tinted or counted:

- "i knew", "bottom of", "with great", "matter of", "my mind", "i felt", "i say", "in the first", "at once", "at first", "to say", "equal to", "about three", "my hand", "character of", "series of", "no longer", "at least", "idea of", "some little", "for several", "to and fro", "i made", "case of", "to place", "body of", "could make", "accordance with", "first place", "this matter", "air of", "line of", "in the end", "seemed to", "my eyes", "all things", "to render", "attempting to", "in motion", "to be seen"
- "even", "whole", "however", "far", "manner", "appeared", "bottom", "found", "o'clock", "appearance", "period", "finally", "mere", "minutes", "account", "doubt", "attempt", "scarcely", "spot", "beetle", "ocean", "impossible", "necessary", "immediately", "ordinary", "continued", "fact", "supposed", "visible", "escape", "entire", "seemed", "view", "means", "succeeded", "material", "perceive", "actually", "consideration", "extent"

## Banned (red)

The strongest 150 of 543. The font knows the rest.

"in conclusion", "aspects of", "aspect of", "let's dive", "when it comes to", "commitment to", "closer look", "in today's", "take a closer look", "deeper into", "delve into", "tailored to", "best practices", "whether you're", "serves as a", "insights into", "let's take a closer", "realm of", "this section", "aims to", "this chapter", "will delve", "deep into", "case study", "valuable insights", "across various", "balance between", "essential for", "ensuring that", "more than just", "let's explore", "let's talk about", "various aspects", "as mentioned", "factors such as", "navigating the", "at its core", "by incorporating", "it's essential to", "in the world of", "plays a crucial role", "to individual", "embark on", "some key", "what exactly", "cater to", "into the world of", "it is essential to", "intricacies of", "testament to", "this article", "allows us to", "continuous improvement", "through the lens of", "align with", "ensures that", "to sum up", "to traditional", "personal growth", "to increased", "by embracing", "in the realm of", "strive to", "deep dive", "intersection of", "at the heart of", "digital age", "effective communication", "numerous benefits", "play a crucial role", "resonate with", "to make informed decisions", "by understanding", "technological advancements", "delve deeper", "essential", "crucial", "strategies", "ensuring", "explore", "challenges", "insights", "additionally", "furthermore", "fostering", "significantly", "aspects", "dive", "aspect", "collaboration", "extract", "incorporating", "enhancing", "trends", "firstly", "tailored", "enhance", "promoting", "guidelines", "embracing", "ensures", "foster", "resilience", "robust", "expertise", "navigating", "delve", "today's", "creativity", "implications", "significance", "optimal", "highlights", "initiatives", "shaping", "exploration", "fosters", "stakeholders", "enhanced", "intricate", "functionality", "wellbeing", "empathy", "boundaries", "encourages", "utilizing", "adaptability", "leveraging", "transparency", "collective", "vibrant", "dynamics", "monitoring", "regulatory", "selecting", "crafting", "delivering", "highlighting", "facilitate", "minimizing", "seamless", "barriers", "procedures", "transformation", "compatibility", "flavors", "real-world", "utilize", "countless", "perspectives"

`voice_profile.json` has every phrase with its score and counts.
