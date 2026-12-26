---
name: write-like-shakespeare
description: Write or rewrite prose in Shakespeare's voice, checked by a font. Use when the user asks for text that sounds like Shakespeare, wants AI phrasing removed from a draft in Shakespeare's name, or mentions Inter Shakespeare.
---

# Write like Shakespeare

`InterShakespeare.ttf` marks two kinds of phrase while it shapes text. AI drift gets a red underline and a small `AI`
label: AI writes it and Shakespeare does not. Shakespeare's anchors are tinted teal: Shakespeare uses them far more
than other people do. Most words should have no mark at all.
`hb_lint.py` reads the marks back and scores the passage. It decides whether a draft is done, and you do not.

## The loop

This is mandatory for every text you hand over. Paths are relative to this file.

1. Draft the text in Shakespeare's voice, using the profile below.
2. Check it: `python3 hb_lint.py --font InterShakespeare.ttf --brief draft.md`, or pipe the draft in. Exit
   status 0 is a pass (no red, and sentences as uneven as Shakespeare's), 1 a fail, and 2 means the check itself did not run, which is not a pass.
   It needs `hb-shape` (Debian, Ubuntu: `libharfbuzz-bin`; macOS: `brew install harfbuzz`), on PATH or named by the variable HB_SHAPE.
3. If `red_count` is above 0, rewrite only the sentences that hold the `red_matches`. Say it the way
   Shakespeare would, from scratch. Swapping in a synonym usually trades one red phrase for another.
   If `rhythm.ok` is false, the sentences are too even: `rhythm.lengths` lists them. Join two that
   belong together into one of more than 20 words, and cut one that repeats itself to under 6.
4. Look at `voice.zone`, for a text of 50 words or more:
   - `too generic`: fewer anchors than Shakespeare uses. Rework a sentence or two the way Shakespeare would put them.
   - `in the pocket`: Shakespeare's own range, 0.6 to 5.4 anchors per 100 words. Leave it alone.
   - `overdoing it`: more than Shakespeare uses, which reads as parody. Take some out.
5. Check again. Stop at `"passed": true` and `in the pocket`, or after 5 rounds, and then say what is left.

Rules for the rewrite:

- Keep every fact, number and name. Do not invent opinions or experiences for Shakespeare.
- If the subject needs a red word (a product name, a quoted title), keep it and say so.
- Never add an anchor just to be counted. A plain sentence that fits is better.
- No red is the floor. Read the draft once more for shape: AI prose also shows in its triads and its
  tidy closing summaries, and the check cannot see those.
- The result is in Shakespeare's style and not by Shakespeare. Do not present it as something Shakespeare wrote or said.

## The voice

Measured on 60,332 words by Shakespeare.

### Rhythm

- Sentences: median 8 words, standard deviation 13.05. 36% have fewer than 6 words, 17% have more than 20.
- Target for 150 words: about 12 sentences. Of these, 4 or 5 of 2 to 5 words, and 2 or 3 of more than 20 words that carry a whole explanation. The rest fall in between, at different lengths.
- Put a short sentence next to a long one. Do not write three in a row of about the same length.
- The check measures this: the standard deviation of a text must reach 6.7, as four in five stretches by Shakespeare do. Reach it with one or two long sentences, not by chopping everything else into fragments.
- Paragraphs: median 1 sentence, and half of them have 1 to 2. 58% are a single sentence.

### Words

- Contractions: about 2.08 per 100 words, not counting words in 's.
- First person (I, me, my): about 4.92 per 100 words. Say what you think and did.

Often starts sentences with: "i am", "i have", "i will", "my lord", "this is", "do you", "i do", "it is", "what is", "give me", "i would", "if thou", "you are", "how now", "i pray"

Says these often, as other people do too: "thou art", "i know", "if thou", "thou hast", "give me", "i pray", "let me", "art thou", "tell me", "to make", "i say", "my good", "come to", "my father", "my heart", "he hath", "i saw", "thou wilt", "to th", "i think", "in thy", "let us", "so much", "thou dost", "thou shalt", "go to", "have done", "know not", "speak to", "to hear", "as thou", "hast thou", "have seen", "i see", "my daughter", "my dear", "to thy", "you know", "dost thou", "good lord"

Uses these words a lot: thou, thy, thee, good, lord, come, love, hath, like, sir, well, man, say, tis, make, let, know, speak, give, night, time, art, king, romeo, take, much, tell, see, hear, father, look, think, made, done, eyes, death, heart, heaven, fair, doth

### Anchors (tinted)

Shakespeare's passages have 0.6 to 5.4 of these per 100 words, and 2.7 is typical.

- "thou art", "if thou", "thou hast", "i pray", "art thou", "my good", "he hath", "thou wilt", "to th", "in thy", "thou shalt", "know not", "as thou", "hast thou", "to thy", "wilt thou", "my good lord", "thou didst", "thou not", "thee to", "thou canst", "to thee", "what thou", "i warrant", "thy love", "hath made", "this night", "thou wast", "tis not", "i prithee", "i thank", "with thy", "get thee", "good my lord", "thee in", "upon thy", "when thou", "at thy", "for thou", "for thy", "go with me", "good morrow", "hath not", "how thou", "see thee", "speak not", "thou hadst", "thou mayst", "thy face", "wouldst thou", "have thee", "i charge", "i do beseech", "thee speak", "thou beest", "thy father", "will speak", "follow thee", "for thee", "it hath", "mine uncle", "shall make", "than thou", "thou cam'st", "thou have", "thou must", "thy good", "thy hand", "thy head", "tis time", "told thee", "what says", "where thou"
- "doth", "ere", "dost", "thine", "heaven", "o'er", "nay", "foul", "tonight", "hither", "shalt", "didst", "hark", "is't", "bloody", "brave", "woe", "hell", "prithee", "thyself", "canst", "unto", "withal", "anon", "kill'd", "ne'er", "on't", "wherefore", "beseech", "fie", "isle", "sometime", "twere", "tyrant", "wast", "bid", "call'd", "damned", "oft", "hadst", "valiant", "whence", "yea", "obey", "adieu", "aught", "cam'st", "e'er", "fain", "gainst", "kinsman", "lov'd", "scorn", "warrant", "commend", "dew", "drown'd", "honour'd", "perchance", "pronounce", "wench", "where's", "drown", "weep", "blows", "murder'd", "quoth", "twixt", "valour", "feast", "mortal", "damn'd", "heed", "in't", "methinks", "ministers", "perform'd", "play'd", "rouse", "scape", "sleeps", "sovereign", "to't", "treason", "turn'd", "writ", "noble", "hence", "airy", "all's", "amaz'd", "chide", "e'en", "gall", "humbly", "in's", "inclin'd", "know'st", "look'd", "receiv'd"

Also more Shakespeare's than other people's, but not tinted or counted:

- "my father", "speak to", "go with", "tell me", "i say", "even now", "my husband", "this island", "have seen", "i have seen", "i saw", "good friends", "out o", "my mother", "make us", "i take", "speak of", "at night", "no further", "with blood", "not speak", "back again", "my dearest", "come to", "this place", "to hide", "my son", "my breast", "my young", "in thee", "with thee", "shall find", "most like", "make me", "i fear", "they say", "say so", "every man", "my love", "not say"
- "let", "pray", "sweet", "give", "lie", "stand", "peace", "forth", "tongue", "hear", "comes", "grace", "strange", "queen", "lies", "show", "heart", "honour", "none", "true", "daughter", "honest", "master", "devil", "thus", "mark", "grief", "faith", "news", "leave", "fly", "spirit", "mistress", "worthy", "father's", "sorrow", "command", "haste", "ears", "bear"

## Banned (red)

The strongest 150 of 548. The font knows the rest.

"in conclusion", "aspects of", "aspect of", "let's dive", "when it comes to", "commitment to", "closer look", "in today's", "take a closer look", "deeper into", "delve into", "tailored to", "best practices", "whether you're", "serves as a", "insights into", "let's take a closer", "realm of", "this section", "aims to", "this chapter", "will delve", "deep into", "case study", "valuable insights", "across various", "balance between", "essential for", "ensuring that", "more than just", "let's explore", "let's talk about", "various aspects", "as mentioned", "factors such as", "navigating the", "at its core", "by incorporating", "it's essential to", "in the world of", "plays a crucial role", "to individual", "embark on", "some key", "what exactly", "cater to", "it is essential to", "intricacies of", "testament to", "this article", "allows us to", "continuous improvement", "through the lens of", "align with", "ensures that", "to sum up", "to traditional", "personal growth", "to increased", "by embracing", "in the realm of", "deep dive", "intersection of", "at the heart of", "digital age", "effective communication", "numerous benefits", "play a crucial role", "resonate with", "to make informed decisions", "by understanding", "technological advancements", "delve deeper", "goes beyond", "key aspects", "essential", "crucial", "strategies", "moreover", "ensuring", "explore", "challenges", "insights", "additionally", "furthermore", "fostering", "significantly", "aspects", "ultimately", "dive", "aspect", "collaboration", "extract", "incorporating", "enhancing", "trends", "firstly", "tailored", "enhance", "promoting", "guidelines", "embracing", "ensures", "foster", "resilience", "robust", "expertise", "navigating", "delve", "today's", "creativity", "implications", "significance", "optimal", "highlights", "initiatives", "shaping", "exploration", "fosters", "stakeholders", "enhanced", "intricate", "consequently", "functionality", "wellbeing", "empathy", "boundaries", "encourages", "utilizing", "adaptability", "leveraging", "transparency", "collective", "vibrant", "dynamics", "monitoring", "regulatory", "selecting", "crafting", "delivering", "highlighting", "facilitate", "minimizing", "seamless", "barriers", "procedures", "transformation", "compatibility", "flavors", "real-world"

`voice_profile.json` has every phrase with its score and counts.
