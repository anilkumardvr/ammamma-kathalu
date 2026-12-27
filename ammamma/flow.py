"""The daily Google Flow clip, made by hand by the owner (free Flow credits are for manual use only).

  python ammamma/flow.py todo        print "id=<story>" when the next story still has to be prepared, else "id="
  python ammamma/flow.py offer ID    put the best picture and a ready prompt in the release flow-<ID>, and tell the owner
  python ammamma/flow.py fetch ID    use the clip the owner added to that release, if there is a good one

A missing or unusable clip never stops the video: the shot is then a moving picture as before.
"""

import json
import os
import re
import subprocess as sp
import sys
from pathlib import Path

import publish
import yaml

A = Path('ammamma')
MOTION = 'The characters move naturally: they breathe, blink, turn their heads and use their hands; hair, clothes and leaves sway gently'


def tag(story):
    return f'flow-{story}'


def plan(story):
    """the shot to animate and its movement: the story's own "flow", else shot 5"""
    s = yaml.safe_load((A / 'stories' / f'{story}.yaml').read_text(encoding='utf-8'))
    f = s.get('flow') or {}
    n = f.get('shot', 5)
    return (
        n,
        s['title'],
        re.sub(r'\{\w+\}|\[[a-z ,]+\]', '', s['shots'][n - 1][0]).strip(),
        (f.get('motion') or MOTION).rstrip('. '),
    )


def prompt(motion):
    return (
        f'{motion}. Slow smooth camera push-in, one continuous shot with no cuts and no new objects. Keep the exact same 2D '
        'hand-painted storybook style, faces, clothes and jewellery. Friendly and gentle. No text, no speech.'
    )


def release(story):
    try:
        return json.loads(
            publish.gh('release', 'view', tag(story), '--repo', os.environ['GITHUB_REPOSITORY'], '--json', 'assets')
        )
    except sp.CalledProcessError:
        return None


def todo():
    """the next waiting story, unless it was already offered"""
    done = set((A / 'done.txt').read_text().split()) if (A / 'done.txt').exists() else set()
    waiting = (
        [i for i in (A / 'waiting.txt').read_text().split() if i not in done] if (A / 'waiting.txt').exists() else []
    )
    return waiting[0] if waiting and not release(waiting[0]) else ''


def offer(story):
    repo = os.environ['GITHUB_REPOSITORY']
    n, title, line, motion = plan(story)
    raw, pic = Path('ak-work') / story / f'{n - 1}.rgb', Path('flow-picture.png')
    sp.run(
        [
            'ffmpeg',
            '-v',
            'error',
            '-y',
            '-f',
            'rawvideo',
            '-pix_fmt',
            'rgb24',
            '-s',
            '1080x1920',
            '-i',
            str(raw),
            '-frames:v',
            '1',
            str(pic),
        ],
        check=True,
    )
    page = f'https://github.com/{repo}/releases'
    text = (
        f'**{title}**, shot {n}: {line}\n\n'
        f'1. Download **flow-picture.png** below.\n'
        f'2. In https://flow.google.com choose Video, Frames, 9:16, 720p, 6 seconds, x1. Put the picture in **Start**.\n'
        f'3. Paste this prompt and make the clip:\n\n```\n{prompt(motion)}\n```\n\n'
        f'4. Download the clip, [open this page for editing]({page}/edit/{tag(story)}), drop the file into the box for files '
        f'and press **Update release**. Any file name is fine.\n\n'
        f'The videos of the day are made at about **1 am India time** (2:30 pm Toronto; 3:30 pm in summer). Add the clip before then. Without one the normal picture is used.'
    )
    publish.gh(
        'release',
        'create',
        tag(story),
        str(pic),
        '--repo',
        repo,
        '--prerelease',
        '--title',
        f'🎨 Flow clip: {title}',
        '--notes',
        text,
    )
    publish.tell(
        f'🎨 Flow clip for the next story: {title}',
        f'the next story is ready for its Flow clip.\n\nPicture, prompt and upload: {page}/tag/{tag(story)}\n\n'
        'Busy today? Do nothing: the video is made with the normal picture.',
    )
    print(f'Offered shot {n}')


def usable(f):
    """a vertical video of 2 to 30 seconds"""
    r = sp.run(
        [
            'ffprobe',
            '-v',
            'error',
            '-select_streams',
            'v:0',
            '-show_entries',
            'stream=width,height:format=duration',
            '-of',
            'json',
            str(f),
        ],
        capture_output=True,
        text=True,
    )
    try:
        d = json.loads(r.stdout)
        s = d['streams'][0]
        return s['height'] > s['width'] >= 360 and 2 <= float(d['format']['duration']) <= 30
    except (ValueError, KeyError, IndexError):
        return False


def fetch(story):
    files = [
        a['name']
        for a in (release(story) or {}).get('assets', [])
        if a['name'].lower().endswith(('.mp4', '.mov', '.webm'))
    ]
    if not files:
        print('No Flow clip today: using the picture')
        return False
    box = Path('flow-in')
    box.mkdir(exist_ok=True)
    out = A / 'clips' / story / f'{plan(story)[0]:02}.mp4'
    for name in reversed(files):  # the newest upload first
        publish.gh(
            'release',
            'download',
            tag(story),
            '--repo',
            os.environ['GITHUB_REPOSITORY'],
            '--dir',
            str(box),
            '--clobber',
            '-p',
            name,
        )
        if not usable(box / name):
            print('::warning::The added clip is not a vertical video of 2 to 30 seconds')
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        if (
            sp.run(
                [
                    'ffmpeg',
                    '-v',
                    'error',
                    '-y',
                    '-i',
                    str(box / name),
                    '-an',
                    '-c:v',
                    'libx264',
                    '-crf',
                    '16',
                    '-preset',
                    'veryfast',
                    '-pix_fmt',
                    'yuv420p',
                    str(out),
                ]
            ).returncode
            == 0
        ):
            print(f'Flow clip used for shot {out.stem}')
            return True
        out.unlink(missing_ok=True)
    return False


if __name__ == '__main__':
    what, rest = sys.argv[1], sys.argv[2:]
    if what == 'todo':
        print('id=' + todo())
    elif what == 'offer':
        offer(rest[0])
    elif what == 'fetch':
        try:
            fetch(rest[0])
        except (Exception, SystemExit) as e:
            print(f'::warning::Flow clip skipped ({type(e).__name__}): using the picture')
    else:
        sys.exit('Unknown command')
