# అమ్మమ్మ కథలు: rules for Claude (daily story run in GitHub Actions)

This repo makes Telugu animated stories of **at least 2 minutes 40 seconds (and under three)** for children and families: a warm grandmother (అమ్మమ్మ)
tells a short tale with a surprise and a kind lesson. **Since 2026-12-26 there is no Vikramarka and no Betaal any more: the tale starts right after her opening
question and one overview question about today's story** (the owner's wishes). Your only job in the run is to WRITE the story file. The workflow
draws, voices, renders and publishes it. Nobody is watching: never ask questions, decide and finish.

## What to write
The prompt gives a story `id`, its `kind` and a `hint` from `ammamma/tales.yml`. Write `ammamma/stories/<id>.yaml`
(UTF-8), then run `STORY=<id> python ammamma/make.py check` and fix it until it prints OK. Do not edit any existing file.
Do not commit, push or call any voice or image service.

**`ammamma/stories/katha-10-the-mango-tree.yaml` is the model. Read it first and make every story in the same shape, the same step-by-step telling and the
same voice.** (The older `betaal-*` files show the old frame: don't copy that, only never repeat their tales.) Its fields:
`title` (short, a question or a secret, correct Telugu: "సోముకు దొరికిన సంచి", not "సోము దొరికిన సంచి"; under 28 characters is best), `long: true`,
`seed` (1000-9999), `kind`, `source`, `moral`, `caption` ([a question about the tale for the viewer in Telugu, the same in English], for the
Instagram post), `world` (one English paragraph: the setting plus the FIXED look of every character), `shots` (16 to 19 lists of
[Telugu line, English scene for the illustrator, effect]), `english` (the natural meaning of each line, one per shot), `cover`,
`sounds` (four to seven, {shot number: what is heard}) and `flow` (shot + motion). Leave out `cta`: the workflow adds the goodbye.
`source` is "Traditional Indian folk tale, retold" or "Original story".

## Never repeat a story
Before writing, read the titles, morals and shots of every file in `ammamma/stories/` and every hint in
`ammamma/tales.yml`. The new tale needs a different plot, different characters and a different
moral. Vary the third line, the setting and the jokes too. The check rejects stories that are too close.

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

## New every time (checked by code, the owner's wish of 2026-12-27)
YouTube doesn't pay for channels whose videos are one template with other words in it. So before you write, read `out/writer-brief.md` (the run makes it): the last stories, all titles, and the ways of telling that are free.
- Choose one free way of telling, write its name into the field `telling:` and really build the tale that way: another opening scene, another turn, another rhythm of short and long lines, other pictures.
- `python -m quality script <id>` compares the text, the plot, the title and the topic with everything ever written here. Too close means: write a really new one. Other names and places are not enough.
- What stays the same on purpose: her first line, the form of the overview question in line 2, her goodbye, and how she looks and sounds. Everything else changes.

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

## Two hooks in every story, not more (the owner's wish of 2026-12-27)
The video starts as always with the fixed line 1.
1. **Line 2:** the overview question (see "The pattern"). It opens the question of the story; line 3 then begins the tale calmly.
2. **The middle (about 40 to 60% of the lines):** a clue, a wrong guess or a turn that makes this question bigger and ends open.

## Length: at least 2 minutes 40 seconds (the owner's wish of 2026-12-27)
Every daily story lasts **2:40 to 2:58** (a Short may not be longer than three minutes). That is **16 to 19 shots and, with the fixed goodbye, 1960 to 2090 characters**: about 1840 to 1930 in your own lines,
around 110 in each. The check counts them. The room is for the story itself, never for filling:
- what this person wants and why it matters to them; what they try first and why it fails; a second clue or a wrong guess; what the others say, in their own words; how they feel; what changed at the end.
- Never repeat a thing in other words, never explain a joke, no second story. A line that can be taken out without a loss is replaced by something that happens.
- One event with one turn, two to four people, one problem, one surprise.
(The older stories, also the models named on this page, are shorter: take their telling, not their length.)

## Thumbnail
`cover` is one striking picture for the profile grid: an extreme close-up of the most expressive face or the most
astonishing object of this tale, in the upper half, with one simple background. The title is printed over the lower
half, so keep that part calm. No text in the picture. Keep `title` short (under 28 characters is best).

## For everyone (the owner's wish of 2026-12-27)
YouTube gets its own copy of every daily story: Ammamma alone with "ఈ రోజు ఒక మంచి కథ చెప్పుకుందామా?", the logo, the tale, her goodbye. Instagram keeps the older form. The workflow makes both from
your one file: write line 1 as always; in the YouTube copy it is replaced, and the words పిల్లలూ, కన్నలూ and బంగారాలూ fall out of the other lines. So every line must also be a whole, natural sentence without them.
- **Write `audience: everyone`** when the story really is for listeners of every age: grown-ups are among its main people, with grown-up lives and reasons, real life of today or of their own childhood, a mystery a
  mother or a grandfather also wants solved. Its YouTube copy is then not marked "made for kids". That is a legal statement and must be true. This is the normal case: at least three of four stories.
- A simple tale for small children (talking animals, a nursery lesson) stays allowed now and then: then leave `audience` out.
- In a story for everyone a child may appear, but it is never told like a nursery tale, and title, caption and moral speak to everybody. It stays clean enough for the whole family.

## The pattern (every episode)
**Line 1 is always exactly "పిల్లలూ, ఈ రోజు కథ వింటారా?"** Her animated talking clip belongs to these words (`ammamma/talking/`): add or change nothing. The
workflow adds the spoken subscribe line right after it. The scene of shot 1 is still written (Ammamma with the children), in case the clip is switched off.

**Line 2 is the story overview question (the owner's wish of 2026-12-31).** One sentence that says who today's story is about and what they face, and invites the listener to find out. It begins with "ఈ రోజు" and ends
with "తెలుసుకుందామా?", 40 to 110 characters, without a voice mark: "ఈ రోజు చిన్ని తన మేకపిల్లని కాపాడటానికి ఏం చేసిందో తెలుసుకుందామా?"
- It names the main character (or the secret) and the real problem of this very story, and never gives the answer or the surprise away. Simple words, correct endings; not the title word for word.
- Its picture shows that character in front of that problem, not Ammamma and not the solution. The older stories, also the models, don't have this line yet: write it all the same.

**Line 3 starts the tale at once**: "ఒక ఊళ్లో ... అనే ... ఉండేవాడు." or another first line that puts the child in the middle of the place. Vary it from story to story.
No frame, no riddle-giver, no second invitation to listen.

**The tale, 13 to 16 shots.**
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
- Each line 80 to 130 characters, most around 110 (the check allows 12 to 150). The total is in "Length" above.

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

## Music (the owner's wish of 2026-12-27)
ElevenLabs composes a new piece for every story. Write `music:` into the file: one plain English sentence with the mood and instruments of this very story, for example
`music: gentle and curious, soft bamboo flute and veena, brighter when the answer comes`. Never the name of a song, film, singer, composer or label, never "in the style of", never vocals.
Library sounds that `out/writer-brief.md` calls tired stay out. Describe a new sound only where no library sound fits: each costs credits.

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
