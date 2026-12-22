"""Instagram publishing.

  python ammamma/publish.py post TAG      post the video of a release to Instagram

State lives in this repository's private releases, so automation makes no commits.
Instagram fetches the video from GitHub's short-lived signed link. (Meta's direct upload gives up on
videos of this length with ProcessingFailedError.) Tokens and links are never printed.
"""
import json, os, re, subprocess as sp, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

API = 'v27.0'
CHANNEL = 'ammammakathaluworld'
STARTED, POSTED = 'instagram: started', 'instagram: posted'
TAGS = '#అమ్మమ్మకథలు #తెలుగుకథలు #AmmammaKathalu #TeluguStories #MoralStories #TeluguKids #BedtimeStories'

def gh(*a):
    return sp.run(['gh',*a],check=True,capture_output=True,text=True).stdout

def story_of(tag):
    m = re.fullmatch(r'ammamma-([a-z0-9_-]+)-\d+',tag)
    return m and m[1]

def caption(meta):
    return f"{meta['script'][0]} 😮\n\n{meta['title']} 👵🏽📖\n\n✨ {meta['script'][-1]}\n{meta['english'][-1]}\n\nమరిన్ని కథల కోసం ఫాలో అవ్వండి 💛\n\n{TAGS}"

def call(url, data=None, headers=None, label='Instagram'):
    auth = {'Authorization':'Bearer '+os.environ['INSTAGRAM_TOKEN']}
    req = urllib.request.Request(url,data,{**auth,**(headers or {})})
    try:
        with urllib.request.urlopen(req,timeout=300) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try: reply = json.loads(e.read())
        except Exception: reply = {}
        err, info = reply.get('error') or {}, reply.get('debug_info') or {}
        code = err.get('code')
        why = f"{info.get('type') or err.get('type')}: {info.get('message') or err.get('error_user_msg') or err.get('message')}"
        why = why.replace(os.environ['INSTAGRAM_TOKEN'],'***').strip()[:300]
        sys.exit(f'{label}: HTTP {e.code}, Meta error code {code}, {why}'+(' (token expired or lacks permission)' if code in (10,190,200) else ''))
    except (TimeoutError, urllib.error.URLError):
        sys.exit(f'{label}: connection failed')

def account(base):
    """the channel's Instagram ID, found through its linked Page; never any other account the token can see"""
    pages = call(f'{base}/me/accounts?fields=instagram_business_account{{id,username}}&limit=100',label='Account')['data']
    for p in pages:
        ig = p.get('instagram_business_account') or {}
        if ig.get('username')==CHANNEL: return ig['id']
    sys.exit(f'The token cannot see @{CHANNEL}. Assign its Page and Instagram account to the system user.')

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**k): return None

def link(repo, tag):
    """GitHub's signed link to the release video. It works without a login for a few minutes, so Instagram can fetch the
    file while the repository stays private. It is never printed."""
    assets = json.loads(gh('api',f'repos/{repo}/releases/tags/{tag}'))['assets']
    asset = next((a for a in assets if a['name']=='short.mp4'),None)
    if not asset: sys.exit('This release has no video')
    req = urllib.request.Request(asset['url'],headers={'Accept':'application/octet-stream','Authorization':'Bearer '+os.environ['GH_TOKEN']})
    try: urllib.request.build_opener(NoRedirect).open(req,timeout=60)
    except urllib.error.HTTPError as e:
        if e.code in (301,302,307) and e.headers.get('Location'): return e.headers['Location']
        sys.exit(f'GitHub: HTTP {e.code} for the video link')
    sys.exit('GitHub gave no link for the video')

def post(tag):
    if not os.getenv('INSTAGRAM_TOKEN','').strip(): sys.exit('Missing repository setting INSTAGRAM_TOKEN')
    if not story_of(tag): sys.exit('Not a story release')
    repo = os.environ['GITHUB_REPOSITORY']
    body = json.loads(gh('release','view',tag,'--repo',repo,'--json','body'))['body']
    if STARTED in body or POSTED in body:
        sys.exit('This video was already posted or attempted. Check Instagram. To retry, remove the "instagram:" line from the release notes.')
    out = Path('publish'); out.mkdir(exist_ok=True)
    gh('release','download',tag,'--repo',repo,'--dir',str(out),'--clobber','-p','meta.json')
    meta = json.loads((out/'meta.json').read_text())
    if not meta['narrated']: sys.exit('This video has no narration, so it will not be posted.')
    base = f'https://graph.facebook.com/{API}'
    user = account(base)
    form = urllib.parse.urlencode(dict(media_type='REELS',video_url=link(repo,tag),caption=caption(meta),share_to_feed='true',thumb_offset='1500')).encode()
    box = call(f'{base}/{user}/media',form,label='Create')['id']
    for _ in range(20):
        reply = call(f'{base}/{box}?fields=status_code,status',label='Status')
        state = reply['status_code']
        if state=='FINISHED': break
        if state in ('ERROR','EXPIRED'): sys.exit(f"Instagram could not process the video: {str(reply.get('status'))[:200]}")
        time.sleep(30)
    else: sys.exit('Instagram is still processing the video. Nothing was posted.')
    # Mark first: a lost reply must never lead to the same story being posted twice.
    gh('release','edit',tag,'--repo',repo,'--notes',f'{body}\n\n{STARTED}')
    media = call(f'{base}/{user}/media_publish',urllib.parse.urlencode({'creation_id':box}).encode(),label='Publish')['id']
    gh('release','edit',tag,'--repo',repo,'--notes',f'{body}\n\n{POSTED} {media}')
    print('Posted to Instagram')

if __name__=='__main__':
    {'post':lambda:post(sys.argv[2])}[sys.argv[1]]()
