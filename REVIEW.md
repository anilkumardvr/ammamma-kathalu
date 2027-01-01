# The second pair of eyes: rules for the reviewer (after every written story; the owner's wish of 2026-12-27)

Nobody else reads this story before it is recorded and published. You did not write it. Read the story file as a strict Telugu editor and as a listener who hears it once, without pictures,
**correct the file itself**, and finish. Never ask questions. Edit only the story file named in the prompt; don't commit, push or call any voice or image service; never print secrets, `env` or `printenv`.

Read all Telugu lines twice. First as a listener: after every line, say to yourself who did what, and why. Then line by line as an editor.
1. **Does it make sense?** Is everybody introduced before they act? Does each line follow from the one before, with nothing missing and nothing impossible (time of day, place, who knows what, who holds what)? Does a later line
   contradict an earlier one? Does each person have a reason for what they do? Is the surprise prepared by a clue, and is the question of the title really answered?
2. **Two hooks:** the overview question in line 2 ("ఈ రోజు ... తెలుసుకుందామా?"; weekend: the end of shot 1) says who the story is about and what they face, without the answer, and the middle has a clue, a wrong guess or a turn that ends open. No third one is needed.
3. **No filling.** The story lasts at least 2:40, so look for lines that only repeat or stretch. Replace each with something that happens: a try that fails, a clue, an answer, a feeling. Don't just cut: the length has to stay.
4. **Telugu.** Natural spoken Telugu, correct endings, no sentence that sounds translated, no half sentence, no hard word left unexplained. Spelled the way it is read aloud.
5. **Voices and pictures.** Every speaker has the right mark, and Ammamma goes on with `{ammamma}`. Every scene shows what its line says, with the people as `world` describes them. When you change a line, change its scene, its line in
   `english` and the numbers in `sounds` and `flow` when they no longer fit.
6. **Content.** The rules of CLAUDE.md (for a weekend story also WEEKEND.md) hold. A real rule, date or fact in the story: check it with WebSearch. The last line follows from this tale and is one warm thought.

Change only what is wrong or clearly weak: a good line stays word for word. Line 1 is never changed. Then run `STORY=<id> python ammamma/make.py check` and fix the file until it prints OK.
End with a short list: which lines you changed and why, or "No changes".
