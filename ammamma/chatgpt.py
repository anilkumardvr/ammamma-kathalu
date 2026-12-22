"""Illustrations through Codex, using the owner's ChatGPT plan (no API key, no API billing).

Codex saves pictures under CODEX_HOME/generated_images. This module collects them there
instead of trusting the agent to copy files, so Codex can stay in a read-only sandbox.
"""
import hashlib, os, subprocess as sp, sys
from pathlib import Path

HOME = Path(os.getenv('CODEX_HOME') or Path.home()/'.codex')
TYPES = {'.png','.jpg','.jpeg','.webp'}

def pictures():
    return {f for f in (HOME/'generated_images').rglob('*') if f.suffix.lower() in TYPES and f.stat().st_size>20000}

def ask(prompt, dest, refs=()):
    """Create one picture at dest. Existing pictures are kept, so a rerun continues where it stopped."""
    if dest.is_file(): return
    dest.parent.mkdir(parents=True,exist_ok=True)
    # Only what Codex needs: no other service credentials reach it.
    env = {k:os.environ[k] for k in ('PATH','HOME','LANG','TMPDIR') if k in os.environ}
    env['CODEX_HOME'] = str(HOME.resolve())
    cmd = ['codex','exec','--sandbox','read-only','--skip-git-repo-check']
    for r in refs: cmd += ['--image',str(r.resolve())]
    for attempt in range(2):
        before = pictures()
        try:
            r = sp.run([*cmd,'-'],input=prompt,text=True,capture_output=True,env=env,timeout=600)
            text = (r.stdout+r.stderr).lower()
        except sp.TimeoutExpired:
            text = 'timed out'
        except FileNotFoundError:
            sys.exit('Codex is not installed')
        new = sorted(pictures()-before,key=lambda f:f.stat().st_mtime)
        if new:
            dest.write_bytes(new[-1].read_bytes())
            return
        if 'usage limit' in text:
            sys.exit('ChatGPT plan limit reached. Finished pictures are kept: rerun after the limit resets.')
        if '401 unauthorized' in text or 'not logged in' in text or 'sign in again' in text or 'refresh token' in text:
            sys.exit('ChatGPT sign-in has expired. Repeat the ChatGPT sign-in steps in README.')
    sys.exit(f'ChatGPT returned no picture for {dest.stem}')

RULES = 'Use $imagegen to create exactly ONE image, then stop. Do not run commands or write files. Tall vertical 9:16 portrait composition.'

def draw(i, scene, story, look, folder):
    sheet = folder/'characters.png'
    ask(f"{RULES}\nCharacter and setting reference sheet for an animated children's story: every character below, full body and face, on a plain background, no labels.\nCharacters and setting: {story['world']}\nStyle: {look}",sheet)
    # named after its scene, so changing one scene redraws only that picture
    shot = folder/f'{i+1:02}-{hashlib.sha256(scene.encode()).hexdigest()[:8]}.png'
    ask(f"{RULES}\nFilm still, one continuous full-frame scene, not a collage or a sheet.\nScene: {scene}.\n"
        "The attached image is the character reference. Match those faces, clothes, colours and painting style exactly, but show only the characters and objects this scene names. If it names none of them, show the place alone.\n"
        f"Characters and setting: {story['world']}\nStyle: {look}\nNo text, letters, borders or logos.",shot,[sheet])
    return shot.read_bytes()
