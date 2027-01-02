"""Run from repository root. No publishing or Git operations."""

import json
import os
import re
import subprocess as sp
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import chatgpt
import ending
import intro
import numpy as np
import providers
import soft
import yaml
from scipy.io import wavfile

from quality import audio, config

A = Path('ammamma')
OUT = Path('out')
WORK = Path('ak-work') / os.getenv('STORY', 'fireflies')
STORY = os.getenv('STORY', 'fireflies')
if not STORY.replace('-', '').replace('_', '').isalnum():
    sys.exit('Unknown story')
brand = yaml.safe_load((A / 'brand.yaml').read_text())
SFILE = next((f for f in (A / f'{STORY}.yaml', A / 'stories' / f'{STORY}.yaml') if f.is_file()), None)
if not SFILE:
    sys.exit(f'No story file for {STORY} (ammamma/{STORY}.yaml or ammamma/stories/{STORY}.yaml)')
story = yaml.safe_load(SFILE.read_text(encoding='utf-8'))
# the spoken goodbye: "follow for more stories", one of brand.yaml's cta lines, picked per story so it varies
# audience: everyone (weekend stories since January 9 2027) = for all ages, not made for kids; every other story is for children
EVERYONE = story.get('audience') == 'everyone'
if EVERYONE:
    brand.update({k: brand['everyone'][k] for k in ('weekend_cta', 'reel')})
# A daily story has one form, for Instagram and YouTube alike (the owner's wish of 2026-12-31): Ammamma alone with one short line, the logo, the
# overview question, the tale, her goodbye; nobody is spoken to as a child. The file itself keeps the older line 1. FORMAT=older makes the older form.
YOUTUBE = (
    sys.argv[1:2] in (['voice'], ['render'], ['preview'], ['credits'])
    and os.getenv('FORMAT') != 'older'
    and story.get('long') is True
    and story.get('wide') is not True
    and all((A / 'talking' / f'youtube-{x}.mp4').is_file() for x in ('opening', 'goodbye'))
)
if YOUTUBE:
    story['shots'][0][0] = brand['youtube']['opening']
    for x in story['shots']:
        x[0] = config.neutral(x[0])
    brand['cta'] = [brand['youtube']['goodbye']]
CTAS = brand.get('cta') or ['మరిన్ని కథల కోసం అమ్మమ్మ కథలు ఫాలో అవ్వండి!']
CTA = story.get('cta') or CTAS[sum(map(ord, STORY)) % len(CTAS)]
# long tales come in parts, one a day: part: [1, 3]
PART = story.get('part')
if PART is not None:
    if not (
        isinstance(PART, list)
        and len(PART) == 2
        and all(isinstance(x, int) for x in PART)
        and 1 <= PART[0] <= PART[1] <= 4
        and PART[1] > 1
        and STORY.endswith(f'-p{PART[0]}')
    ):
        sys.exit('part must be [number, total] with 2 to 4 parts, in a file named <id>-p<number>.yaml')
    if PART[0] < PART[1]:
        CTA = brand['continued'][PART[0] % len(brand['continued'])]
LABEL = ('చివరి భాగం' if PART[0] == PART[1] else ['మొదటి భాగం', 'రెండో భాగం', 'మూడో భాగం'][PART[0] - 1]) if PART else ''
shots = story['shots']
# long: true = the channel's story format since Dec 25 2026: 12 to 20 shots, as long as the telling needs (2:40 to 2:58)
LONG = story.get('long') is True
# wide: true (with long: true) = the big weekend story for YouTube: 1920x1080, 30 to 66 shots, rules in WEEKEND.md. A shot whose
# scene is "same" goes on with the picture before it, seen from nearer.
WIDE = LONG and story.get('wide') is True
W, H = (1920, 1080) if WIDE else (1080, 1920)
# REEL=1 (voice, render and cover only): the first half of a weekend story as a vertical Reel for Instagram. It stops after shot
# "teaser" and Ammamma's goodbye line sends the viewer to YouTube. The widescreen picture stands whole in the middle.
REEL = WIDE and os.getenv('REEL') == '1'
if REEL:
    if not brand.get('reel'):
        sys.exit('ammamma/brand.yaml has no reel line')
    OUT, LONGEST, CTA = Path('reel'), 178, brand['reel']
    OUT.mkdir(exist_ok=True)
    shots[:] = shots[: story['teaser']]
    asked = re.split(r'(?<=[.!?…])\s+', shots[0][0].strip())[-1]  # the overview question at the end of line 1
    shots[0][0] = brand['everyone']['opening'] if EVERYONE else brand['reel_opening']  # Instagram keeps its opening
    if asked.endswith(brand['overview']):
        shots[0][0] += ' ' + asked
    N = len(shots)
PW, PH = (1080, 1920) if REEL else (W, H)  # the finished frame
STAND = (
    'split[a][b];[b]scale=-2:270,crop=152:270,gblur=sigma=12,scale=1080:1920:flags=bicubic,eq=brightness=-0.1:saturation=0.9[bg];'
    '[a]scale=1080:608[mid];[bg][mid]overlay=0:570'
)
# the subscribe question: spoken after line 1, on its picture. On YouTube the tale follows at once (the owner's wish of 2026-12-27)
ASK = brand['ask'] if LONG and not YOUTUBE and (REEL or not WIDE) else None
# `pictures` (only by hand): the number under which each shot's picture is kept, the cover's last. So a story can get more shots without
# drawing again what is there: [1,2,10,3,...,11].
PICTURES = story.get('pictures') or list(range(1, len(shots) + 2))


def drawn(i):
    return i - 1 if WIDE and shots[i][1] == 'same' else i


if WIDE:
    CTA, chatgpt.SHAPE, brand['look'] = (
        brand['reel'] if REEL else brand['weekend_cta'],
        chatgpt.WIDE,
        brand['look'].replace('Vertical 9:16', 'Widescreen 16:9'),
    )
N = len(shots)
LONGEST = 600 if WIDE else 176  # with the two seconds of the logo still under the three minutes of a Short
SHORTEST = 158 if YOUTUBE else 160  # with the logo a daily story lasts at least 2:40 (the owner's wish of 2026-12-27)
INTRO = (
    A / 'brand/intro.mp4'
)  # the logo for two seconds, after her opening and before the tale (the owner's wish of 2026-12-28)
if WIDE or not LONG or not INTRO.is_file():
    INTRO = None
# before a long story: the opening with the swing, then the notice about jump scares (the owner's wishes of 2026-12-27)
BEFORE = [f for f in (A / 'brand/opening.mp4', A / 'brand/notice.mp4') if f.is_file()]
TOTAL = 1500  # frames; a long story sets its own in render()
plain = providers.plain  # a line without its voice directions, such as [laughs]
# optional sound effects: {shot number: what is heard}, at most four
sounds = story.get('sounds') or {}
if REEL:
    sounds = {k: v for k, v in sounds.items() if k <= N}
MORE = (
    {k: v[2:] for k, v in sounds.items() if isinstance(v, list) and len(v) == 4} if isinstance(sounds, dict) else {}
)  # a second sound in the same line: [word, sound, word, sound]
AT = (
    {k: v[0] for k, v in sounds.items() if isinstance(v, list)} if isinstance(sounds, dict) else {}
)  # the word at which a sound starts
if AT:
    sounds = {k: v[1] if isinstance(v, list) else v for k, v in sounds.items()}
if any(w not in plain(shots[k - 1][0]) for k, w in [*AT.items(), *((k, v[0]) for k, v in MORE.items())]):
    sys.exit('sounds: a word is not in the line of its shot')
if len(PICTURES) != N + 1 or len(set(PICTURES)) != N + 1:
    sys.exit('pictures needs one number for every shot and one for the cover')
if (
    not isinstance(sounds, dict)
    or len(sounds) > (24 if WIDE else 7)
    or any(k not in range(1, N + 1) or not isinstance(v, str) or not 5 <= len(v) <= 200 for k, v in sounds.items())
):
    sys.exit('sounds must map up to seven shot numbers to a short English description')
if (
    not REEL
    and not (30 <= N <= 66 if WIDE else 8 <= N <= 20 if LONG else N == 10)
    or any(len(x) != 3 or x[2] not in ['flight', 'rain', 'mist', 'glow', 'swarm'] for x in shots)
):
    sys.exit(
        'Expected ' + ('30 to 66' if WIDE else '8 to 20' if LONG else 'ten') + ' narrated shots with supported effects'
    )
