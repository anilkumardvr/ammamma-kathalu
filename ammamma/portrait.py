"""A picture of Ammamma with the children for one of her talking clips (ammamma/talking/), drawn with the owner's ChatGPT plan.
Writes ak-art/portrait/ammamma-goodbye.png. ammamma/brand/ammamma-with-children.jpg (the opening) is the reference for every face."""
from pathlib import Path
import chatgpt, make
chatgpt.ask(f"{chatgpt.RULES}{chatgpt.SHAPE}\nFilm still, the last moment of story time, the same evening on the same village porch as in the attached picture, with exactly the same grandmother and the same four children: same faces, hair, clothes, "
            "jewellery, colours and painting style. The grandmother sits in the middle and faces the camera directly, looking into the lens with loving, encouraging eyes, mouth slightly open in a gentle smile. Medium close-up from the waist up: her face is large, sharp, "
            "in the upper middle of the picture and nothing covers it. One arm is softly around the children beside her, her other hand is raised beside her shoulder with an open palm, ready to wave goodbye, well away from her face. "
            "The four children cuddle against her on both sides, lower than her face, and now look into the camera too, happy and a little sleepy, two of them with a small raised hand ready to wave. Every child smiles with a gently CLOSED mouth, lips together, no teeth. "
            "Late evening: deeper blue starry sky, a big soft full moon between the leaves, warm brass oil lamp light, a few fireflies. The bottom fifth of the picture is calm. No text, letters, borders or logos.\n"
            f"Style: {make.brand['look']}",Path('ak-art/portrait/ammamma-goodbye.png'),[Path('ammamma/brand/ammamma-with-children.jpg')])
