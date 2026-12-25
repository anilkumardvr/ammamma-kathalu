"""YouTube for the evening story, through Buffer's free plan, right after it is on Instagram.

  python ammamma/youtube.py post     today's evening story, when it is on Instagram and not yet on YouTube
  python ammamma/youtube.py test     puts the newest story in Buffer as a draft; nothing is published
  python ammamma/youtube.py check    is the key right and the channel connected?

Buffer's free plan sends one Short per channel in any 24 hours, so one of the two daily stories goes to YouTube: the evening
one. A little too early? Then it is booked for the moment it is allowed. Needs the secret BUFFER_API_KEY; without it nothing
happens. Buffer cannot set a thumbnail. State lives in the release notes ("youtube: <Buffer post id> ..."), like Instagram's.
"""
import datetime, json, os, re, sys, time, urllib.error, urllib.request
import publish as ig

API, UPLOAD = 'https://api.buffer.com', 'https://uploads.buffer.com/uploads/url'
CHANNEL = '6b2e8d1a01be4a856cf50fa5'                       # అమ్మమ్మ కథలు in Buffer; the account holds another channel too
GAP = datetime.timedelta(hours=24,minutes=1)
TAGS = '#TeluguStories #Shorts #VikramBetaal #TeluguShorts #ViralShorts #TrendingShorts #TeluguKathalu #NeethiKathalu #MoralStories #KidsStories #BedtimeStories #AmmammaKathalu'
CREATE = '''mutation($input: CreatePostInput!) { createPost(input: $input) { __typename
  ... on PostActionSuccess { post { id } } ... on MutationError { message } } }'''

class Unsure(Exception): """no answer after sending: the video may or may not be on its way"""

def http(url, data, sending=False, headers=None):
    req = urllib.request.Request(url,json.dumps(data).encode(),{'Authorization':'Bearer '+os.environ['BUFFER_API_KEY'].strip(),
        'Content-Type':'application/json','User-Agent':'ammamma-kathalu',**(headers or {})})
    try:
        with urllib.request.urlopen(req,timeout=150) as r: return json.loads(r.read())
    except urllib.error.HTTPError as e:
        if sending and e.code>=500: raise Unsure(f'Buffer answered {e.code}') from None
        sys.exit(f'Buffer: HTTP {e.code}'+(' (the BUFFER_API_KEY secret is wrong or expired)' if e.code in (401,403) else ''))
    except (TimeoutError,OSError) as e:
        if sending: raise Unsure(type(e).__name__) from None
        sys.exit(f'Buffer does not answer ({type(e).__name__})')

def ask(query, data=None, sending=False):
    d = http(API,dict(query=query,variables=data or {}),sending)
    if d.get('errors'): sys.exit('Buffer: '+'; '.join(str(e.get('message')) for e in d['errors'])[:400])
    return d['data']

def organization():
    """the organization that holds the channel; never any other channel"""
    for o in ask('{ account { organizations { id } } }')['account']['organizations']:
        for c in ask('query($input: ChannelsInput!) { channels(input: $input) { id name service isDisconnected } }',dict(input=dict(organizationId=o['id'])))['channels']:
            if c['id']==CHANNEL:
                if c['isDisconnected']: sys.exit('YouTube is disconnected in Buffer: open Buffer and reconnect the channel')
                print('YouTube channel in Buffer:',c['name']); return o['id']
    sys.exit('The Ammamma Kathalu channel is not in Buffer any more: connect it again, then update CHANNEL in ammamma/youtube.py')

def look(post): return ask('query($input: PostInput!) { post(input: $input) { status externalLink sentAt dueAt error { message } } }',dict(input=dict(id=post)))['post']

def details(meta):
    te, en = meta.get('caption') or (meta['script'][-1],meta['english'][-1])
    label = f" ({meta['label']})" if meta.get('label') else ''
    title = f"{meta['title']}{label} | Vikram Betaal Telugu Story"
    return title[:100], f"{te} 👵🏽📖\n{en}\n\nఅమ్మమ్మ చెప్పే విక్రమార్క బేతాళ కథ. మరిన్ని కథల కోసం Subscribe చేసుకోండి.\nA Vikram Betaal story in Telugu, told by Ammamma.\n\n{TAGS}"