WORK.mkdir(exist_ok=True, parents=True)
OUT.mkdir(exist_ok=True)


def run(*cmd):
    sp.run(list(map(str, cmd)), check=True)


def ff(*cmd):
    run('ffmpeg', '-loglevel', 'error', '-y', *cmd)


# Ammamma's own talking clips, made once with ElevenLabs lip-sync and used in every story: ammamma/talking/opening.mp4 (line 1 and the
# subscribe line) and goodbye.mp4 (the goodbye). Their lips fit one recording of these lines, kept in ammamma/voice/ and used every time.
OPENING = 'పిల్లలూ, ఈ రోజు కథ వింటారా?'
LEAD = 0 if YOUTUBE else 5 / 24  # goodbye.mp4 starts LEAD seconds before her first word


def talking(name):
    f = A / 'talking' / f'{"youtube-" * YOUTUBE}{name}.mp4'
    on = str(os.getenv('TALKING') or brand.get('talking') or 'off').lower() in ('on', 'true')
    fits = (
        LONG
        and not WIDE
        and brand['opening_speed'] == 1
        and story.get('opening_speed', 1) == 1
        and (
            shots[0][0] == (brand['youtube']['opening'] if YOUTUBE else OPENING)
            if name == 'opening'
            else CTA == CTAS[0] and len(CTAS) == 1
        )
    )
    return f if on and fits and f.is_file() else None


def clip(i):
    """a ready-made animated clip for shot i (0-9), or None: ammamma/clips/<id>/NN.mp4 for one story,
    ammamma/clips/ammamma-opening.mp4 (Ammamma starts a story for the children) as the first shot of every Betaal tale, and
    ammamma/clips/betaal-ending.mp4 (Betaal flies back to the banyan tree) as the last shot of every Betaal tale.
    A part that goes on tomorrow ends on its own cliffhanger, so it keeps its own picture."""
    if WIDE:
        return None
    if i == 0 and talking('opening'):
        return talking('opening')
    own = A / 'clips' / STORY / f'{i + 1:02}.mp4'
    if own.is_file():
        return own
    opening, ending = A / 'clips' / 'ammamma-opening.mp4', A / 'clips' / 'betaal-ending.mp4'
    if i == 0 and STORY.startswith('betaal') and opening.is_file():
        return opening
    if i == N - 1 and STORY.startswith('betaal') and not (PART and PART[0] < PART[1]) and ending.is_file():
        return ending
    return None


FIT = f'scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H}'


def clip_frames(src, n):
    """ffmpeg command giving exactly n frames of a clip: slowed by at most 15%, then the last frame is held. A talking clip is never slowed"""
    length = float(
        sp.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(src)])
    )
    slow = 1 if Path(src).parent.name == 'talking' else min(1.15, max(1, n / 30 / length))
    return [
        'ffmpeg',
        '-v',
        'error',
        '-i',
        str(src),
        '-an',
        '-vf',
        f'setpts=PTS*{slow:.4f},fps=30,{FIT},tpad=stop=-1:stop_mode=clone',
        '-frames:v',
        str(n),
        '-pix_fmt',
        'rgb24',
        '-f',
        'rawvideo',
        '-',
    ]


SOFT = (os.getenv('MOTION') or brand.get('motion')) == 'soft' and LONG and not WIDE


def moving_map(i):
    """what moves in picture i, for soft.cpp. The figures are found by .soft/bin/python (mediapipe); without it only the rest moves"""
    raw, out, tool = WORK / f'{i}.rgb', WORK / f'{i}.mask', Path(os.getenv('SOFT_PYTHON') or '.soft/bin/python')
    mask = None
    if tool.is_file():
        r = sp.run(
            [str(tool), str(A / 'soft.py'), 'mask', str(W), str(H), str(raw), str(out)], capture_output=True, text=True
        )
        if r.returncode:
            print(f'::warning::No figures for picture {i + 1}: {r.stderr[-200:]}')
        else:
            mask = np.fromfile(out, np.uint8).reshape(H, W) / 255
    both = WORK / f'{i}.soft'
    both.write_bytes(raw.read_bytes() + soft.field(np.fromfile(raw, np.uint8).reshape(H, W, 3), mask).tobytes())
    return both


def art():
    for i, (_, scene, _) in enumerate(shots):
        if drawn(i) != i:
            (WORK / f'{i}.rgb').write_bytes((WORK / f'{i - 1}.rgb').read_bytes())
            continue
        if clip(i):  # already animated: no picture to draw
            print(f'Shot {i + 1}/{N} uses {clip(i)}', flush=True)
            ff('-i', clip(i), '-vf', FIT, '-frames:v', '1', '-pix_fmt', 'rgb24', '-f', 'rawvideo', WORK / f'{i}.rgb')
            continue
        prompt = ' '.join(
            [scene + '.', brand['look'], 'Continuity reference, only include characters named in shot:', story['world']]
        )
        print(f'Illustration {i + 1}/{N}', flush=True)
        no = PICTURES[i]
        local = next(
            (
                A / 'art' / STORY / f'{no:02}{e}'
                for e in ('.png', '.jpg', '.jpeg', '.webp')
                if (A / 'art' / STORY / f'{no:02}{e}').exists()
            ),
            A / 'art' / STORY / f'{no:02}.png',
        )
        if os.getenv('ART_SOURCE') == 'chatgpt' and not local.exists():
            sys.exit(f'Picture {i + 1:02} for {STORY} is not in ammamma/art/{STORY}/ yet (ChatGPT uploads them).')
        # Frame the individual film shots from the bundled production sheets.
        if STORY == 'fireflies' and not local.exists():
            sheet = local.parent / ('opening.png' if i < 6 else 'ending.png')
            if sheet.is_file():
                x, y, w, h = [
                    (4, 4, 370, 674),
                    (385, 4, 356, 674),
                    (753, 4, 392, 674),
                    (4, 690, 370, 670),
                    (385, 690, 356, 670),
                    (753, 690, 392, 670),
                    (5, 5, 458, 824),
                    (477, 5, 458, 824),
                    (5, 843, 458, 824),
                    (477, 843, 458, 824),
                ][i]
                ff(
                    '-i',
                    sheet,
                    '-vf',
                    f'crop={w}:{h}:{x}:{y},scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920',
                    '-frames:v',
                    '1',
                    '-pix_fmt',
                    'rgb24',
                    '-f',
                    'rawvideo',
                    WORK / f'{i}.rgb',
                )
                continue
        data = (
            local.read_bytes()
            if local.exists()
            else chatgpt.draw(no - 1, scene, story, brand['look'], Path('ak-art') / STORY)
            if os.getenv('ART_SOURCE') == 'codex'
            else providers.draw(prompt, story['seed'], short=f'{scene}. {story["world"][:300]}')
        )
        if not data:
            sys.exit('Empty illustration')
        src = WORK / f'{i}{local.suffix if local.exists() else ".png"}'
        src.write_bytes(data)
        ff('-i', src, '-vf', FIT, '-frames:v', '1', '-pix_fmt', 'rgb24', '-f', 'rawvideo', WORK / f'{i}.rgb')


def pictures():
    art()
    cover_art(os.getenv('ART_SOURCE', ''))


def cover_art(source):
    """the picture behind the thumbnail: its own drawing when there is one, else a strong shot of the story"""
    own = next((f for e in ('.png', '.jpg', '.jpeg', '.webp') if (f := A / 'art' / STORY / f'cover{e}').exists()), None)
    data = (
        own.read_bytes()
        if own
        else chatgpt.draw(PICTURES[N] - 1, story['cover'], story, brand['look'], Path('ak-art') / STORY)
        if source == 'codex' and story.get('cover')
        else None
    )
    if data:
        src = WORK / 'cover.src'
        src.write_bytes(data)
        ff('-i', src, '-vf', FIT, '-frames:v', '1', '-pix_fmt', 'rgb24', '-f', 'rawvideo', WORK / 'cover.rgb')
    else:
        (WORK / 'cover.rgb').write_bytes((WORK / '3.rgb').read_bytes())


def wrap(title):
    """one to three lines, as even as possible"""
    w = title.split()
    best = [title]
    for cuts in (
        [()] + [(i,) for i in range(1, len(w))] + [(i, j) for i in range(1, len(w)) for j in range(i + 1, len(w))]
    ):
        lines = [' '.join(w[x:y]) for x, y in zip((0,) + cuts, cuts + (len(w),))]
        if len(best) > 1 and len(lines) > len(best) and max(map(len, best)) <= 11:
            break
        if max(map(len, lines)) < max(map(len, best)):
            best = lines
    return best


