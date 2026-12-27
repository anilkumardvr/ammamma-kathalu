"""Only in the private studio: draws the missing pictures of STORY, several at the same time, and nothing else.

The studio's minutes are the only ones GitHub counts, so this needs no numpy and no ffmpeg (the public repository frames the pictures)
and it fits the small ubuntu-slim machine, which costs a third and stops after 15 minutes: after SECONDS it ends with code 75 = go on in a new run.
"""

import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import chatgpt
import yaml


def opens_with_clip(story):
    """Ammamma's talking clip opens every daily story: its first shot needs no picture"""
    return bool(story.get('long') and not story.get('wide')) and Path('ammamma/talking/opening.mp4').is_file()


def jobs(story):
    """(number of the picture, its scene) for every picture the story needs, the cover last; numbered like make.py does"""
    n = len(story['shots'])
    numbers = story.get('pictures') or list(range(1, n + 2))
    out = [(numbers[i], x[1]) for i, x in enumerate(story['shots']) if not (story.get('wide') and x[1] == 'same')]
    out = out[1:] if opens_with_clip(story) and story['shots'] else out
    out += [(numbers[n], story['cover'])] if story.get('cover') else []
    return out + ([(chatgpt.TALL, story['cover_tall'])] if story.get('cover_tall') else [])


def run(name, together=4, seconds=600):
    f = next(p for p in (Path('ammamma/stories', f'{name}.yaml'), Path('ammamma', f'{name}.yaml')) if p.is_file())
    story = yaml.safe_load(f.read_text(encoding='utf-8'))
    look = yaml.safe_load(Path('ammamma/brand.yaml').read_text(encoding='utf-8'))['look']
    if story.get('long') and story.get('wide') is True:
        chatgpt.SHAPE, look = chatgpt.WIDE, look.replace('Vertical 9:16', 'Widescreen 16:9')
    folder, start = Path('ak-art') / name, time.monotonic()
    todo = [j for j in jobs(story) if not (folder / f'{j[0]:02}.png').is_file()]
    print(f'{name}: {len(todo)} pictures to draw', flush=True)

    def one(job):
        if time.monotonic() - start > seconds:
            return False
        chatgpt.draw(job[0] - 1, job[1], story, look, folder)
        print(f'Picture {job[0]:02} is ready ({time.monotonic() - start:.0f} s)', flush=True)
        return True

    if not todo:
        return True
    done = [one(todo[0])]  # alone: it makes the character sheet, and ChatGPT renews the sign-in here if it has to
    chatgpt.TOGETHER = True
    with ThreadPoolExecutor(together) as pool:
        waiting = [pool.submit(one, j) for j in todo[1:]]
        try:
            done += [w.result() for w in waiting]
        except LookupError:
            for w in waiting:
                w.cancel()
            pool.shutdown(wait=True)
            chatgpt.TOGETHER = False
            print('::warning::Codex no longer names its pictures by session: drawing one after the other')
            done = [one(j) for j in todo]
        except SystemExit:  # the limit: no new pictures, the ones being drawn are kept
            for w in waiting:
                w.cancel()
            raise
    return all(done)


if __name__ == '__main__':
    if not run(os.environ['STORY']):
        print('Time is up on this small machine: a new run goes on')
        sys.exit(75)
