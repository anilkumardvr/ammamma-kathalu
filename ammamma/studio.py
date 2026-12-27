"""The main repository is public, so ChatGPT draws in the private repository <main>-studio: only that one has the ChatGPT sign-in.

In this repository (action chatgpt-pictures; GH_TOKEN = SECRETS_TOKEN, which may use both repositories):
  python ammamma/studio.py get ID KEY      brings the pictures of a story to ak-art/ID: from the release art-ID, or the studio draws them now
In the studio (studio/draw.yml; MAIN = this repository):
  python ammamma/draw.py                   draws the missing pictures of STORY
  python ammamma/studio.py deliver ID KEY  puts ak-art/ID in the release art-ID here. KEY names exactly these scenes, so old pictures are never used
"""

import json
import os
import subprocess as sp
import sys
import tarfile
import time
from pathlib import Path

import yaml
from draw import opens_with_clip

ART = Path('ak-art')


def gh(*a):
    return sp.run(['gh', *a], check=True, capture_output=True, text=True).stdout


def studio():
    return os.environ['GITHUB_REPOSITORY'] + '-studio'


def files(story):
    """the pictures a story needs; "same" goes on with the picture before it"""
    f = next(p for p in (Path('ammamma/stories', f'{story}.yaml'), Path('ammamma', f'{story}.yaml')) if p.is_file())
    s = yaml.safe_load(f.read_text(encoding='utf-8'))
    n = len(s['shots'])
    return (
        ['characters.png']
        + [f'{i:02}.png' for i, x in enumerate(s['shots'], 1) if x[1] != 'same' and (i > 1 or not opens_with_clip(s))]
        + ([f'{n + 1:02}.png'] if s.get('cover') else [])
        + (['99.png'] if s.get('cover_tall') else [])
    )


def complete(story):
    return all((ART / story / n).is_file() for n in files(story))


def fetch(story, key, repo):
    try:
        gh('release', 'download', f'art-{story}', '--repo', repo, '--dir', 'art-in', '--clobber', '-p', f'{key}.tar')
    except sp.CalledProcessError:
        return False
    with tarfile.open(Path('art-in', f'{key}.tar')) as t:
        t.extractall(ART, filter='data')
    return complete(story)


def get(story, key, pause=20, tries=390):
    repo = os.environ['GITHUB_REPOSITORY']
    if complete(story) or fetch(story, key, repo):
        print('The pictures are here')
        return
    mark = f'{story} {os.environ.get("GITHUB_RUN_ID", "0")}-{os.environ.get("GITHUB_RUN_ATTEMPT", "1")}'
    gh(
        'api',
        '-X',
        'POST',
        f'repos/{studio()}/actions/workflows/draw.yml/dispatches',
        '-f',
        'ref=main',
        '-f',
        f'inputs[story]={story}',
        '-f',
        f'inputs[key]={key}',
        '-f',
        f'inputs[mark]={mark}',
    )
    print('The private studio draws the pictures', flush=True)
    more = 0
    for _ in range(tries):
        time.sleep(pause)
        try:
            runs = json.loads(gh('api', f'repos/{studio()}/actions/workflows/draw.yml/runs?per_page=20'))[
                'workflow_runs'
            ]
        except (sp.CalledProcessError, ValueError):
            continue  # a short network trouble
        r = next((r for r in runs if r['display_title'] == mark), None)
        if not r or r['status'] != 'completed':
            continue
        if r['conclusion'] == 'success':
            if fetch(story, key, repo):
                print('The pictures are here')
                return
            more += 1  # its 15 minutes were over: it has started a new run that goes on
            if more < 40:
                continue
        sys.exit(
            'The studio could not draw all pictures (usually the ChatGPT limit). Finished ones are kept: the next start goes on. Details (private): '
            + r['html_url']
        )
    sys.exit('The studio did not finish in time')


def deliver(story, key):
    main = os.environ['MAIN']
    box = Path(f'{key}.tar')
    if not complete(story):
        sys.exit('Some pictures are missing')
    with tarfile.open(box, 'w') as t:
        for n in files(story):
            t.add(ART / story / n, f'{story}/{n}')
    try:
        gh('release', 'view', f'art-{story}', '--repo', main)
    except sp.CalledProcessError:
        gh(
            'release',
            'create',
            f'art-{story}',
            '--repo',
            main,
            '--prerelease',
            '--title',
            f'🎨 {story}',
            '--notes',
            'Pictures of the story, drawn by ChatGPT.',
        )
    gh('release', 'upload', f'art-{story}', str(box), '--repo', main, '--clobber')
    print('Delivered', len(files(story)), 'pictures')


if __name__ == '__main__':
    {'get': get, 'deliver': deliver}[sys.argv[1]](*sys.argv[2:4])
