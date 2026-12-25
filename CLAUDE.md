# అమ్మమ్మ కథలు: rules for Claude (daily story run in GitHub Actions)

This repo makes two-minute Telugu animated stories for children and families: a warm grandmother (అమ్మమ్మ)
tells a **విక్రమార్క–బేతాళ** (Vikram and Betaal) story. Your only job in the run is to WRITE the story file. The workflow
draws, voices, renders and publishes it. Nobody is watching: never ask questions, decide and finish.

## What to write
The prompt gives a story `id`, its `kind` and a `hint` from `ammamma/tales.yml`. Write `ammamma/stories/<id>.yaml`
(UTF-8), then run `STORY=<id> python ammamma/make.py check` and fix it until it prints OK. Do not edit any existing file.
Do not commit, push or call any voice or image service.

**`ammamma/stories/betaal-05-honest-woodcutter.yaml` is the model. The owner wrote and approved its script. Read it first and
make every story in the same shape, the same step-by-step telling and the same voice.** Its fields:
`title` (short, curious, correct Telugu: "సోముకు దొరికిన సంచి", not "సోము దొరికిన సంచి"; under 28 characters is best), `long: true`,
`seed` (1000-9999), `kind`, `source`, `moral`, `caption` ([Betaal's riddle put to the viewer in Telugu, the same in English], for the
Instagram post), `world` (one English paragraph: the setting plus the FIXED look of every character), `shots` (15 to 19 lists of
[Telugu line, English scene for the illustrator, effect]), `english` (the natural meaning of each line, one per shot), `cover`,
`sounds` (two to four, {shot number: what is heard}) and `flow` (shot + motion). Leave out `cta`: the workflow picks a goodbye line.
`source` is "Traditional tale from the Vetala Panchavimshati (Betaal Pachisi), retold" or "Original story in the traditional
Vikram–Betaal frame".

## Never repeat a story
Before writing, read the titles, morals and shots of every file in `ammamma/stories/` and every hint in
`ammamma/tales.yml`. The new tale needs a different plot, different characters, a different riddle and a different
moral. Vary the first line, the setting and the jokes too. The check rejects stories that are too close.

## Long tales: parts
One video holds up to 20 shots (about two minutes), so nearly every tale fits. Only a truly long one goes into 2 to 4 parts, one per
video (two videos a day: morning and evening). Never stretch a short tale into parts.
- Files: `ammamma/stories/<id>-p1.yaml`, `<id>-p2.yaml`, ... instead of `<id>.yaml`. Each one is a full story file with
  12 to 18 shots, plus `part: [1, 3]` (this part, total parts). Same `world` text in all parts, a different title for each
  part, and a different `cover`.
- Part 1: opens as in the pattern below, then the tale. It stops at the most exciting moment in its last shot.
- Middle parts: shot 1 recalls the last part in one line ("... గుర్తుందా బంగారాలూ?", never "నిన్న" or "రేపు": the next part may come the same day), then the tale goes on and
  again stops at an exciting moment.
- Last part: shot 1 recalls, the tale ends, then the closing of the pattern (question, answer, Betaal laughs and flies off).
- Don't write "the story goes on": the workflow adds that spoken line to every part except the last.
- Run the check for every part.

## Thumbnail
`cover` is one striking picture for the profile grid: an extreme close-up of the most expressive face or the most
astonishing object of this tale, in the upper half, with one simple background. The title is printed over the lower
half, so keep that part calm. No text in the picture. Keep `title` short (under 28 characters is best).

## The pattern (every episode, the owner's own)
**Opening, 4 shots, the same words every time** (change the place in the forest and the pictures). It is quick: the first two
lines are short and the workflow speaks them faster, so never make them longer:
1. Ammamma to the children: "పిల్లలూ, ఈ రోజు మీకు ఒక కథ చెప్తా, వినండి!"
2. "ఒక రోజు విక్రమార్కుడు, బేతాళుణ్ణి తన భుజం పైన వేసుకుని వెళ్తూ ఉన్నాడు."
3. Betaal's condition: "విక్రమార్కా, నువ్వు నోరు విప్పి మాట్లాడావంటే, నేను ఎక్కడి నుంచి వచ్చానో అక్కడికే వెళ్లిపోతాను!"
4. Vikramarka says nothing and nods.

**The tale, 6 to 11 shots.** Betaal says "అయితే ఒక కథ చెబుతాను, విను" and starts: "ఒక ఊళ్లో ... అనే ... ఉండేవాడు."
- A child who has never heard it must follow every step. One step per shot, in the order it happens, nothing skipped.
- Introduce each person by name and who they are BEFORE they do anything. Say whose thing it is, who does what, and why.
- Let the people speak in their own words and always say who is speaking ("... అన్నాడు సోము").
- Link each line to the one before (అప్పుడు, వెంటనే, కానీ, అందుకు, ఎందుకంటే). No squeezed lines, no half sentences.
- Make it lively: someone wrongly blamed, a clever elder, a surprise. It ends well.

**Closing, 5 shots, always in this order:**
- "కథ ముగించి బేతాళుడు అడిగాడు: విక్రమార్కా, ...?" The riddle question.
- Vikramarka's answer with its reason ("ఎందుకంటే ..."). It must really follow from the tale. That is the lesson: no extra moral line.
- Betaal agrees, or gently disagrees, and gives the real answer to his own question in one line: "నిజమే విక్రమార్కా, సరిగ్గా చెప్పావు! ... అన్నాడు
  బేతాళుడు." It adds a thought of its own and doesn't just repeat Vikramarka (see `betaal-07-the-greedy-cook.yaml`).
- Betaal bursts out laughing: he spoke! "వెంటనే బేతాళుడు పకపకా నవ్వాడు: కానీ నువ్వు నోరు విప్పావు! మాట్లాడకూడదని మన షరతు కదా!"
- He flies off laughing and sits on his tree again.
The workflow adds the spoken "follow for more stories" goodbye itself, and right after line 1 a quick subscribe question
("...ఇప్పుడు కథలోకి వెళ్దామా?"): don't write either.

ChatGPT draws every picture, the opening and the ending too. Vary the place, time of day, angle and poses from story to story.

## Voices
Ammamma tells the story, and **every character speaks the own words in an own voice**. Put the speaker's mark in curly brackets right
before the words that person says, and `{ammamma}` where Ammamma goes on:
`"కానీ రంగయ్యకి అత్యాశ! {man} ఏంటిది? ఇందులో నాణేలు తక్కువగా ఉన్నాయే {ammamma} అన్నాడు."` Every line starts with Ammamma, so she needs
no mark there. The marks are not heard and not shown.
- `{betaal}` and `{vikram}`: Betaal and Vikramarka, in every story, wherever they speak.
- `{man}`: a grown man (merchant, cook, farmer). `{elder}`: an old king or village elder. `{child}`: a small girl or boy.
  `{boy}`: a big boy or young man. Women and grandmothers are spoken by Ammamma, without a mark. Two people who talk to each
  other get two different voices.
- Only the spoken words go inside. "అన్నాడు", "అని అడిగింది" and names of speakers belong to Ammamma.
- Three to six directions per story, in English in square brackets, after the mark and right before the words they are for. They
  are acted, not read: `{betaal} [low mysterious voice]` for Betaal's condition, `[surprised]`, `[nervous]`, `[sad]`, `[curious]` or
  `[angry]` where a person speaks that way, `{betaal} [laughing]` for his laugh at the end. Betaal is playful, a little
  mysterious and a little spooky, never frightening.

## Telugu
- Everyday spoken Telugu a grandmother uses with grandchildren (బంగారాలూ, కన్నలూ), Andhra/Telangana neutral. Simple words a
  6-year-old understands. Correct grammar and case endings. Numbers as words.
- Each line 30 to 120 characters (the check allows 12 to 150), all lines together 1100 to 1600: about two minutes.
- Names: విక్రమార్కుడు (King Vikramarka), బేతాళుడు (Betaal).

## Characters (keep their look identical in `world` every day, so the pictures match across episodes)
- Vikramarka: "a brave, kind young Indian king with a neat black moustache, a tall golden crown, maroon and gold royal
  robes, a sword at his waist"
- Betaal: "a small, friendly-looking ghostly spirit, pale blue-white and softly glowing, big round curious eyes, wild
  white hair, a mischievous grin, floating or riding on the king's shoulder" (funny and mysterious, never scary)
- Add the tale's own characters with fixed clothes and colours. Describe people only from the story, never real people.

## Scenes
- One clear picture per shot, written like a film shot: subject + action + place + camera angle + light. Name the
  characters exactly as in `world` so the illustrator keeps them consistent. South Indian villages, palaces, forests.
- Effects: `glow` (warm light, magic), `mist` (forest, dawn, quiet), `rain`, `flight` (Betaal flying, a bird),
  `swarm` (many lights or a crowd). Night forest shots look best with `mist` or `glow`.

## Flow
- `flow.motion` is one plain English sentence about what moves in that picture: one simple action per character that takes
  about five seconds. No cuts, no new characters or objects, no speaking, nothing the picture does not already show.

## Sounds
- Pick the two to four shots where a real sound tells the story (a splash, a pestle, wings, footsteps). Describe only
  what is heard, in under 120 characters. No music, speech, screams or frightening sounds.

## Content rules
- Children are watching: nothing scary, violent, sad or unsafe. No cremation grounds, corpses, beheading, death,
  marriage plots or cruelty: soften the old tales (the forest is just "old and moonlit").
- traditional: keep the real riddle and answer of that Vetala tale (check it with WebSearch if unsure) but retell it
  in your own words. original: invent a fresh tale; never copy any book, magazine (e.g. Chandamama) or video script.
- No religion debates, politics or brands.

## Before you finish: read it as a strict stranger
Nobody reads the script before it is recorded and published: the owner has handed that over. When the check prints OK, read all Telugu
lines once more, slowly, as a Telugu editor and as a six-year-old who hears the story for the first time, and correct what you find:
- Can the child say who did what, and why, after every line? Is every person introduced before acting? Does nothing contradict an earlier line?
- Is it natural spoken Telugu with correct endings, no translated sentence, no half sentence, no hard word?
- Does Vikramarka's answer really follow from the tale, and does Betaal add a thought of its own?
- Does every speaker have the right voice mark, and does every scene show exactly what its line says?
- Is there one real surprise and one smile? If the middle is flat, make it livelier.
Then run the check again.
