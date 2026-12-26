"""Mouth shapes for talking characters, drawn with the owner's ChatGPT plan: the same picture again with another mouth.
  python ammamma/mouths.py NAME PICTURE "who speaks" [more groups of three]   writes ak-art/mouths/NAME/<shape>.png"""
import subprocess as sp, sys
from pathlib import Path
import chatgpt

SHAPES = {'closed':'the mouth gently closed, lips together, no teeth visible, as when saying "m"',
          'small':'the mouth slightly open and a little wide, the upper teeth just visible, as when saying "eh"',
          'wide':'the mouth clearly open, jaw lowered, dark inside, the upper teeth and the tongue visible, as when saying "aah"',
          'round':'the lips pushed forward into a small round open "o", as when saying "oh"',
          'blink':'both eyes softly closed as in a blink, the mouth gently closed'}

if __name__=='__main__':
    for name,pic,who in zip(*[iter(sys.argv[1:])]*3):
        src = next(iter(sorted(Path().glob(pic)))); base = Path('ak-art/mouths')/name; base.mkdir(parents=True,exist_ok=True)
        sp.run(['ffmpeg','-v','error','-y','-i',str(src),str(base/'base.png')],check=True)
        for shape,how in SHAPES.items():
            chatgpt.ask(f'{chatgpt.RULES}{chatgpt.SHAPE}\nEdit the attached picture. It is one animation frame, and the new picture must be the next frame of the same shot: '
                        f'the same framing, the same size and position of everything, the same head position and angle, pose, clothes, background, light, colours and painting style. '
                        f'Change only this: {who} now has {how}. Keep the same person, face shape, eyes and moustache unless named here. Nothing else moves. No text.',base/f'{shape}.png',[base/'base.png'])
            print(name,shape,flush=True)
