"""Ammamma with small children around her, for her talking opening clip, drawn with the owner's ChatGPT plan. Writes ak-art/portrait/ammamma-children.png"""
from pathlib import Path
import chatgpt, make
kids = next(iter(sorted(Path('ak-ref').rglob('01.png'))))
chatgpt.ask(f"{chatgpt.RULES}{chatgpt.SHAPE}\nFilm still: story time at night on a village porch. The old grandmother of the first attached picture sits in the middle and faces the camera directly, looking into the lens with kind "
            "sparkling eyes, mouth slightly open in a gentle smile as she starts a story, one hand raised softly near her shoulder, well below her face. Medium close-up from the waist up: her face is large, sharp, in the upper middle of the picture and nothing covers it. "
            "Four small children, two girls and two boys of four to seven years in simple colourful Telugu village clothes, sit snuggled close around her on both sides, lower than her face. They look up at her, listening with wonder and happy smiles, "
            "every child with a gently CLOSED mouth, lips together, no teeth. "
            "The grandmother has exactly the same face, silver hair with white flowers, indigo cotton sari with a gold border, jewellery, colours and painting style as in the first picture. The children look like those in the second picture. "
            "Warm brass oil lamp light, softly blurred porch and deep blue night behind them. The bottom fifth of the picture is calm. No text, letters, borders or logos.\n"
            f"Style: {make.brand['look']}",Path('ak-art/portrait/ammamma-children.png'),[Path('ammamma/brand/ammamma-close.jpg'),kids])
