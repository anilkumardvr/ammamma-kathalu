"""One picture for a talking or walking clip, drawn with the owner's ChatGPT plan: PORTRAIT names it. Writes ak-art/portrait/<name>.png"""
import os
from pathlib import Path
import chatgpt
NAME = os.environ.get('PORTRAIT') or 'presenter-walk'
WHAT = {'presenter-walk':(['presenter-start.jpg'],
  "Film still, the moment just BEFORE the attached picture, in exactly the same room, light and painting style, with exactly the same young man. He is seen FROM BEHIND, walking away from the camera in a relaxed, confident stride towards his desk in the cosy study: "
  "the back of his head with the same wavy black hair, his navy blue sleeveless jacket and mustard yellow kurta from the back, beige trousers, one foot in front of the other, arms swinging naturally. His face is NOT visible at all. He is shown from the knees up, in the middle of the picture, "
  "large enough to fill about three quarters of its height. The same bookshelves on the left, the same round window with stars on the right, the same brass telescope, the same glowing globe on the wooden desk, warm golden light, deep navy shadows, golden dust in the air. "
  "Dark ink outlines, hand-painted gouache texture. Exactly one person. No text, letters, borders or logos.")}
refs, words = WHAT[NAME]
chatgpt.ask(f'{chatgpt.RULES}{chatgpt.SHAPE}\n{words}',Path(f'ak-art/portrait/{NAME}.png'),[Path(r) for r in refs])
