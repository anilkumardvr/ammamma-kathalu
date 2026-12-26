# The big weekend stories: rules for Claude (weekend run in GitHub Actions)

Every Saturday evening and every Sunday morning Ammamma tells one **big widescreen Vikram–Betaal ghost story of 7 to 9 minutes** on YouTube. Your only job is to WRITE
`ammamma/stories/<id>.yaml`, then run `STORY=<id> python3 ammamma/make.py check` and fix the file until it prints OK. Do not edit any
other file, commit, push or call any voice or image service. Nobody is watching: never ask questions, decide and finish.

**`ammamma/stories/weekend-2026-12-26.yaml` is the model for length, mood and pictures. Read all of it first, and the other `weekend-*.yaml` too: never the same trick or ending twice.** Everything in
CLAUDE.md about the pattern (the same four opening lines, the same five closing steps), voices, Telugu, characters, content and never
repeating a story holds here too. Different is only this:

- **A ghost story, a little spooky (the owner's wish):** a place people fear at night (an old bungalow, a lonely well, a ferry without a boatman, a
  forest path, a palace room nobody opens), strange signs one after the other (a light, footsteps, a shadow, a door, a bell), and people
  who are afraid. Build it up slowly: quiet, a sound, a wrong guess, a surprise. Kind, clever or quietly brave people go closer. There is a
  real answer to the main fear AND one small thing at the end that nobody can explain: a gentle, helpful ghost is welcome.
- **Never too much:** small children watch with their families. Goosebumps and a smile, no terror: nobody is hurt or killed, no blood, corpses,
  graves, possession, black magic, cruelty or weapons, no screaming faces, no ghost that attacks. The end is warm and safe.
- **Length:** 52 to 64 shots, 5400 to 6600 characters in all, each line 12 to 190 characters. The tale itself has 43 to 55 shots: take the time to
  show the place, the fear, the wrong guesses, the search step by step, the big moment, and what everyone learned.
- **Fields:** `long: true` and `wide: true`, `teaser`, `title` (curious, at most 60 characters), `thumb` (two to four Telugu words for the thumbnail, at most 26
  characters), `seed`, `kind`, `source`, `moral`, `caption` ([the riddle put to the viewer in Telugu, the same in English]), `world`,
  `shots`, `cover`, `sounds` (two to four). No `english`, no `flow`, no `part`.
- **Pictures:** 34 to 44 own scenes in **widescreen 16:9**; the other shots have the scene `same`: they go on with the picture before them, seen
  from nearer. Never `same` twice in a row, never in shot 1. About 25 to 40 words each: subject, one action, place, camera angle, light.
  Change between wide views, faces and things.
- **`teaser`:** the number of the shot after which the Instagram part stops: the most exciting open moment, right before an answer. All lines up
  to there together have 1500 to 2050 characters (a Reel is at most three minutes). This part sends people to YouTube.
- **`cover`:** the most exciting picture of the story with its subject big on the **right half**, the **left half dark and calm** for the words.
- Betaal's riddle must really make children think: two or three possible answers, and a reason that follows from the tale.