def cover():
    """out/cover.jpg: the thumbnail. All lettering sits low, inside the middle 3:4 area that the profile grid shows."""
    if WIDE:
        return wide_cover()
    portrait(WORK / 'cover.rgb', story['title'])


def portrait(picture, title):
    """out/cover.jpg from an upright picture: the look of the channel's profile grid"""
    px = np.frombuffer(picture.read_bytes(), np.uint8).reshape(1920, 1080, 3).astype(np.float32)
    lines = wrap(title)
    size = int(min(300, 940 / (0.225 * max(map(len, lines)))))
    pitch = int(size * 0.66)
    last = 1470
    first = last - pitch * (len(lines) - 1)
    top = first - pitch * (1.7 if LABEL else 1)
    shade = 1 - 0.88 * np.clip((np.arange(1920, dtype=np.float32) - top + 260) / 420, 0, 1)
    tint = np.array([42, 10, 34], np.float32)  # deep plum, the channel's own colour
    px = px * shade[:, None, None] + tint * (1 - shade)[:, None, None] * 0.9
    (WORK / 'cover2.rgb').write_bytes(np.clip(px, 0, 255).astype(np.uint8).tobytes())
    ass = f"""[Script Info]
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Title,Ramabhadra,{size},&H0055D0FF,&H00FFFFFF,&H00220A2A,&H90000000,0,0,0,0,100,100,0,0,1,12,6,5,0,0,0,1
Style: Name,Ramabhadra,120,&H00FFFFFF,&H00FFFFFF,&H00220A2A,&H90000000,0,0,0,0,100,100,0,0,1,6,2,5,0,0,0,1
Style: Part,Noto Sans Telugu,68,&H00220A2A,&H00FFFFFF,&H0055D0FF,&H0055D0FF,-1,0,0,0,100,100,0,0,3,18,0,5,0,0,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    say = lambda style, y, text: f'Dialogue: 0,0:00:00.00,0:00:09.00,{style},,0,0,0,,{{\\pos(540,{int(y)})}}{text}\n'
    for i, line in enumerate(lines):
        # the Telugu display font has no digits or punctuation: those come from Noto, at a matching height
        ass += say(
            'Title',
            first + i * pitch,
            re.sub(r'[0-9?!.,:;-]+', lambda m: f'{{\\fs{int(size * 0.55)}}}{m[0]}{{\\fs{size}}}', line),
        )
    ass += say('Name', 1625, brand['name'])
    if LABEL:
        ass += say('Part', first - pitch * 0.98, LABEL)
    (WORK / 'cover.ass').write_text(ass)
    ff(
        '-f',
        'rawvideo',
        '-pix_fmt',
        'rgb24',
        '-s',
        '1080x1920',
        '-i',
        WORK / 'cover2.rgb',
        '-vf',
        f'ass={WORK}/cover.ass:fontsdir={A}/fonts',
        '-frames:v',
        '1',
        '-q:v',
        '2',
        OUT / 'cover.jpg',
    )
    print('Thumbnail ready')


def reel_cover():
    """reel/cover.jpg: the story's own portrait picture with the title, like every daily Reel (the owner's wish of 2026-12-27).
    A story without one gets the YouTube thumbnail in the vertical frame"""
    own = (A / 'art' / STORY / f'{chatgpt.TALL}.jpg', Path('ak-art') / STORY / f'{chatgpt.TALL}.png')
    tall = next((f for f in own if f.is_file()), None)
    if tall:
        size = 'scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920'
        ff('-i', tall, '-vf', size, '-frames:v', '1', '-pix_fmt', 'rgb24', '-f', 'rawvideo', WORK / 'tall.rgb')
        return portrait(WORK / 'tall.rgb', story['thumb'])
    head = (WORK / 'titles.ass').read_text().split('Dialogue')[0]
    (WORK / 'reel.ass').write_text(
        head
        + f'Dialogue: 0,0:00:00.00,0:00:09.00,Name,,0,0,0,,{{\\pos(540,330)}}{story["thumb"]}\nDialogue: 0,0:00:00.00,0:00:09.00,Foot,,0,0,0,,{{\\pos(540,1330)}}{brand["reel_foot"]}\n'
    )
    ff(
        '-i',
        OUT / 'wide.jpg',
        '-vf',
        f'scale=1920:1080,{STAND},ass={WORK}/reel.ass:fontsdir={A}/fonts',
        '-frames:v',
        '1',
        '-q:v',
        '2',
        OUT / 'cover.jpg',
    )
    print('Reel cover ready')


def wide_cover():
    """out/cover.jpg, 1280x720: the picture with its subject on the right, two to four big words on the left"""
    px = np.frombuffer((WORK / 'cover.rgb').read_bytes(), np.uint8).reshape(H, W, 3).astype(np.float32)
    keep = np.clip((np.arange(W, dtype=np.float32) - 250) / 1000, 0.12, 1)[None, :, None]
    tint = np.array([42, 10, 34], np.float32)
    (WORK / 'cover2.rgb').write_bytes(np.clip(px * keep + tint * (1 - keep) * 0.9, 0, 255).astype(np.uint8).tobytes())
    lines = wrap(story['thumb'])
    size = int(min(480 if len(lines) < 3 else 440, 1000 / (0.225 * max(map(len, lines)))))
    pitch = int(size * 0.64)
    first = 455 - pitch * (len(lines) - 1) // 2
    ass = f"""[Script Info]
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Title,Ramabhadra,{size},&H0055D0FF,&H00FFFFFF,&H00220A2A,&H90000000,0,0,0,0,100,100,0,0,1,14,6,4,0,0,0,1
Style: Name,Ramabhadra,110,&H00FFFFFF,&H00FFFFFF,&H00220A2A,&H90000000,0,0,0,0,100,100,0,0,1,6,2,4,0,0,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    for i, line in enumerate(lines):
        ass += f'Dialogue: 0,0:00:00.00,0:00:09.00,Title,,0,0,0,,{{\\pos(70,{first + i * pitch})}}{line}\n'
    ass += f'Dialogue: 0,0:00:00.00,0:00:09.00,Name,,0,0,0,,{{\\pos(76,965)}}{brand["name"]}\n'
    (WORK / 'cover.ass').write_text(ass)
    ff(
        '-f',
        'rawvideo',
        '-pix_fmt',
        'rgb24',
        '-s',
        f'{W}x{H}',
        '-i',
        WORK / 'cover2.rgb',
        '-vf',
        f'ass={WORK}/cover.ass:fontsdir={A}/fonts,scale=1280:720',
        '-frames:v',
        '1',
        '-q:v',
        '2',
        OUT / ('wide.jpg' if REEL else 'cover.jpg'),
    )
    if REEL:
        return reel_cover()
    print('Thumbnail ready')


SCARES = (
    'SCARE 1',
    'SCARE 2',
)  # the two jump-scare hits of the ghost stories, made once from the owner's starred sounds: ammamma/sounds/
LIBRARY = {
    f'LIB {f.stem}' for f in (A / 'sounds').glob('*.mp3') if not f.stem.startswith('scare')
}  # ready sounds after the owner's starred ones: no credits
for w in [v for v in sounds.values()] + [v[1] for v in MORE.values()] if isinstance(sounds, dict) else []:
    if str(w).startswith('LIB') and w not in LIBRARY:
        sys.exit(f'sounds: {w} is not in the library: ' + ', '.join(sorted(LIBRARY)))


def sound(what):
    return library(what) if what in SCARES or what in LIBRARY else providers.sound(what)


def library(what, kind='sound effect'):
    """one of the owner's starred ElevenLabs sounds: ammamma/sounds/"""
    f = A / 'sounds' / f'{what.lower().removeprefix("lib ").replace(" ", "-")}.mp3'
    audio.used(f, kind, library=True)
    return providers.decode(f.read_bytes())


def pause(speech, n, quick):
    """seconds of silence between the lines of a daily story: a quick reading gets longer pauses and a slow one shorter ones, so that the
    video lasts at least 2:40 and under three minutes. The voice itself keeps its pace: only then her talking clips fit her lips"""
    free = n - quick
    total = speech + 0.42 + quick * 0.32 + free * 0.4
    low, high = SHORTEST - 0.8, LONGEST - 2.5
    return min(0.75, max(0.2, 0.4 + (max(0, low - total) - max(0, total - high)) / free))


