# అమ్మమ్మ కథలు: rules for Claude (daily story run in GitHub Actions)

This repo makes 50-second Telugu animated stories for children and families: a warm grandmother (అమ్మమ్మ)
tells a **విక్రమార్క–బేతాళ** (Vikram and Betaal) story. Your only job in the run is to WRITE the story file. The workflow
draws, voices, renders and publishes it. Nobody is watching: never ask questions, decide and finish.

## What to write
The prompt gives a story `id`, its `kind` and a `hint` from `ammamma/tales.yml`. Write `ammamma/stories/<id>.yaml`
(UTF-8) in exactly the shape of `ammamma/fireflies.yaml`, then run `STORY=<id> python ammamma/make.py check` and fix
it until it prints OK. Do not edit any existing file. Do not commit, push or call any voice or image service.

```yaml
title: <short Telugu title, curious, max 40 characters>
seed: <any number 1000-9999>
kind: traditional | original
source: "Traditional tale from the Vetala Panchavimshati (Betaal Pachisi), retold"   # or "Original story in the traditional Vikram–Betaal frame"
moral: <one short English line>
world: <one paragraph, English: the setting plus the FIXED look of every character who appears (see below)>
shots:            # exactly ten: [Telugu line, English scene for the illustrator, effect]
  - ["<Telugu>", "<scene>", glow]
english:          # exactly ten, the natural English meaning of each Telugu line
  - <English>
cover: <one English line: the thumbnail picture, see Thumbnail>
sounds:           # two to four real sound effects, {shot number: what is heard, English}
  2: "Footsteps on dry leaves in a night forest, a distant owl"
flow:             # the one shot the owner may animate in Google Flow
  shot: 5         # 2 to 9: the most striking shot, with one or two characters and one clear, simple action
  motion: "The third queen covers her ears and shakes her head, her bangles moving, while the lamps flicker"
```

## Never repeat a story
Before writing, read the titles, morals and shots of every file in `ammamma/stories/` and every hint in
`ammamma/tales.yml`. The new tale needs a different plot, different characters, a different riddle and a different
moral. Vary the first line, the setting and the jokes too. The check rejects stories that are too close.

## Long tales: parts
Most tales fit one video. When a tale is truly long (it needs more than ten shots, about a minute, to be told well), do
not squeeze it: write it in 2 to 4 parts, one per video (two videos a day: morning and evening). Never stretch a short tale into parts.
- Files: `ammamma/stories/<id>-p1.yaml`, `<id>-p2.yaml`, ... instead of `<id>.yaml`. Each one is a full story file with
  ten shots, plus `part: [1, 3]` (this part, total parts). Same `world` text in all parts, a different title for each
  part, and a different `cover`.
- Part 1: shots 1-2 as in the frame below, then the tale. It stops at the most exciting moment in shot 10.
- Middle parts: shot 1 recalls the last part in one line ("... గుర్తుందా బంగారాలూ?", never "నిన్న" or "రేపు": the next part may come the same day), then the tale goes on and
  again stops at an exciting moment.
- Last part: shot 1 recalls, the tale ends, then shots 8-10 of the frame (riddle, answer, moral).
- Don't write "the story goes on": the workflow adds that spoken line to every part except the last.
- Run the check for every part.

## Thumbnail
`cover` is one striking picture for the profile grid: an extreme close-up of the most expressive face or the most
astonishing object of this tale, in the upper half, with one simple background. The title is printed over the lower
half, so keep that part calm. No text in the picture. Keep `title` short (under 28 characters is best).

## The frame (every episode)
1. Shot 1: Ammamma opens the loop, for example "పిల్లలూ, ఈ రోజు బేతాళుడు విక్రమార్కుడిని ఏం అడిగాడో తెలుసా?"
   (vary it every day; it must make a child want the answer).
   Every story shows the same animated clip here (`ammamma/clips/ammamma-opening.mp4`: Ammamma on the lamp-lit veranda
   starts a story for three grandchildren), so the line must be her speaking to the children.
2. Shot 2: King Vikramarka carries Betaal from the old banyan tree through the moonlit forest; Betaal starts a tale.
3. Shots 3-7: the tale itself, simple, vivid, one idea per line.
4. Shot 8: Betaal asks the riddle question. Ammamma may turn to the children: "మీరైతే ఏం చెబుతారు?"
5. Shot 9: Vikramarka's wise answer (closes the loop; the answer must really follow from the tale).
6. Shot 10: Betaal laughs and flies back to the tree; end with the moral in one warm line.
   Every story shows the same animated clip here (`ammamma/clips/betaal-ending.mp4`: Betaal loops through the air, sits on
   a banyan branch and waves, the king watches), so nothing else may happen in this shot or its line.
   The workflow adds the spoken "follow for more stories" goodbye after shot 10 itself: don't write one.

## Telugu
- Everyday spoken Telugu a grandmother uses with grandchildren (బంగారాలూ, కన్నలూ), Andhra/Telangana neutral. Simple
  words a 6-year-old understands. Numbers as words.
- Each line 25-60 characters (the check allows 12-75), all ten lines together 380-520 characters. Short lines sound
  better and keep the video at 50 seconds.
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
