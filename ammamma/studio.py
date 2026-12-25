"""The pictures of a story travel in a release called art-<id>. The private repository ammamma-kathalu-studio draws them
(only it has the ChatGPT sign-in) and puts them here. The render run picks them up.

In the private studio (MAIN = this repository):
  python ammamma/studio.py next          print "id=<story>" for the next written story without pictures, else "id="
  python ammamma/studio.py deliver ID    put the pictures in the release art-<ID> and start the render
  python ammamma/studio.py problem TEXT  tell the owner that something failed
In this repository:
  python ammamma/studio.py fetch ID      get the pictures into ammamma/art/<ID> (exit 3 = not drawn yet)
"""
import json, os, subprocess as sp, sys
from pathlib import Path
import yaml
import publish

A = Path('ammamma')

def main_repo(): return os.environ.get('MAIN') or os.environ['GITHUB_REPOSITORY']
def tag(story): return f'art-{story}'
def lines(name): return (A/name).read_text(encoding='utf-8').split() if (A/name).is_file() else []
def waiting(): return [i for i in lines('waiting.txt') if i not in lines('done.txt')]

def names(story):
    s = yaml.safe_load((A/'stories'/f'{story}.yaml').read_text(encoding='utf-8'))
    return [f'{i:02}' for i in range(1,len(s['shots'])+1)]+['cover']

def drawn(story):
    """True when the release has every picture this story needs"""
    try: r = json.loads(publish.gh('release','view',tag(story),'--repo',main_repo(),'--json','assets'))
    except sp.CalledProcessError: return False
    return {f'{n}.jpg' for n in names(story)} <= {a['name'] for a in r['assets']}

def next_story(): return next((i for i in waiting() if not drawn(i)),'')

def deliver(story):
    """the framed pictures that make.py art left in ak-work, as JPEGs"""
    work, box, repo = Path('ak-work')/story, Path('art-out'), main_repo(); box.mkdir(exist_ok=True); files = []
    for i,n in enumerate(names(story)):
        raw, out = work/('cover.rgb' if n=='cover' else f'{i}.rgb'), box/f'{n}.jpg'
        sp.run(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-i',str(raw),'-frames:v','1','-q:v','2','-pix_fmt','yuvj444p',str(out)],check=True)
        files.append(str(out))
    title = yaml.safe_load((A/'stories'/f'{story}.yaml').read_text(encoding='utf-8'))['title']
    try: publish.gh('release','view',tag(story),'--repo',repo)
    except sp.CalledProcessError: publish.gh('release','create',tag(story),*files,'--repo',repo,'--prerelease','--title',f'🎨 {title}','--notes','Pictures of the story, drawn by ChatGPT.')
    else: publish.gh('release','upload',tag(story),*files,'--repo',repo,'--clobber')
    publish.gh('workflow','run','ammamma-render.yml','--repo',repo)
    print(f'Delivered {len(files)} pictures')

def fetch(story):
    if not drawn(story): return False
    out = A/'art'/story; out.mkdir(parents=True,exist_ok=True)
    publish.gh('release','download',tag(story),'--repo',main_repo(),'--dir',str(out),'--clobber','-p','*.jpg')
    return True

if __name__=='__main__':
    what, rest = sys.argv[1], sys.argv[2:]
    if what=='next': print('id='+next_story())
    elif what=='deliver': deliver(rest[0])
    elif what=='fetch':
        if not fetch(rest[0]): print(f'{rest[0]}: the pictures are not drawn yet'); sys.exit(3)
    elif what=='problem':
        run = f"https://github.com/{os.environ['GITHUB_REPOSITORY']}/actions/runs/{os.environ.get('GITHUB_RUN_ID','')}"
        os.environ['GITHUB_REPOSITORY'] = main_repo(); publish.tell('⚠️ '+rest[0],f'{rest[0]}. Details (private): {run}')
    else: sys.exit('Unknown command')
