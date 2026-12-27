"""Illustrations through Codex, using the owner's ChatGPT plan (no API key, no API billing).

Codex saves pictures under CODEX_HOME/generated_images. This module collects them there
instead of trusting the agent to copy files, so Codex can stay in a read-only sandbox.
"""

import os
import re
import subprocess as sp
import sys
from pathlib import Path

HOME = Path(os.getenv('CODEX_HOME') or Path.home() / '.codex')
TYPES = {'.png', '.jpg', '.jpeg', '.webp'}
TOGETHER = False  # draw.py: several at once, so a picture is found by its Codex session


def pictures():
    return {f for f in (HOME / 'generated_images').rglob('*') if f.suffix.lower() in TYPES and f.stat().st_size > 20000}


def tail(text):
    """The end of Codex's reply for the log, with anything that looks like a key or token removed."""
    return re.sub(r'[A-Za-z0-9_\-.+/=]{32,}', '[hidden]', text.strip())[-900:]


def ask(prompt, dest, refs=()):
    """Create one picture at dest. Existing pictures are kept, so a rerun continues where it stopped."""
    if dest.is_file():
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    # Only what Codex needs: no other service credentials reach it.
    env = {k: os.environ[k] for k in ('PATH', 'HOME', 'LANG', 'TMPDIR') if k in os.environ}
    env['CODEX_HOME'] = str(HOME.resolve())
    cmd = ['codex', 'exec', '--sandbox', 'read-only', '--skip-git-repo-check']
    for r in refs:
        cmd += ['--image', str(r.resolve())]
    for attempt in range(2):
        before = pictures()
        try:
            r = sp.run([*cmd, '-'], input=prompt, text=True, capture_output=True, env=env, timeout=600)
            reply = r.stderr + '\n' + r.stdout
            text = reply.lower()
        except sp.TimeoutExpired:
            reply = text = 'timed out'
        except FileNotFoundError:
            sys.exit('Codex is not installed')
        new = sorted(pictures() - before, key=lambda f: f.stat().st_mtime)
        if TOGETHER and new:
            who = re.search(r'session id:\s*([0-9a-f-]{8,})', text)
            mine = [f for f in new if who and who[1] in f.as_posix()]
            if not mine and r.returncode == 0 and not re.search('limit|error|40[13]', text):
                raise LookupError(dest.stem)
            new = mine
        if new:
            dest.write_bytes(new[-1].read_bytes())
            return
        print(f'No picture for {dest.stem} (try {attempt + 1}). ChatGPT said:\n{tail(reply)}', flush=True)
        if 'usage limit' in text:
            sys.exit('ChatGPT plan limit reached. Finished pictures are kept: rerun after the limit resets.')
        if 'image generation failed: http 403' in text:
            sys.exit(
                'ChatGPT refused to draw (403). This usually means the signed-in account has no paid plan now: check the '
                'plan at chatgpt.com, then repeat the ChatGPT sign-in steps in README.'
            )
        if '401 unauthorized' in text or 'not logged in' in text or 'sign in again' in text or 'refresh token' in text:
            sys.exit('ChatGPT sign-in has expired. Repeat the ChatGPT sign-in steps in README.')
    sys.exit(f'ChatGPT returned no picture for {dest.stem}')


RULES = 'Use $imagegen to create exactly ONE image, then stop. Do not run commands or write files. '
SHAPE = 'Tall vertical 9:16 portrait composition.'  # make.py sets WIDE for the weekend story
WIDE = 'Wide horizontal 16:9 landscape composition (1536x1024 or wider), the subject inside the middle band so that the top and bottom can be trimmed.'


TALL = 99  # the number of the portrait picture for the Instagram cover of a widescreen story (cover_tall)


def draw(i, scene, story, look, folder):
    sheet = folder / 'characters.png'
    mine = Path('ammamma/art') / folder.name / 'characters.jpg'  # a story may bring its own character sheet
    if mine.is_file() and not sheet.exists():
        sheet.parent.mkdir(parents=True, exist_ok=True)
        sheet.write_bytes(mine.read_bytes())
    ask(
        f"{RULES}{SHAPE}\nCharacter and setting reference sheet for an animated children's story: every character below, full body and face, on a plain background, no labels.\nCharacters and setting: {story['world']}\nStyle: {look}",
        sheet,
    )
    shot = folder / f'{i + 1:02}.png'
    shape = SHAPE
    if i + 1 == TALL:
        shape, look = 'Tall vertical 9:16 portrait composition.', look.replace('Widescreen 16:9', 'Vertical 9:16')
    ask(
        f'{RULES}{shape}\nFilm still, one continuous full-frame scene, not a collage or a sheet.\nScene: {scene}.\n'
        'The attached image is the character reference. Match those faces, clothes, colours and painting style exactly, but show only the characters and objects this scene names. If it names none of them, show the place alone.\n'
        f'Characters and setting: {story["world"]}\nStyle: {look}\nNo text, letters, borders or logos.',
        shot,
        [sheet],
    )
    return shot.read_bytes()
