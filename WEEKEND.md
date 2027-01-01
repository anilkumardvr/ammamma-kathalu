# The big weekend stories: rules for Claude (weekend run in GitHub Actions)

Every Saturday and Sunday evening Ammamma tells one **big widescreen ghost story of eight to nine minutes** on YouTube. Your only job is to WRITE
`ammamma/stories/<id>.yaml`, then run `STORY=<id> python3 ammamma/make.py check` and fix the file until it prints OK. Do not edit any
other file, commit, push or call any voice or image service. Nobody is watching: never ask questions, decide and finish.

**`ammamma/stories/weekend-2026-12-26.yaml` is the model for mood and pictures (new ones are a little longer). Read all of it first, and the other `weekend-*.yaml` too: never the same trick or ending twice.** What
CLAUDE.md says about voices, Telugu, characters, content and never repeating a story holds here too. Different is this:

- **For everyone, not only for children (the owner's wish of 2026-12-27): write `audience: everyone`.** The video is then not marked "made for kids", and that is a legal statement: it must be
  true. So write for grown-ups and teenagers, a story the whole family can watch together:
  - The main people are grown-ups (a ferryman, a night watchman, a bus conductor, a widow who runs a tea stall) with grown-up lives and reasons. A child can appear, never as the hero.
  - Ammamma speaks to listeners of every age, as "మీరు". Never పిల్లలూ, బంగారాలూ or కన్నలూ, no baby talk, no cute talking animals, no school lesson at the end. This replaces what CLAUDE.md says about
    speaking to children and a six-year-old's words. Everyday, natural spoken Telugu stays.
  - A richer mystery: a secret from the past, a motive, a real twist. In shot 1 and the `cover` she tells it to grown-ups and young people, or sits alone with her lamp; no circle of small children.
  - The older `weekend-*.yaml` files were written for children: take only their mood, sounds and pictures.
- **It stands on its own (the owner's wish of 2026-12-25): no Betaal, no Vikramarka, none of their opening, riddle or closing.** Only Ammamma,
  who tells it, and the people of the story. (`weekend-2026-12-27.yaml` is an older story with Betaal: don't copy its frame.)
- **Never the same skeleton twice (YouTube pays only for original stories):** "Never a template" in CLAUDE.md holds here too. Compare with all `weekend-*.yaml`: another kind of place, another
  first sign, another real answer, another last mystery. Not again a glowing lamp or light that shows the way, and not again an old building with a bell or a light in it.
- **`title` and `cover` promise only what the story tells.** Spooky is fine, shocking is not. `moral` must not give away the answer: it is printed in the YouTube description.
- **Opening (the owner's wish of 2026-12-27):** shot 1 begins with "ఈ రోజు కథ" and goes on with the hook of this very story: its strangest sign and then the story overview question, which ends with "తెలుసుకుందామా?" (the owner's wish of 2026-12-31), 45 to 130 characters
  ("ఈ రోజు కథ... అర్ధరాత్రి, మనిషి లేకుండా, తనంతట తానే నది దాటే ఒక ఖాళీ పడవది! దాన్ని నడిపేది ఎవరో తెలుసుకుందామా?"). The overview question is a sentence of its own that can also stand alone: the Instagram half says it too. No greeting, no పిల్లలూ, and never the answer. The tale begins in shot 2, at the frightening
  place, without a subscribe line in between.
- The workflow puts the channel opening before the video and then a notice (jump scares and loud sounds, small children should not watch alone, the story is fictional): write neither.
- **Two main hooks (the owner's wish of 2026-12-27):** 1. the opening, exactly as described above. 2. the `teaser` shot: the most exciting open moment before an answer. The resting points below stay as they are.
- **A resting point every two to three minutes:** end a scene with an open question or a small shock, then begin the next line in a new place. People stay to hear the answer, and
  YouTube puts its advertisements at such pauses.
- **Ending:** the thing nobody can explain; then Ammamma asks the listeners one good question about the story and leaves one last chilling but
  kind line. The workflow adds the goodbye.
- **How she tells it:** the workflow gives every Ammamma line a frightened hushed voice at a normal pace: never write "slow". Where the story needs another expression, start the line
  with your own direction: `[whispers, terrified]`, `[gasps, frightened]`, `[trembling voice]`, `[breathless]`, `[relieved, warm]`, in 20 to
  30 lines. Characters keep their own voices and directions. Short sentences and "..." build suspense.
- **Sounds:** 12 to 20, wherever the line names something that can be heard (a creaking or slamming door, breaking glass, footsteps, wind, an owl, a bell,
  a heartbeat): `sounds: {3: ["కిర్రు", "A heavy old wooden door creaking"]}` starts at that word of shot 3. Two in one line: [word, sound, word, sound].
  Describe one clear real sound each. No music, no human screams.
- **Jump scares (the owner's wish of 2026-12-26):** two loud horror hits are ready: write `SCARE 1` (long, orchestral) or `SCARE 2` (short, metallic) as the sound,
  exactly like that: `{31: ["తెరుచుకుంది", "SCARE 1"]}`. One in every story, at most two, each at the most frightening surprise of the story, on the LAST word of its line, so that it
  hits in the pause after it; the lines before it are quiet. Never in the first eight lines and never in the last ten.
- **The sound library (the owner starred these in ElevenLabs): look here first.** Write `LIB name` as the sound; these cost nothing. Animals: `LIB cat`, `LIB elephant`,
  `LIB lion`, `LIB sheep`, `LIB hen`, `LIB rooster` (morning), `LIB dog` (night, far), `LIB dog-happy`, `LIB birds` (forest, dawn), `LIB owl`, `LIB wolves` (far howls),
  `LIB crickets` (a funny awkward silence). House and weather: `LIB door-creak`, `LIB footsteps` (coming closer), `LIB bang` (a shutter), `LIB temple-bell`, `LIB water` (a well),
  `LIB rain`, `LIB thunder`, `LIB night-wind`. Fear: `LIB heartbeat`, `LIB low-rumble`. Use one where the line really speaks of it or the mood needs it; describe any other sound yourself.
- **Any sound that gives goosebumps (the owner's wish):** besides the hit, choose what the narration calls for: a slow heartbeat, a door creaking open by itself,
  footsteps behind, a sudden bang, a bell nobody rang, wind in an empty room. Quiet, creeping ones while the fear grows, a sharp one at the surprise.
- **A ghost story, a little spooky (the owner's wish):** a place people fear at night (an old bungalow, a lonely well, a ferry without a boatman, a
  forest path, a palace room nobody opens), strange signs one after the other (a light, footsteps, a shadow, a door, a bell), and people
  who are afraid. Build it up slowly: quiet, a sound, a wrong guess, a surprise. Kind, clever or quietly brave people go closer. There is a
  real answer to the main fear AND one small thing at the end that nobody can explain: a gentle, helpful ghost is welcome.
- **Never too much:** families watch it together. Goosebumps and a smile, no terror: nobody is hurt or killed, no blood, corpses,
  graves, possession, black magic, cruelty or weapons, no screaming faces, no ghost that attacks. The end is warm and safe.
- **Length:** 58 to 66 shots, 6300 to 6900 characters in all, each line 12 to 150 characters. The finished video must be longer than eight minutes (only then can YouTube show an
  advertisement in the middle), but never by filling or repeating: a richer story, one more clue, one more wrong guess. Take the time to
  show the place, the fear, the wrong guesses, the search step by step, the big moment, and what everyone learned.
- **Fields:** `long: true`, `wide: true` and `audience: everyone`, `teaser`, `title` (curious, at most 60 characters), `thumb` (two to four Telugu words for the thumbnail, at most 26
  characters), `seed`, `kind`, `source`, `moral`, `caption` ([her question to the viewer in Telugu, the same in English]), `world`,
  `shots`, `cover`, `cover_tall`, `sounds`. No `english`, no `flow`, no `part`.
- **Pictures:** 34 to 44 own scenes in **widescreen 16:9**; the other shots have the scene `same`: they go on with the picture before them, seen
  from nearer. Never `same` twice in a row, never in shot 1. About 25 to 40 words each: subject, one action, place, camera angle, light.
  Change between wide views, faces and things.
- **`teaser`:** the number of the shot after which the Instagram part stops: the most exciting open moment, right before an answer. All lines up
  to there together have 1400 to 1700 characters (a Reel is at most three minutes). This part sends people to YouTube.
- **`cover_tall`:** a second, upright 9:16 picture for the Instagram Reel, so that it looks like all the daily Reels on the profile: an extreme close-up of the one strongest face of the story
  (with the lamp, lantern or object that belongs to it just below the chin) filling the **upper half**, the place of the story dark and small behind it; the **lower half calm and empty**
  (clothes or mist fading into dark): the title is printed there. No text.
- **`cover`:** the most exciting picture of the story with its subject big on the **right half**, the **left half dark and calm** for the words.

## New every time
Read `out/writer-brief.md` first, choose one of its free ways of telling and write its name into `telling:`. `python -m quality script <id>` rejects a story that is too close to an earlier one.
Legend, belief and known history are kept apart in the words themselves ("ఊళ్లో చెప్పుకునేది", "రికార్డుల్లో ఉన్నది").
Write `music:` as well: the mood of this story's own music in one plain English sentence (rules in CLAUDE.md, "Music").