def voice():
    sr = providers.SR
    providers.MOOD, providers.TELLER = (
        (brand.get('weekend_mood') or '', brand.get('weekend_teller') or {}) if WIDE else ('', {})
    )
    providers.LISTEN_ALL = story.get('listen') == 'all'
    if WIDE:
        os.environ.setdefault('AUDIO_CREDITS', str(config.settings()['audio']['most_credits_wide']))
    parts = [shot[0] for shot in shots] + [CTA]
    if ASK:
        parts.insert(1, ASK)
    clips = []
    spoken = []
    quick = (
        (0,) if LONG and not ASK else (0, 1, 2) if LONG and not (PART and PART[0] > 1) else (1,) if ASK else ()
    )  # the opening lines follow each other closely
    for i, line in enumerate(parts):
        print(f'Narration {i + 1}/{len(parts)}', flush=True)
        clip, times = (
            providers.dialogue(line, brand['voices']) if providers.WHO.search(line) else providers.narrate(line)
        )
        if i in quick:
            clip, times = providers.faster(clip, times, story.get('opening_speed', brand['opening_speed']))
        spoken.append(times)
        if len(clip) < sr or not np.isfinite(clip).all() or np.std(clip) < 0.001:
            sys.exit(f'Invalid narration on line {i + 1}')
        clips.append(clip)
    # Place silence between lines before making any small global tempo adjustment.
    speech = sum(map(len, clips)) / sr
    gap = (
        0.4
        if WIDE or PART
        else pause(speech, len(parts), len(quick))
        if LONG
        else min(1.55, max(0.22, (49 - speech - 0.6) / len(parts)))
    )
    seq = [np.zeros(int((0.02 if YOUTUBE else 0.12 if quick else 0.3) * sr))]
    lines = []
    for i, (clip, times) in enumerate(zip(clips, spoken)):
        start = sum(map(len, seq)) / sr
        lines.append(
            dict(start=start, end=start + len(clip) / sr, words=times and [[start + a, start + b] for a, b in times])
        )
        k = i if not ASK or i == 0 else i - 1  # after a line with a sound a ghost story holds its breath
        seq.extend(
            [
                clip,
                np.zeros(
                    int(
                        (
                            0.9
                            if WIDE and k + 1 in sounds and (i != 0 or not ASK)
                            else min(gap, 0.32)
                            if i in quick
                            else gap
                        )
                        * sr
                    )
                ),
            ]
        )
    seq.append(np.zeros(int(0.3 * sr)))
    y = np.concatenate(seq)
    data = WORK / 'data'
    data.mkdir(exist_ok=True)
    wavfile.write(data / 'narration.wav', sr, (y / np.max(np.abs(y)) * 28000).astype(np.int16))
    (data / 'lines.json').write_text(json.dumps(dict(duration=len(y) / sr, lines=lines)))
    for old in data.glob('*.npy'):
        old.unlink()
    lead = brand['weekend_music'] if WIDE and brand.get('weekend_music') else brand['music']
    theme = providers.music(
        ' '.join(lead.split())
        + f' The mood of this piece: {audio.music_of(story, STORY, WIDE)}. An original instrumental composition.',
        50 if WIDE else config.settings()['audio']['music_seconds'],
        STORY,
    )
    np.save(data / 'theme.npy', theme)
    for name in sorted({NIGHT.get(x[2], NIGHT['']) for x in shots}):
        np.save(data / f'{name}.npy', library(name, 'ambience'))
    for k, what in sounds.items():
        np.save(data / f'sound{k}.npy', sound(what))
    for k, (_, what) in MORE.items():
        np.save(data / f'sound{k}b.npy', sound(what))
    audio.save(OUT, STORY)


def level(x, rms):
    return x * min(rms / max(1e-6, float(np.sqrt(np.mean(x**2)))), 0.9 / max(1e-6, float(np.max(np.abs(x)))))


