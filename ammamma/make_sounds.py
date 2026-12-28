"""Makes a few sounds or short pieces of music with ElevenLabs, by hand (.github/workflows/sounds.yml).

SOUNDS is a JSON list: [["name", "sound" or "music", seconds, "what is heard"], ...]. Each becomes sounds/<name>.wav."""

import json
import os
import re
from pathlib import Path

import numpy as np
import providers
from scipy.io import wavfile

OUT = Path('sounds')


def make(kind, seconds, text):
    if kind == 'music':
        body = {'prompt': text, 'music_length_ms': int(seconds * 1000), 'model_id': 'music_v2_5'}
        return providers.extra('music', {**body, 'force_instrumental': True}, 'Music', 'music')
    body = {'text': text, 'duration_seconds': seconds, 'prompt_influence': 0.5, 'model_id': 'eleven_text_to_sound_v3'}
    return providers.extra('sound-generation', body, 'Sound effect', 'sound effect')


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    print('Credits before:', providers.credits_left())
    for name, kind, seconds, text in json.loads(os.environ['SOUNDS']):
        if not re.fullmatch(r'[a-z0-9-]+', name):
            raise SystemExit('A name has small letters, digits and dashes only')
        x = make(kind, seconds, text)
        if x is None:
            print(f'{name}: nothing')
            continue
        wavfile.write(OUT / f'{name}.wav', providers.SR, (32767 * np.clip(x, -0.99, 0.99)).astype(np.int16))
        print(f'{name}: {len(x) / providers.SR:.1f} s')
    print('Credits after:', providers.credits_left())
