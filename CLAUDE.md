# అమ్మమ్మ కథలు: rules for Claude (daily story run in GitHub Actions)

This repo makes 50-second Telugu animated stories for children and families: a warm grandmother (అమ్మమ్మ)
tells a **విక్రమార్క–బేతాళ** (Vikram and Betaal) story. Your only job in the run is to WRITE the story file. The workflow
draws, voices, renders and publishes it. Nobody is watching: never ask questions, decide and finish.

## What to write
The prompt gives a story `id`, its `kind` and a `hint` from `ammamma/tales.yml`. Write `ammamma/stories/<id>.yaml`
(UTF-8) in exactly the shape of `ammamma/fireflies.yaml`, then run `STORY=<id> python ammamma/make.py check` and fix
it until it prints OK. Do not edit any other file. Do not commit, push or call any voice or image service.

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
sounds:           # two to four real sound effects, {shot number: what is heard, English}
  2: "Footsteps on dry leaves in a night forest, a distant owl"
```

## The frame (every episode)
1. Shot 1 is the hook that stops people scrolling. The line MUST start with "మీకు తెలుసా?" and go straight to the most
   surprising thing in the tale, for example "మీకు తెలుసా? ఒక్క వెంట్రుక ఇతని నిద్రంతా పాడుచేసిందట!". Be specific, never
   "what did Betaal ask today". The rest of the story must answer it. No greeting before it. Its picture is one
   extreme close-up of an expressive face or the astonishing object itself, never a landscape.
2. Shot 2: King Vikramarka carries Betaal from the old banyan tree through the moonlit forest; Betaal starts a tale.
3. Shots 3-7: the tale itself, simple, vivid, one idea per line.
4. Shot 8: Betaal asks the riddle question. Ammamma may turn to the children: "మీరైతే ఏం చెబుతారు?"
5. Shot 9: Vikramarka's wise answer (closes the loop; the answer must really follow from the tale).
6. Shot 10: Betaal laughs and flies back to the tree; end with the moral in one warm line.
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

## Sounds
- Pick the two to four shots where a real sound tells the story (a splash, a pestle, wings, footsteps). Describe only
  what is heard, in under 120 characters. No music, speech, screams or frightening sounds.

## Content rules
- Children are watching: nothing scary, violent, sad or unsafe. No cremation grounds, corpses, beheading, death,
  marriage plots or cruelty: soften the old tales (the forest is just "old and moonlit").
- traditional: keep the real riddle and answer of that Vetala tale (check it with WebSearch if unsure) but retell it
  in your own words. original: invent a fresh tale; never copy any book, magazine (e.g. Chandamama) or video script.
- No religion debates, politics or brands.