def theme():
    """the channel's composed theme, or None to use the built-in score"""
    f = WORK / 'data/theme.npy'
    if not f.exists():
        return None
    sr = 44100
    n = TOTAL // 30 * sr
    x = level(np.load(f)[: sr * 50].astype(np.float64), 0.075)
    y = np.zeros(n)
    fade = min(3 * sr, len(x) // 3)
    x[-fade:] *= np.linspace(1, 0, fade)
    if n > len(x):
        x[: fade // 3] *= np.linspace(0, 1, fade // 3)  # a long story hears the theme again and again, softly joined
    for a in range(0, n, max(1, len(x) - fade)):
        b = min(n, a + len(x))
        y[a:b] += x[: b - a]
    y[-3 * sr :] *= np.linspace(1, 0, 3 * sr)
    return y


def heard(k, cuts, word=None):
    """where the sound of shot k starts: at its word when it has one, else at the start of the shot"""
    word = word or AT.get(k)
    if not word or not LINES:
        return cuts[k - 1] / 30 + 0.15
    text = plain(shots[k - 1][0])
    n = len(text[: text.index(word)].split())
    w = LINES[k - 1].get('words')
    a, b = LINES[k - 1]['start'], LINES[k - 1]['end']
    return (w[min(n, len(w) - 1)][0] if w else a + (b - a) * text.index(word) / len(text)) / SPEED


def effects(cuts):
    sr = 44100
    y = np.zeros(TOTAL // 30 * sr)
    for k, b in [(k, '') for k in sounds] + [(k, 'b') for k in MORE]:
        f = WORK / f'data/sound{k}{b}.npy'
        if not f.exists():
            continue
        a = int(heard(k, cuts, MORE[k][0] if b else None) * sr)
        x = np.load(f).astype(np.float64)
        hit = (MORE[k][1] if b else sounds[k]) in SCARES
        if hit:
            x = x[: 5 * sr]
            x = (
                x * 0.23 / max(1e-6, float(np.max(np.abs(x))))
            )  # louder than the other sounds, softer than in the other channel: children listen
        elif WIDE:
            x = x * min(0.027 / max(1e-6, float(np.sqrt(np.mean(x**2)))), 0.155 / max(1e-6, float(np.max(np.abs(x)))))
        else:
            x = level(x, 0.042)
        x = x[: max(0, min(int((cuts[k] / 30 + (4 if hit else 1.2 if WIDE else 0)) * sr) - a, len(y) - a))]
        r = min(sr // 3, len(x) // 2)
        if r:
            x[: r // 4] *= 1 if hit else np.linspace(0, 1, r // 4)
            x[-r:] *= np.linspace(1, 0, r)
        y[a : a + len(x)] += x
    return y


LINES, SPEED = [], 1.0


def bed(cuts, preview=False):
    """work/bed.wav: music and night, lower while somebody speaks. In a ghost story the sound effects are a track of their own
    (work/sfx.wav) that the voice does not push down."""
    composed = None if preview else theme()
    y = (score(cuts) if composed is None else composed) + ambience(cuts) * (1 if composed is None else 0.6)
    if WIDE:
        y *= 0.4  # a ghost story is told quietly: her voice always stands in front (the owner's wish)
    y *= 1 if preview else in_front(y, 'music_below', 'music')
    fx = None if preview else effects(cuts)
    if fx is not None:
        fx *= in_front(fx, 'effects_below', 'sound effects')
    if fx is not None and not WIDE:
        y += fx
    for name, x in (('bed', y), ('sfx', fx if fx is not None else y * 0)):
        wavfile.write(WORK / f'{name}.wav', 44100, (32767 * np.clip(x, -0.99, 0.99)).astype(np.int16))


def in_front(x, key, name):
    """turns music and effects down by itself when they would come too close to the voice"""
    sr, talk = wavfile.read(WORK / 'data/narration.wav')
    k = audio.balance(talk / 32768, x, sr, config.settings()['audio'][key])
    if k < 0.99:
        print(f'{name} turned down to {k:.0%}, so that the voice stays in front')
    return k


def blend(speed, first):
    """ffmpeg filter for the sound: inputs first=bed, first+1=narration, first+2=sfx (ghost stories only)"""
    return (
        f'[{first + 1}:a]atempo={speed},apad,asplit[v][k];'
        f'[{first}:a][k]sidechaincompress=threshold=0.04:ratio=5:attack=30:release=450[bed];'  # music dips under the voice
        + (
            f'[bed][v][{first + 2}:a]amix=inputs=3:duration=first:normalize=0,'
            if WIDE
            else '[bed][v]amix=inputs=2:duration=first:normalize=0,'
        )
        + 'loudnorm=I=-14:TP=-1.5:LRA=11,aresample=44100[a]'
    )


def sample():
    """out/sample.mp3: only the sound of the shots in ONLY=5,6,7, exactly as in the video, without the goodbye"""
    global TOTAL, LINES, ASK, N, sounds, AT, MORE
    pick = [int(i) for i in os.environ['ONLY'].split(',')]
    keep = {k: i + 1 for i, k in enumerate(pick)}
    shots[:] = [shots[i - 1] for i in pick]
    N = len(shots)
    ASK = None
    sounds = {keep[k]: v for k, v in sounds.items() if k in keep}
    AT = {keep[k]: v for k, v in AT.items() if k in keep}
    MORE = {keep[k]: v for k, v in MORE.items() if k in keep}
    voice()
    LINES = json.loads((WORK / 'data/lines.json').read_text())['lines']
    ends = [(a['end'] + b['start']) / 2 for a, b in zip(LINES, LINES[1:])]
    TOTAL = int(np.ceil(ends[-1] + 1.5)) * 30
    bed([0] + [round(30 * e) for e in ends])
    ff(
        '-i',
        WORK / 'bed.wav',
        '-i',
        WORK / 'data/narration.wav',
        '-i',
        WORK / 'sfx.wav',
        '-filter_complex',
        blend(1, 0),
        '-map',
        '[a]',
        '-t',
        f'{ends[-1] + 1:.2f}',
        '-b:a',
        '192k',
        OUT / 'sample.mp3',
    )


def fits(rows, size, most=960):
    """the biggest size, up to this one, at which every row stays inside the picture, measured with the real letters:
    a row that is too wide would be broken in two and printed over the next one"""
    from PIL import ImageFont

    f = ImageFont.truetype(str(A / 'fonts/Ramabhadra.ttf'), 200)
    return min(size, int(200 * most / max(f.getlength(r) for r in rows)))


def opening_title(end):
    """the tale's mystery in big letters while Ammamma asks her opening question, from the very first picture. It stands below the children's faces;
    the subtitle of her question goes above her head meanwhile."""
    t = story.get('hook') or story['title']
    w = t.split()
    rows = (
        min(([' '.join(w[:k]), ' '.join(w[k:])] for k in range(1, len(w))), key=lambda r: max(map(len, r)))
        if len(t) > 12 and len(w) > 1
        else [t]
    )
    size = fits(rows, int(min(310, 1000 / (0.22 * max(map(len, rows))))))
    pitch = int(size * 0.68)
    out = ''
    for i, row in enumerate(rows):
        row = re.sub(
            r'([0-9?!.,]+)',
            lambda m: f'{{\\fnNoto Sans Telugu\\b1\\fs{int(size * 0.6)}}}{m[1]}{{\\fnRamabhadra\\b0\\fs{size}}}',
            row,
        )  # Ramabhadra has none of these here
        out += f'Dialogue: 1,{stamp(0)},{stamp(end)},Name,,0,0,0,,{{\\q2\\pos(540,{1540 - pitch * (len(rows) - 1 - i)})\\fs{size}\\bord12\\1c&H{"55D0FF" if i == len(rows) - 1 else "FFFFFF"}&\\fad(0,250)}}{row}\n'
    return out


def caption(line, words, start, end, style):
    """one caption; the word being spoken is lit in gold when its timing is known"""
    head = 'Dialogue: 0,{},{},' + style + ',,0,0,0,,'
    if not words:
        return head.format(stamp(start), stamp(end)) + '{\\fad(120,100)}' + line + '\n'
    text = line.split()
    out = ''
    at = [start] + [min(end, max(start, w[0] * 30)) for w in words[1:]] + [end]
    for i, (a, b) in enumerate(zip(at, at[1:])):
        if round(b * 100 / 30) <= round(a * 100 / 30):
            continue
        fade = ('{\\fad(120,0)}' if i == 0 else '') + ('{\\fad(0,100)}' if i == len(text) - 1 else '')
        lit = ' '.join('{\\1c&H0047D7FF&}' + w + '{\\1c&H00FFFFFF&}' if j == i else w for j, w in enumerate(text))
        out += head.format(stamp(a), stamp(b)) + fade + lit + '\n'
    return out


def pieces(line, words, start, end):
    """a long line as a few short captions, one after the other: [(text, its word timing or None, start, end)]"""
    text = line.split()
    groups = []
    for i, w in enumerate(text):
        g = groups[-1] if groups else None
        if (
            g
            and len(' '.join(text[g[0] : i + 1])) <= (24 if REEL else 58 if WIDE else 46)
            and not (re.search(r'[.!?:]$', text[i - 1]) and len(' '.join(text[g[0] : i])) > 14)
        ):
            g[1] = i + 1
        else:
            groups.append([i, i + 1])
    if len(groups) > 1 and groups[-1][1] - groups[-1][0] == 1 and groups[-2][1] - groups[-2][0] > 2:
        groups[-2][1] -= 1
        groups[-1][0] -= 1
    if words:
        at = [start] + [max(start, min(end, words[g[0]][0] * 30)) for g in groups[1:]] + [end]
    else:
        size = [len(' '.join(text[a:b])) + 3 for a, b in groups]
        at = [start + (end - start) * sum(size[:i]) / sum(size) for i in range(len(size) + 1)]
    return [(' '.join(text[a:b]), words and words[a:b], s, e) for (a, b), s, e in zip(groups, at, at[1:])]


def score(cuts):
    sr = 44100
    y = np.zeros(TOTAL // 30 * sr)
    chords = [[50, 57, 61, 66, 69], [47, 54, 57, 62, 66], [43, 50, 57, 59, 66], [45, 52, 59, 61, 64]]
    for i in range(TOTAL // 60):
        chord = chords[i % 4]
        for j, n in enumerate(chord + [chord[(i * 3) % 4 + 1] + 12]):
            start = int(sr * (2 * i + j * 0.084))
            t = np.arange(min(len(y) - start, 4 * sr)) / sr
            p = 2 * np.pi * 440 * 2 ** ((n - 69) / 12) * t
            pluck = j == 5
            env = (1 - np.exp(-t * (130 if pluck else 5))) * np.exp(-t * (2 if pluck else 1))
            y[start : start + len(t)] += 0.044 * env * (np.sin(p) + 0.38 * np.sin(p * (2.003 if pluck else 1.002)))
    y[-sr * 2 :] *= np.linspace(1, 0, sr * 2)
    return y


NIGHT = {
    'rain': 'rain',
    'mist': 'night-wind',
    '': 'crickets',
}  # effect of a shot -> what is heard, very softly, behind it


def ambience(cuts):
    """soft sounds of the place under the music, crossfaded at the cuts: rain, wind or crickets, all from ElevenLabs"""
    sr = 44100
    n = TOTAL // 30 * sr
    y = np.zeros(n)
    beds, ramp = {}, int(0.4 * sr)
    for name, rms in (('rain', 0.05), ('night-wind', 0.022), ('crickets', 0.008)):
        f = WORK / f'data/{name}.npy'
        if f.exists():
            beds[name] = looped(level(np.load(f).astype(np.float64), rms), n, sr)
    for i, (_, _, effect) in enumerate(shots):
        src = beds.get(NIGHT.get(effect, NIGHT['']))
        if src is None:  # a silent preview
            continue
        a, b = int(cuts[i] / 30 * sr), int(cuts[i + 1] / 30 * sr)
        a0, b0 = max(0, a - ramp // 2), min(n, b + ramp // 2)
        env = np.ones(b0 - a0)
        r = min(ramp, len(env) // 2)
        env[:r] = np.linspace(0, 1, r)
        env[-r:] = np.linspace(1, 0, r)
        y[a0:b0] += src[a0:b0] * env
    y[-sr * 2 :] *= np.linspace(1, 0, sr * 2)
    return y


def looped(x, n, fade):
    """a recording again and again, softly joined"""
    y, x = np.zeros(n), x.copy()
    fade = min(fade, len(x) // 3)
    x[: fade // 3] *= np.linspace(0, 1, fade // 3)
    x[-fade:] *= np.linspace(1, 0, fade)
    for a in range(0, n, max(1, len(x) - fade)):
        b = min(n, a + len(x))
        y[a:b] += x[: b - a]
    return y


def stamp(frame):
    s, cs = divmod(round(frame * 100 / 30), 100)
    return f'0:{s // 60:02}:{s % 60:02}.{cs:02}'


def render(preview=False):
    # Snap edits to pauses between spoken lines. Reserve the last second for the resolve.
    global TOTAL, LINES, SPEED
    asked = None
    if preview:
        speed = 1
        lines = []
        TOTAL = N * 150
        cuts = list(range(0, TOTAL + 1, 150))
        cta_at = TOTAL - 75
    else:
        timing = json.loads((WORK / 'data/lines.json').read_text())
        lines = timing['lines']
        if ASK:
            asked = lines.pop(1)
            told = lines[0]['end']
            lines[0]['end'] = asked['end']  # shot 1 lasts until the question is over
        if LONG:  # as long as the voice
            speed = max(1, timing['duration'] / (LONGEST - 2))
            TOTAL = int(np.ceil(timing['duration'] / speed + 1)) * 30
        else:
            speed = timing['duration'] / 49
        if not 0.73 <= speed <= 1.24 or len(lines) not in (N, N + 1):
            sys.exit('Voice outside safe tempo range. Adjust script length instead of truncating speech.')
        bounds = [round(30 * (a['end'] + b['start']) / (2 * speed)) for a, b in zip(lines, lines[1:])]
        cuts = [0] + bounds[: N - 1] + [TOTAL]
        cta_at = bounds[N - 1] if len(lines) == N + 1 else None
    if any(b - a < 36 for a, b in zip(cuts, cuts[1:])):
        sys.exit('Shot too short')
    ass = f"""[Script Info]
PlayResX: {PW}
PlayResY: {PH}
WrapStyle: 0
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,Noto Sans Telugu,{92 if REEL else 62},&H00FFFFFF,&H00FFFFFF,&H00170D0A,&H80000000,-1,0,0,0,100,100,0,0,1,4,2,{5 if REEL else 2},{40 if REEL else 82},{40 if REEL else 82},{70 if WIDE else 400},1
Style: Follow,Noto Sans Telugu,56,&H0047D7FF,&H00FFFFFF,&H00170D0A,&H80000000,-1,0,0,0,100,100,0,0,1,4,2,5,90,90,0,1
Style: Name,Ramabhadra,{min(290, int(4500 / max(12, len(story.get('thumb') or ''))))},&H0055D0FF,&H00FFFFFF,&H00220A2A,&H90000000,0,0,0,0,100,100,0,0,1,9,4,5,50,50,0,1
Style: Foot,Noto Sans Telugu,58,&H00FFFFFF,&H00FFFFFF,&H00170D0A,&H80000000,-1,0,0,0,100,100,0,0,1,4,2,5,50,50,0,1
Style: Brand,Noto Sans Telugu,46,&H00A6E8FF,&H00FFFFFF,&H00170D0A,&H80000000,-1,0,0,0,100,100,0,0,1,2,1,8,50,50,{36 if WIDE else 135},1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    if LABEL:
        ass += f'Dialogue: 0,0:00:00.00,{stamp(TOTAL)},Brand,,0,0,0,,{LABEL}\n'
    if REEL:
        ass += f'Dialogue: 0,0:00:00.00,{stamp(TOTAL)},Name,,0,0,0,,{{\\pos(540,330)}}{story["thumb"]}\nDialogue: 0,0:00:00.00,{stamp(TOTAL)},Foot,,0,0,0,,{{\\pos(540,1500)}}{brand["reel_foot"]}\n'
    for i, (line, _, _) in enumerate(shots):
        end = cta_at if (i == len(shots) - 1 and cta_at) else cuts[i + 1]
        words = lines[i].get('words') if lines else None
        words = words and [[a / speed, b / speed] for a, b in words]
        line = plain(line)
        if asked and i == 0:
            start = 30 * (told + asked['start']) / (2 * speed)
            said = asked['words'] and [[a / speed, b / speed] for a, b in asked['words']]
            for text, w, a, b in pieces(plain(ASK), said, start, end):
                ass += caption(text, w, a, b, 'Caption')
            end = start
        spot = len(ass)
        for text, w, a, b in pieces(line, words, cuts[i], end) if LONG else [(line, words, cuts[i], end)]:
            ass += caption(text, w, a, b, 'Caption')
        if i == 0 and LONG and not WIDE:
            ass = (
                ass[:spot]
                + ass[spot:].replace(',Caption,,0,0,0,,', ',Caption,,300,40,0,,{\\an5\\pos(680,235)}')
                + opening_title(end)
            )
    if REEL and cta_at:
        last = lines[N]
        said = last.get('words') and [[a / speed, b / speed] for a, b in last['words']]
        for text, w, a, b in pieces(CTA, said, cta_at, TOTAL):
            ass += caption(text, w, a, b, 'Caption')
    elif cta_at and lines and LONG and not WIDE and len(CTA) > 70:  # a long goodbye is read along like the story
        said = lines[N].get('words') and [[a / speed, b / speed] for a, b in lines[N]['words']]
        for text, w, a, b in pieces(CTA, said, cta_at, TOTAL):
            ass += caption(text, w, a, b, 'Caption')
    elif cta_at:
        low = (
            '\\an2\\pos(960,1010)' if WIDE else '\\an2\\pos(540,1520)' if LONG or clip(N - 1) else ''
        )  # below the faces
        ass += f'Dialogue: 0,{stamp(cta_at)},{stamp(TOTAL)},Follow,,0,0,0,,{{{low}\\fad(150,0)}}{CTA}\n'
    if REEL:
        ass = re.sub(r'(,Caption,,0,0,0,,)', r'\1{\\pos(540,1330)}', ass)
    (WORK / 'titles.ass').write_text(ass)
    LINES, SPEED = lines, speed
    bed(cuts, preview)
    run(
        'g++',
        '-O3',
        '-fopenmp',
        f'-DWIDTH={W}',
        f'-DHEIGHT={H}',
        A / ('soft.cpp' if SOFT else 'camera.cpp'),
        '-o',
        WORK / 'camera',
    )
    args = [
        'ffmpeg',
        '-v',
        'error',
        '-y',
        '-f',
        'rawvideo',
        '-pix_fmt',
        'rgb24',
        '-s',
        f'{W}x{H}',
        '-r',
        '30',
        '-i',
        '-',
        '-i',
        str(WORK / 'bed.wav'),
    ]
    if not preview:
        args += [
            '-i',
            str(WORK / 'data/narration.wav'),
            *(['-i', str(WORK / 'sfx.wav')] if WIDE else []),
            '-filter_complex',
            blend(speed, 1),
            '-map',
            '0:v',
            '-map',
            '[a]',
        ]
    mark, x, y = (
        (270, 56, 40) if REEL else (160, 56, 36) if WIDE else (205, 56, 176)
    )  # the channel logo at the top left, below the apps' top bar
    # follow, share and subscribe while she says goodbye: beside the logo, in a widescreen video at the top in the middle
    row = ((PW - ending.WIDTH) // 2, 490) if REEL else ((W - ending.WIDTH) // 2, 56) if WIDE else (390, 206)
    begin = max((cta_at or TOTAL - 75) / 30 + 0.3, TOTAL / 30 - 7)
    shown = ending.buttons(A / 'brand', 'marked', 'end', begin, *row)
    args += [
        '-vf',
        f'movie={A}/brand/watermark.png,scale={mark}:-1,format=rgba,colorchannelmixer=aa=0.6[logo];[in]eq=contrast=1.05:saturation=1.08,colorbalance=rh=0.03:gh=0.015:bs=0.03,vignette=PI/5[pic];[pic][logo]overlay={x}:{y}{"," + STAND if REEL else ""}[marked];{shown}[end]ass={WORK}/titles.ass:fontsdir={A}/fonts{"" if LONG and not WIDE else ",fade=in:d=0.35"},fade=out:st={TOTAL / 30 - 0.6}:d=0.6',
        '-c:v',
        'libx264',
        '-preset',
        'veryfast',
        '-threads',
        '3',
        '-crf',
        '14' if INTRO else '17',
        '-pix_fmt',
        'yuv420p',
        '-c:a',
        'aac',
        '-movflags',
        '+faststart',
        '-t',
        str(TOTAL / 30),
        str(OUT / 'short.mp4'),
    ]
    FS = 1080 * 1920 * 3
    X = 18 if SOFT else 12  # 0.6 or 0.4 s crossfade into each next shot, the total stays exact
    with sp.Popen(args, stdin=sp.PIPE) as enc:
        tail = []
        views = [(i, x[2], cuts[i], cuts[i + 1], clip(i)) for i, x in enumerate(shots)]
        bye = talking('goodbye') if cta_at and lines and speed == 1 else None
        if bye:  # she says the goodbye herself, in a picture of its own
            at = round(30 * (lines[N]['start'] - LEAD))
            views[-1] = (*views[-1][:3], at, views[-1][4])
            views.append((N - 1, 'glow', at, TOTAL, bye))
        for v, (i, effect, begin, stop, moving) in enumerate(views):
            cut = INTRO and v == 0  # a clean cut where the intro goes in
            blend_in = 0 if v == len(views) - 1 or cut else X
            n = stop - begin + blend_in
            with (moving_map(i) if SOFT and not moving else WORK / f'{i}.rgb').open('rb') as src:
                cam = sp.Popen(
                    clip_frames(moving, n)
                    if moving
                    else [
                        str(WORK / 'camera'),
                        str(n),
                        str(i),
                        effect,
                        str(story['seed']),
                        '0.3' if drawn(i) != i else '0',
                    ],
                    stdin=sp.DEVNULL if moving else src,
                    stdout=sp.PIPE,
                )
                new = []
                for k in range(n):
                    fr = cam.stdout.read(FS)
                    if len(fr) != FS:
                        sys.exit(f'camera stopped on shot {i + 1}')
                    if k < len(tail):
                        w = (k + 1) / (X + 1)
                        w = w * w * (3 - 2 * w)
                        fr = (
                            (np.frombuffer(tail[k], np.uint8) * (1 - w) + np.frombuffer(fr, np.uint8) * w)
                            .astype(np.uint8)
                            .tobytes()
                        )
                    if k >= n - blend_in:
                        new.append(fr)  # held back, blended into the next shot
                    else:
                        enc.stdin.write(fr)
                if cam.wait():
                    sys.exit(f'camera failed on shot {i + 1}')
            tail = new
        enc.stdin.close()
    if enc.returncode:
        sys.exit('Encoder failed')
    more = 0
    if INTRO:
        intro.put(OUT / 'short.mp4', INTRO, cuts[1])
        more = intro.SECONDS
    elif BEFORE and WIDE and not REEL:
        more = intro.before(OUT / 'short.mp4', BEFORE)
    if not preview:
        raw = json.loads((WORK / 'data/lines.json').read_text())['lines']
        said = [x[0] for x in shots] + [CTA]
        if ASK:
            said.insert(1, ASK)
        (OUT / 'timing.json').write_text(
            json.dumps(
                dict(  # seconds; the logo intro comes on top from intro_at on. Read by quality/media.py
                    text=[plain(x) for x in said],
                    lines=[[x['start'] / speed, x['end'] / speed] for x in raw],
                    words=[x['words'] and [[a / speed, b / speed] for a, b in x['words']] for x in raw],
                    cuts=[c / 30 for c in cuts],
                    intro_at=cuts[1] / 30,
                    intro=more if INTRO else 0,
                    before=0 if INTRO else more,
                ),
                ensure_ascii=False,
            ),
            encoding='utf-8',
        )
    meta = dict(
        channel=brand['name'],
        title=story['title'],
        duration=TOTAL // 30 + more,
        story=STORY,
        narrated=not preview,
        frames=cuts,
        script=[plain(s[0]) for s in shots],
    )
    meta['english'] = story.get('english') or [''] * N
    meta['cta'] = CTA
    if YOUTUBE:
        meta['neutral'] = True  # speaks to nobody as a child: quality/ and youtube.py need to know
    if story.get('caption'):
        meta['caption'] = story['caption']
    if WIDE:
        meta['wide'] = True
    if PART:
        meta['part'], meta['label'] = PART, LABEL
    for k in ('source', 'kind', 'moral', 'audience'):
        if story.get(k):
            meta[k] = story[k]
    (OUT / 'meta.json').write_text(json.dumps(meta, ensure_ascii=False, indent=2))
    verify()


def verify():
    mp4 = OUT / 'short.mp4'
    sec = json.loads((OUT / 'meta.json').read_text())['duration']
    streams = json.loads(sp.check_output(['ffprobe', '-v', 'error', '-show_streams', '-of', 'json', mp4]))['streams']
    video = next(s for s in streams if s['codec_type'] == 'video')
    audio = next(s for s in streams if s['codec_type'] == 'audio')
    if (video['width'], video['height'], int(video['nb_frames']), video['r_frame_rate']) != (PW, PH, sec * 30, '30/1'):
        sys.exit('Invalid video dimensions or frames')
    if any(abs(float(s['duration']) - sec) > 0.024 for s in (video, audio)):
        sys.exit('Invalid duration')
    if not json.loads((OUT / 'meta.json').read_text())['title']:
        sys.exit('No title')
    pcm = sp.check_output(['ffmpeg', '-v', 'error', '-i', mp4, '-vn', '-ar', '8000', '-f', 's16le', '-'])
    if not pcm or np.std(np.frombuffer(pcm, dtype='<i2')) < 185:
        sys.exit('Audio too quiet')
    print(f'Verified {PW}x{PH}, {sec * 30} frames, {sec} seconds, audio and metadata')


def check():
    """quick validation of a story file before any paid call: shape, effects, length of the Telugu lines"""
    te = [plain(x[0]) for x in shots]
    done = (A / 'done.txt').read_text().split() if (A / 'done.txt').is_file() else []
    if not LONG and STORY not in done:
        sys.exit('Stories use the long format now: add "long: true" (see CLAUDE.md)')
    total = sum(map(len, te)) + len(CTA)
    who = {w for x in shots for w in providers.WHO.findall(x[0])}
    if who - set(brand['voices']) - {'ammamma'} or any(c in t for t in te for c in '{}[]'):
        sys.exit(f'speaker marks can only be {sorted(brand["voices"])} or ammamma, like {{betaal}}')
    if WIDE and STORY != 'weekend-2026-12-27' and {'betaal', 'vikram'} & who:
        sys.exit('The weekend ghost stories stand on their own: no Betaal and no Vikramarka (see WEEKEND.md)')
    if story.get('audience') not in (None, 'everyone'):
        sys.exit('audience: only "everyone", or leave it out for a tale for small children')
    if re.fullmatch(r'weekend-\d{4}-\d\d-\d\d', STORY) and STORY > 'weekend-2027-01-03' and not EVERYONE:
        sys.exit('The weekend stories are for all ages now: add "audience: everyone" (see WEEKEND.md)')
    if WIDE and STORY not in (
        'weekend-2026-12-26',
        'weekend-2026-12-27',
    ):  # those two were made before the wish of 2026-12-27
        if not te[0].startswith(brand['weekend_opening']) or not 45 <= len(te[0]) <= 130:
            sys.exit(
                f'line 1 is "{brand["weekend_opening"]}" and then the hook of this very story, 45 to 130 characters in all'
            )
        if STORY > 'weekend-2027-01-03-ravi' and not te[0].endswith(brand['overview']):
            sys.exit(
                f'line 1 ends with the overview question of this story: "... {brand["overview"]}" (see WEEKEND.md)'
            )
    if EVERYONE:
        # YouTube asks who a video is really made for: one that speaks to children must stay "made for kids"
        words = ' '.join(
            [
                *(te if WIDE else map(config.neutral, te[1:])),
                story['title'],
                *map(str, story.get('caption') or []),
                story.get('moral') or '',
            ]
        )
        child = [w for w in ('పిల్లలూ', 'పిల్లల్లారా', 'బంగారాల', 'కన్నలూ', 'చిన్నారులూ', 'for kids', 'children,') if w in words]
        if child:
            sys.exit(f'this story is for all ages, but it speaks to children: {child}')
    # since Dec 26 2026 every story starts at once, without the Vikramarka and Betaal frame (the owner's wish)
    if (
        STORY not in done
        and not WIDE
        and ({'betaal', 'vikram'} & who or any(w in t for t in te for w in ('బేతాళ', 'విక్రమార్క')))
    ):
        sys.exit('No Betaal and no Vikramarka any more: the tale starts right after the opening line (see CLAUDE.md)')
    if STORY not in done and LONG and not WIDE and not (PART and PART[0] > 1) and te[0] != OPENING:
        sys.exit(f'line 1 is always exactly: {OPENING}')
    # since Dec 31 2026 line 2 says what today's story is about, as a question (the owner's wish)
    if STORY not in done and LONG and not WIDE and not (PART and PART[0] > 1):
        if not (te[1].startswith('ఈ రోజు ') and te[1].endswith(brand['overview']) and 40 <= len(te[1]) <= 110):
            sys.exit(
                f'line 2 is the overview question: "ఈ రోజు ... {brand["overview"]}", 40 to 110 characters (see CLAUDE.md)'
            )
    # the first weekend story was five minutes, the next ones seven to eight. From January 9 2027 a finished video is always longer than
    # eight minutes, also with a fast voice: only then may YouTube show an advertisement in the middle (the owner wants to earn)
    old = STORY == 'weekend-2026-12-27'
    # a daily story lasts at least 2:40 (the owner's wish of Dec 27 2026): about 12 characters are spoken in a second, measured in the
    # finished videos
    if STORY not in done and LONG and not WIDE and not PART and not (15 <= N <= 20 and 1960 <= total <= 2090):
        sys.exit(
            f'{N} shots, {total} characters: a daily story has 15 to 20 shots and 1960 to 2090 characters with the goodbye line ({len(CTA)}), so that it lasts at least 2:40 and stays under three minutes. Too short: tell more of the story, never fill'
        )
    most, low, high = (
        (190, 2300 if old else 6200 if EVERYONE else 4200, 4400 if old else 7150)
        if WIDE
        else (150, 540, 2090)
        if LONG
        else (75, 330, 600)
    )
    if WIDE:
        own = [x[1] for x in shots if x[1] != 'same']
        if (
            shots[0][1] == 'same'
            or any(a[1] == b[1] == 'same' for a, b in zip(shots, shots[1:]))
            or not 18 <= len(own) <= (32 if old else 48)
        ):
            sys.exit(
                f'{len(own)} pictures: keep it between 30 and 48, the first shot needs its own, never "same" twice in a row'
            )
        if any(len(x) < 40 for x in own):
            sys.exit('a scene is too short: subject, one action, place, camera angle, light')
        if not 6 <= len(story.get('thumb') or '') <= 26:
            sys.exit('thumb: the two to four Telugu words printed on the thumbnail, at most 26 characters')
        if (
            not isinstance(story.get('teaser'), int)
            or not 1 < story['teaser'] < N
            or not 1300 <= sum(map(len, te[: story['teaser']])) <= (2100 if old else 1750)
        ):
            sys.exit(
                'teaser: the number of the shot after which the Instagram part stops; the lines up to there have 1300 to 1750 characters (a Reel is at most three minutes)'
            )
        if STORY > 'weekend-2027-01-03' and len(story.get('cover_tall') or '') < 40:
            sys.exit('cover_tall: the upright picture for the Instagram cover (see WEEKEND.md)')
        if len(story['title']) > 60:
            sys.exit('title: at most 60 characters')
    bad = [i + 1 for i, t in enumerate(te) if not 12 <= len(t) <= most]
    if not WIDE and len(story.get('english', [])) != N:
        sys.exit(f'english must have {N} lines')
    if bad:
        sys.exit(f'lines {bad} should be 12-{most} characters')
    if not low <= total <= high:
        sys.exit(f'{total} Telugu characters in all: keep it between {low} and {high}')
    cap = story.get('caption')
    if LONG and not (
        isinstance(cap, list) and len(cap) == 2 and all(isinstance(x, str) and 10 <= len(x) <= 200 for x in cap)
    ):
        sys.exit('caption must be [one Telugu line, the same in English] for the Instagram post')
    flow = story.get('flow')
    if flow is not None and not (
        isinstance(flow, dict)
        and flow.get('shot') in range(2, N)
        and isinstance(flow.get('motion'), str)
        and 20 <= len(flow['motion']) <= 400
    ):
        sys.exit(f'flow needs shot (2-{N - 1}) and motion (one English sentence, 20-400 characters)')
    if story.get('kind') and not (isinstance(story.get('cover'), str) and len(story['cover']) >= 20):
        sys.exit('cover is missing: describe the thumbnail picture in one English line')
    # never the same story twice (the parts of one tale may of course share words)
    tale = STORY.rsplit('-p', 1)[0] if PART else STORY
    # a long story opens and closes the same way every time, so only the tale itself is compared
    framed = lambda s: any('{betaal}' in x[0] for x in s['shots'])
    own = lambda s: set(
        ' '.join(
            plain(x[0])
            for x in (
                s['shots'][5:-5]
                if s.get('long') and framed(s)
                else s['shots'][1:]
                if s.get('long')
                else s['shots'][2:9]
            )
        ).split()
    )
    mine = own(story)
    # an eight-minute story has so many everyday words that a short one shares many of them by chance
    for f in [*(A / 'stories').glob('*.yaml'), A / 'fireflies.yaml', A / 'seed.yaml']:
        if f.stem == STORY or (PART and f.stem.rsplit('-p', 1)[0] == tale):
            continue
        other = yaml.safe_load(f.read_text(encoding='utf-8'))
        theirs = own(other)
        if other['title'].strip() == story['title'].strip() or len(mine & theirs) > (
            0.55 if bool(other.get('wide')) != WIDE else 0.4
        ) * min(len(mine), len(theirs)):
            sys.exit(f'too close to the earlier story {f.stem}: tell a different tale')
    if PART:
        for k in range(1, PART[1] + 1):
            f = A / 'stories' / f'{tale}-p{k}.yaml'
            if not f.is_file() or yaml.safe_load(f.read_text(encoding='utf-8')).get('part') != [k, PART[1]]:
                sys.exit(f'{f.name} is missing or has a different part total')
    for k in ('title', 'seed', 'world'):
        if not story.get(k):
            sys.exit(f'missing {k}')
    print(f'OK: {STORY} · {story["title"]} · {total} characters with the goodbye line')


def credits():
    lines = [x[0] for x in shots] + [CTA] + [ASK] * bool(ASK)
    # a ghost story is spoken with its own mood, so its recordings have other names: it is counted in full. 300: listening again
    need = (
        sum(len(providers.WHO.sub('', x)) for x in lines) + 60
        if WIDE
        else sum(providers.unrecorded(x, brand['voices']) for x in lines) + 300
    )
    left = providers.credits_left()
    if left is None:
        print('Could not read the ElevenLabs balance (the key may lack the user_read permission): going ahead')
        return
    print(f'ElevenLabs: {left} characters left, this story needs about {need}')
    if left < need:
        sys.exit(f'Not enough ElevenLabs characters this month ({left} left, {need} needed). No voice was made.')


def prompts():
    """ammamma/art/<id>/PROMPT.md: the picture prompts the ChatGPT agent draws from"""
    d = A / 'art' / STORY
    d.mkdir(parents=True, exist_ok=True)
    out = [
        f'# {story["title"]} ({STORY})',
        '',
        f'Draw {N} separate vertical pictures, 1024x1536 (portrait 2:3), one per shot below, in the SAME conversation so',
        'the characters stay identical in every picture. Save them as 01.png, 02.png and so on.',
        '',
        '**Look (every picture):** ' + brand['look'].replace('\n', ' '),
        '',
        '**Characters and world (keep them exactly like this):** ' + story['world'].replace('\n', ' '),
        '',
        'No text, letters, captions, logos or watermarks in any picture. Keep the lower quarter calm (subtitles go there).',
        'Family-friendly: nothing scary.',
        '',
    ]
    for i, (_, scene, _) in enumerate(shots):
        out.append(f'{PICTURES[i]:02}. {scene}')
    if story.get('cover'):
        out.append(f'cover. (save as cover.png) {story["cover"]}')
    (d / 'PROMPT.md').write_text('\n'.join(out) + '\n', encoding='utf-8')
    print(d / 'PROMPT.md')


def ready():
    """exit 0 when every shot has its picture or clip"""
    have = [
        i
        for i in range(1, N + 1)
        if clip(i - 1)
        or any((A / 'art' / STORY / f'{PICTURES[i - 1]:02}{e}').exists() for e in ('.png', '.jpg', '.jpeg', '.webp'))
    ]
    print(f'{STORY}: {len(have)} of {N} pictures')
    sys.exit(0 if len(have) == N else 3)


if __name__ == '__main__':
    {
        'check': check,
        'prompts': prompts,
        'ready': ready,
        'credits': credits,
        'art': pictures,
        'cover': cover,
        'voice': voice,
        'sample': sample,
        'render': render,
        'preview': lambda: render(True),
        'verify': verify,
        'reelcover': reel_cover,
    }[sys.argv[1]]()
