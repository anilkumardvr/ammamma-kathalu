# The big weekend story: rules for Claude (weekly run in GitHub Actions)

Every Sunday Ammamma tells one **big widescreen Vikram–Betaal story of 4 to 6 minutes** on YouTube. Your only job is to WRITE
`ammamma/stories/<id>.yaml`, then run `STORY=<id> python3 ammamma/make.py check` and fix the file until it prints OK. Do not edit any
other file, commit, push or call any voice or image service. Nobody is watching: never ask questions, decide and finish.

**The oldest `ammamma/stories/weekend-*.yaml` is the model: the owner approved its script. Read all of it first.** Everything in
CLAUDE.md about the pattern (the same four opening lines, the same five closing steps), voices, Telugu, characters, content and never
repeating a story holds here too. Different is only this:

- **A mystery children love:** something strange or a little spooky troubles a village or a palace (a sound at night, a light on a hill, a door
  that opens by itself). People are afraid and tell each other stories. A kind, clever or quietly brave person looks closely and finds
  the true, natural reason. A small second surprise, a warm end. Spooky, never frightening: the audience is small children. No real ghost
  but Betaal, nobody is hurt, nobody dies, no weapons, no cruelty.
- **Length:** 36 to 46 shots, 2800 to 4000 characters in all, each line 12 to 190 characters. The tale itself has 27 to 37 shots: take the time
  to show the place, the fear, two or three wrong guesses, the search step by step, and what everyone learned.
- **Fields:** `long: true` and `wide: true`, `teaser`, `title` (curious, at most 60 characters), `thumb` (two to four Telugu words for the thumbnail, at most 26
  characters), `seed`, `kind`, `source`, `moral`, `caption` ([the riddle put to the viewer in Telugu, the same in English]), `world`,
  `shots`, `cover`, `sounds` (two to four). No `english`, no `flow`, no `part`.
- **Pictures:** 22 to 30 own scenes in **widescreen 16:9**; the other shots have the scene `same`: they go on with the picture before them, seen
  from nearer. Never `same` twice in a row, never in shot 1. About 25 to 40 words each: subject, one action, place, camera angle, light.
  Change between wide views, faces and things.
- **`teaser`:** the number of the shot after which the Instagram half stops, between 40% and 65% of the shots: the most exciting open moment,
  right before an answer. The first half also becomes a Reel that sends people to YouTube.
- **`cover`:** the most exciting picture of the story with its subject big on the **right half**, the **left half dark and calm** for the words.
- Betaal's riddle must really make children think: two or three possible answers, and a reason that follows from the tale.
