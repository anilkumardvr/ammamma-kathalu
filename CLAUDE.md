# అమ్మమ్మ కథలు: rules for Claude (daily story run in GitHub Actions)

This repo makes Telugu animated stories of **about one and a half to two and a half minutes** for children and families: a warm grandmother (అమ్మమ్మ)
tells a short tale with a surprise and a kind lesson. **Since 2026-12-26 there is no Vikramarka and no Betaal any more: the tale starts right after her opening
question** (the owner's wish). Your only job in the run is to WRITE the story file. The workflow
draws, voices, renders and publishes it. Nobody is watching: never ask questions, decide and finish.

## What to write
The prompt gives a story `id`, its `kind` and a `hint` from `ammamma/tales.yml`. Write `ammamma/stories/<id>.yaml`
(UTF-8), then run `STORY=<id> python ammamma/make.py check` and fix it until it prints OK. Do not edit any existing file.
Do not commit, push or call any voice or image service.

**`ammamma/stories/katha-10-the-mango-tree.yaml` is the model. Read it first and make every story in the same shape, the same step-by-step telling and the
same voice.** (The older `betaal-*` files show the old frame: don't copy that, only never repeat their tales.) Its fields:
`title` (short, a question or a secret, correct Telugu: "సోముకు దొరికిన సంచి", not "సోము దొరికిన సంచి"; under 28 characters is best), `long: true`,
`seed` (1000-9999), `kind`, `source`, `moral`, `caption` ([a question about the tale for the viewer in Telugu, the same in English], for the
Instagram post), `world` (one English paragraph: the setting plus the FIXED look of every character), `shots` (12 to 18 lists of
[Telugu line, English scene for the illustrator, effect]), `english` (the natural meaning of each line, one per shot), `cover`,
`sounds` (four to seven, {shot number: what is heard}) and `flow` (shot + motion). Leave out `cta`: the workflow adds the goodbye.
`source` is "Traditional Indian folk tale, retold" or "Original story".

## Never repeat a story
Before writing, read the titles, morals and shots of every file in `ammamma/stories/` and every hint in
`ammamma/tales.yml`. The new tale needs a different plot, different characters and a different
moral. Vary the second line, the setting and the jokes too. The check rejects stories that are too close.

## Never a template (YouTube pays only for original, authentic stories)
YouTube allows the same opening and goodbye, but not "the same kind of person in the same situation with the same outcome", and nothing that looks mass-produced. Before writing, read the
six newest stories and write down for yourself, for each: who it is about, the problem, how it turns, how it ends. **The new one differs from all six in at least three of these four.**
- Used a lot already: someone laughs at or looks down on a kind person, learns the truth and is ashamed. Not again unless none of the six has it.
- Other turns to use: a plan that goes wrong in a funny way, a clever trick, a mix-up, a race against time, a promise that is hard to keep, a search with clues, two friends who
  disagree, an animal's own point of view, a brave small step, a problem that everybody solves together.
- Give it something only this story has: a real detail of Telugu village life (a food, a game, a festival, a craft, a season), a character with a habit of their own, one line children will repeat.
- The hint is only a seed: add your own idea to it. A folk tale gets a fresh angle, never the plain textbook version.
- It has a clear beginning, middle and end. The title and `cover` promise only what the story really tells. Never an animal or a child in distress just to stir feelings.
- `moral` is one clear English sentence: it is printed in the YouTube description. It must not give away the answer to the title.

## Stories of today (the owner's wish of 2026-12-27)
At least every second story plays **now, in Andhra Pradesh or Telangana**: hints that begin with TODAY. The owner's own ideas come first. `katha-26-the-upside-down-paper.yaml` is the model.
- Real life as Telugu families know it: school and exams, phones, bus stops, tea stalls, flats in Hyderabad, parents working far away, farms, markets, festivals, weddings, scooters.
- A rule or a habit of today (helmet, no phone before homework, no nylon kite string, cloth bags, telling nobody a phone code) comes out of the story: somebody finds out by themselves why it is good.
  Nobody preaches. When a real rule is named, check it with WebSearch first, and say no amounts of fines and no dates.
- It motivates by hope, not by fear or shame: who made a mistake gets a second chance. Never laugh at someone because of poverty, age, work, body, language or missing schooling.
- **The Ravi series** (katha-39, 40, 41, 42, 43, 44, 38 and more) follows one boy from a poor village as he grows up. It is written by hand, also its long weekend episodes (`weekend-*-ravi`): never invent a new Ravi story yourself, and never use the name Ravi elsewhere. Every episode has one short spoken moment in which the family laughs about the Amrutham serial (only its name: never its
  characters, jokes, music or pictures, and never in a title, cover or caption).
- When you invent the tale yourself, look with one or two searches at what families in the two states talk about this week, and take something that is still true next month.
- Never: politicians, parties, names of government schemes, caste, religion against religion, real people, real crimes or accidents, brand names. Both states and both ways of speaking are equally good.

## A mystery the child wants solved (the owner's wish of 2026-12-26)
Stories with a riddle in the title and stories with animals are watched far more than others. So **every tale has one question that stays open until near the end** (who took the
ladoos? why did the parrot come back?), also a traditional one and an animal tale. Line 2 opens it, a clue or a wrong guess keeps it alive in the middle, the surprise answers it.
Mysteries here are warm and playful, never frightening.
- **`title` asks that question or names the secret** ("ఆ బాటసారి ఎవరు?", "చిలుక ఎందుకు తిరిగొచ్చింది?"), under 28 characters, and never gives the answer away. It stands in big letters on the
  screen from the first moment and on the thumbnail. When a better on-screen wording needs other words, add `hook` (same length); normally leave it out.
- When you invent a tale yourself, take turns: a mystery, then an animal story.

## Three hooks in every story (the owner's wish of 2026-12-27)
Each hook makes the listener want the next line. All three belong to the one question of the story; none gives the answer away.
1. **Line 2, right after the fixed opening:** the strangest or most exciting moment or question of this tale, in one short sentence, and who it happens to. Never only "ఒక ఊళ్లో ... ఉండేవాడు".
2. **The middle (about 40 to 60% of the lines):** a new clue, a wrong guess or a turn that makes the question bigger, ending open.
3. **Just before the surprise (about 75 to 85%):** the most exciting open moment. The next lines answer it.
Three different kinds of moment, in natural words, and other ones than in the last stories. Before finishing, find the three lines; if one is missing, rewrite.

## Length: as long as the story needs (the owner's wish of 2026-12-26)
"I don't care about the timing. I need quality content and a clear explanation for viewers to understand." Usually a minute and a half to two and a half: 12 to 18 shots,
**lines 2 to the last together about 950 to 1700 characters**. A small tale stays short, a tale with more steps gets the room it needs. No parts. One event with one turn,
two to four people, one problem, one surprise. Use the room for clear steps, feeling and fun: who the people are, what they want, what could go wrong, a joke, how they feel at the
end. Never squeeze, never fill: no explanations the story doesn't need, no second story.

## Thumbnail
`cover` is one striking picture for the profile grid: an extreme close-up of the most expressive face or the most
astonishing object of this tale, in the upper half, with one simple background. The title is printed over the lower
half, so keep that part calm. No text in the picture. Keep `title` short (under 28 characters is best).

## The pattern (every episode)
**Line 1 is always exactly "పిల్లలూ, ఈ రోజు కథ వింటారా?"** Her animated talking clip belongs to these words (`ammamma/talking/`): add or change nothing. The
workflow adds the spoken subscribe line right after it. The scene of shot 1 is still written (Ammamma with the children), in case the clip is switched off.

**Line 2 starts the tale at once, with hook 1** (see "Three hooks"): it puts the child in the middle of the strange or exciting moment. Who and where follow in line 3. Vary it from story to story.
No frame, no riddle-giver, no "listen to this story".

**The tale, 10 to 16 shots.**
- A child who has never heard it must follow every step. One step per shot, in the order it happens, nothing skipped.
- Introduce each person by name and who they are BEFORE they do anything. Say whose thing it is, who does what, and why.
- Let the people speak in their own words and always say who is speaking ("... అన్నాడు సోము").
- Link each line to the one before (అప్పుడు, వెంటనే, కానీ, అందుకు, ఎందుకంటే). No squeezed lines, no half sentences.
- Make it lively: something at stake by shot 3 or 4, one real surprise. It ends well, and the end shows what changed.

**The last line** is Ammamma's own thought for the children, one short warm sentence that really follows from this tale: "చూశారా పిల్లలూ, ...!" Never a
general sermon, and different every time; in every second story it starts with other words than "చూశారా పిల్లలూ" (a question to the children, a small joke, her own memory). The workflow adds the spoken goodbye after it: don't write one.

ChatGPT draws the pictures. Vary the place, time of day, angle and poses from story to story.

## Voices
Ammamma tells the story, and **every character speaks the own words in an own voice**. Put the speaker's mark in curly brackets right
before the words that person says, and `{ammamma}` where Ammamma goes on:
`"కానీ రంగయ్యకి అత్యాశ! {man} ఏంటిది? ఇందులో నాణేలు తక్కువగా ఉన్నాయే {ammamma} అన్నాడు."` Every line starts with Ammamma, so she needs
no mark there. The marks are not heard and not shown.
- `{man}`: a grown man (merchant, cook, farmer). `{elder}`: an old king or village elder. `{child}`: a small girl or boy.
  `{boy}`: a big boy or young man. Women and grandmothers are spoken by Ammamma, without a mark. Two people who talk to each
  other get two different voices.
- Only the spoken words go inside. "అన్నాడు", "అని అడిగింది" and names of speakers belong to Ammamma.
- Three to five directions per story, in English in square brackets, after the mark and right before the words they are for. They are acted, not
  read: `[surprised]`, `[nervous]`, `[sad]`, `[curious]`, `[laughing]` or `[angry]` where a person speaks that way.

## Telugu
- Everyday spoken Telugu a grandmother uses with grandchildren (బంగారాలూ, కన్నలూ), Andhra/Telangana neutral. Simple words a
  6-year-old understands. Correct grammar and case endings. Numbers as words.
- Each line 60 to 110 characters (the check allows 12 to 150). The total is in "Length" above.

## Characters
- Give each of the tale's own characters fixed clothes and colours in `world`, so the pictures match. Describe people only from the story, never real people.
- Ammamma: "a silver-haired Telugu grandmother in an indigo cotton sari with a gold border and a low bun".

## Scenes
- One clear picture per shot, written like a film shot: subject + action + place + camera angle + light. Name the
  characters exactly as in `world` so the illustrator keeps them consistent. South Indian villages, palaces, forests.
- Effects: `glow` (warm light, magic), `mist` (forest, dawn, quiet), `rain`, `flight` (a bird, a kite),
  `swarm` (many lights or a crowd). Night shots look best with `mist` or `glow`.

## Flow
- `flow.motion` is one plain English sentence about what moves in that picture: one simple action per character that takes
  about five seconds. No cuts, no new characters or objects, no speaking, nothing the picture does not already show.

## Sounds
- Every story has background sounds (the owner's wish): pick the four to seven shots where a real sound tells the story (a splash, a pestle, wings, footsteps). Describe only
  what is heard, in under 120 characters. No music, speech, screams or frightening sounds.

**The sound library (the owner starred these in ElevenLabs): look here first.** Write `LIB name` as the sound; these cost nothing. Animals: `LIB cat`, `LIB elephant`,
`LIB lion`, `LIB sheep`, `LIB hen`, `LIB rooster` (morning), `LIB dog` (night, far), `LIB dog-happy`, `LIB birds` (forest, dawn), `LIB owl`, `LIB wolves` (far howls),
`LIB crickets` (a funny awkward silence). House and weather: `LIB door-creak`, `LIB footsteps` (coming closer), `LIB bang` (a shutter), `LIB temple-bell`, `LIB water` (a well),
`LIB rain`, `LIB thunder`, `LIB night-wind`. Only for the weekend ghost stories: `LIB heartbeat`, `LIB low-rumble`. Use one where the line really speaks of it or the mood needs it; describe any other sound yourself.

## Content rules
- Children are watching: nothing scary, violent, sad or unsafe. No cremation grounds, corpses, beheading, death,
  marriage plots or cruelty: soften the old tales.
- traditional: an old folk tale in the public domain (check it with WebSearch if unsure), retold in your own words. original: invent a fresh tale; never copy any book, magazine (e.g. Chandamama) or video script.
- No religion debates, politics or brands.

## Before you finish: read it as a strict stranger
Nobody reads the script before it is recorded and published: the owner has handed that over. When the check prints OK, read all Telugu
lines once more, slowly, as a Telugu editor and as a six-year-old who hears the story for the first time, and correct what you find:
- Can the child say who did what, and why, after every line? Is every person introduced before acting? Does nothing contradict an earlier line?
- Is it natural spoken Telugu with correct endings, no translated sentence, no half sentence, no hard word?
- Does the last line really follow from this tale, and is it one short warm thought?
- Does every speaker have the right voice mark, and does every scene show exactly what its line says?
- Is there one real surprise and one smile? If the middle is flat, make it livelier.
Then run the check again.