def send(tag, at=None, draft=False, pause=30):
    org, repo = organization(), os.environ['GITHUB_REPOSITORY']
    ig.gh('release','download',tag,'--repo',repo,'--dir','publish','--clobber','-p','meta.json')
    title, text = details(json.loads(open('publish/meta.json',encoding='utf-8').read()))
    # the repository is private: Buffer fetches its own copy from GitHub's short-lived link, which is never printed
    asset = http(UPLOAD,dict(url=ig.link(repo,tag),metadata=dict(filename='short.mp4',organizationId=org)),headers={'Prefer':'wait=60'})
    data = dict(channelId=CHANNEL,text=text,schedulingType='automatic',needsApproval=False,mode='addToQueue' if draft else 'customScheduled' if at else 'shareNow',
                assets=[dict(video=dict(id=asset['id']))],metadata=dict(youtube=dict(title=title,categoryId='27',privacy='public',type='short',madeForKids=True,isAiGenerated=True)))
    if at: data['dueAt'] = at.strftime('%Y-%m-%dT%H:%M:%S.000Z')
    if draft: data['saveToDraft'] = True
    for _ in range(12):
        r = ask(CREATE,dict(input=data),sending=True)['createPost']
        if r.get('post'): return r['post']['id'], title
        if not re.search(r'process|ready',r.get('message',''),re.I): break
        time.sleep(pause)                                   # Buffer is still fetching the video
    sys.exit(f"Buffer refused the video: {r.get('message',r['__typename'])}")

def mark(tag, line):
    """replace the one "youtube:" line of a release"""
    repo = os.environ['GITHUB_REPOSITORY']
    body = json.loads(ig.gh('release','view',tag,'--repo',repo,'--json','body'))['body']
    body = re.sub(r'\n*^youtube: .*$','',body,flags=re.M).rstrip()
    ig.gh('release','edit',tag,'--repo',repo,'--notes',body+(f'\n\n{line}' if line else ''))

def entry(r):
    m = re.search(r'^youtube: (\S+)',r['body'] or '',re.M)
    return m and m[1]

def due(rels, day):
    """today's evening story, when Instagram has it and YouTube does not"""
    return next((r['tag_name'] for r in rels if re.search(rf'^{ig.POSTED} \d+ {day} pm$',r['body'] or '',re.M) and not entry(r)),None)

def wait(post, pause=15):
    for _ in range(40):
        p = look(post)
        if p['status']=='sent': return p.get('externalLink') or 'https://www.youtube.com/@AmmammaKathalu'
        if p['status']=='error': return None
        time.sleep(pause)
    return 'on its way, in a few minutes'

def post(pause=15):
    rels, day = ig.releases(), ig.today(); now = datetime.datetime.now(datetime.timezone.utc); at = None
    last = next((r for r in reversed(rels) if entry(r) and entry(r)!='started'),None)
    if last:
        p = look(entry(last))
        if p['status']=='error':
            # a booked one that failed after we had left: say so; it is tried again only on its own day
            mark(last['tag_name'],None); last['body'] = re.sub(r'^youtube: .*$','',last['body'],flags=re.M)
            ig.tell('⚠️ A story did not reach YouTube',f"{ig.story_of(last['tag_name'])}: {(p.get('error') or {}).get('message')}. It is on Instagram.")
        elif p.get('sentAt') or p.get('dueAt'):
            free = datetime.datetime.fromisoformat((p.get('sentAt') or p['dueAt']).replace('Z','+00:00'))+GAP
            at = free if free>now else None
    tag = due(rels,day)
    if not tag: print('Nothing for YouTube now'); return
    mark(tag,'youtube: started')                            # first: a lost reply must never lead to the same video twice
    try: n, title = send(tag,at)
    except Unsure as e: sys.exit(f'{e}. Look in Buffer whether the video is there; it is not sent again by itself')
    except SystemExit: mark(tag,None); raise                # surely not sent: the backup start tries again
    mark(tag,f'youtube: {n}')
    if at: where = f'goes out by itself at {at+datetime.timedelta(hours=5,minutes=30):%I:%M %p} India time'
    else:
        where = wait(n,pause)
        if not where: mark(tag,None); sys.exit(f"YouTube did not take the video: {(look(n).get('error') or {}).get('message')}")
    i = ig.tell(f'▶️ YouTube: {title}',f'the evening story on YouTube: {where}')
    ig.gh('issue','close',str(i),'--repo',os.environ['GITHUB_REPOSITORY']); print('YouTube:',where)

if __name__=='__main__':
    what = sys.argv[1]
    if not os.environ.get('BUFFER_API_KEY','').strip():
        if what=='post': print('YouTube is not set up (no BUFFER_API_KEY secret): nothing to do'); sys.exit()
        sys.exit('Add the BUFFER_API_KEY secret first')
    if what=='check': organization()
    elif what=='test': print('Buffer has the draft:',send(ig.releases()[-1]['tag_name'],draft=True))
    elif what=='post': post()
    else: sys.exit('Unknown command')
