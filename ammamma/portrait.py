"""One close picture of Ammamma for the lip-sync test, drawn with the owner's ChatGPT plan. Writes ak-art/portrait/ammamma.png"""
from pathlib import Path
import chatgpt, make
ref = next(iter(sorted(Path('ak-ref').rglob('01.png'))))
chatgpt.ask(f"{chatgpt.RULES}{chatgpt.SHAPE}\nFilm still: a warm close-up from the chest up of the old grandmother in the attached picture, alone. She faces the camera directly, looks into the lens with "
            "kind sparkling eyes and speaks to the children, mouth slightly open in a gentle smile, one hand raised softly near her shoulder, well below her face. Her porch at night behind her, softly blurred, warm oil lamp light. "
            f"Exactly the same face, silver hair, indigo cotton sari with a gold border, jewellery, colours and painting style as in the attached picture. No other people. No text, letters, borders or logos.\nStyle: {make.brand['look']}",
            Path('ak-art/portrait/ammamma.png'),[ref])
