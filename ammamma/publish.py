"""Instagram publishing.

  python ammamma/publish.py post TAG      post the video of a release to Instagram
  python ammamma/publish.py try TAG       let Instagram fetch and check it, without posting
  python ammamma/publish.py repost TAG    post again after the owner deleted the first reel
  python ammamma/publish.py ready TAG     put a new video in line and tell the owner
  python ammamma/publish.py due [last]    post the next video in line, two a day at 6:30 pm and 9 pm India time
                                          (one more on the days in ammamma/extra_posts.txt)
  python ammamma/publish.py review TAG    the quality gate did not approve it: hold it and tell the owner
  python ammamma/publish.py needed        exit 0 while fewer than four finished videos wait (the next two days; more on an extra day)
  python ammamma/publish.py problem TEXT  tell the owner that something failed

State lives in this repository's private releases, so automation makes no commits.
Instagram fetches the video from GitHub's short-lived signed link. (Meta's direct upload gives up on
videos of this length with ProcessingFailedError.) Tokens and links are never printed.
"""

import datetime
import json
import os
import re
import subprocess as sp
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = 'v27.0'
CHANNEL = 'ammammakathaluworld'
STARTED, POSTED = 'instagram: started', 'instagram: posted'
READY, HELD = 'instagram: ready', 'instagram: held'
REVIEW = 'instagram: review'  # waits for the owner: the quality gate did not approve it
OWNER = 'anilkumardvr'
COPY, COPY_REPORT = (
    'youtube.mp4',
    'youtube-report.json',
)  # older releases: the same story with the new opening and goodbye
# Instagram allows five hashtags per post: three of our own + one trending pair, a different pair every day
TAGS = '#AmmammaKathalu #TeluguStories #MoralStories'
TRENDING = ('#ViralReels #TrendingReels', '#ReelsInstagram #ExplorePage', '#Trending #IndianReels')


def gh(*a):
    return sp.run(['gh', *a], check=True, capture_output=True, text=True).stdout


def india():
    return datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=5, minutes=30)


def today():
    """the date in India, where the viewers are"""
    return india().date().isoformat()


def slot():
    """'pm' from 6:15 pm and 'late' from 8:50 pm (India), else None: two videos a day (the owner's wish of 2026-12-28)"""
    t = india()
    m = t.hour * 60 + t.minute
    return 'late' if m >= 20 * 60 + 50 else 'pm' if m >= 18 * 60 + 15 else None


def releases():
    pages = json.loads(
        gh('api', '--paginate', '--slurp', f'repos/{os.environ["GITHUB_REPOSITORY"]}/releases?per_page=100')
    )
    return sorted((r for page in pages for r in page if story_of(r['tag_name'])), key=lambda r: r['created_at'])


def state(notes):
    m = re.search(r'^instagram: (\w+)', notes or '', re.M)
    return m[1] if m else None


def set_state(tag, line):
    """replace the one "instagram:" line of a release"""
    repo = os.environ['GITHUB_REPOSITORY']
    body = json.loads(gh('release', 'view', tag, '--repo', repo, '--json', 'body'))['body']
    body = re.sub(r'\n*^instagram: .*$', '', body, flags=re.M).rstrip()
    gh('release', 'edit', tag, '--repo', repo, '--notes', f'{body}\n\n{line}')


def in_line(rels):
    """one video per story: the newest copy, in the place of the first one"""
    line = list({story_of(r['tag_name']): r for r in rels if state(r['body']) == 'ready'}.values())
    return sorted(
        line, key=lambda r: story_of(r['tag_name']) not in first_today()
    )  # a stable sort: the others keep their order


def first_today():
    """the stories that go out before all others today (India): lines "YYYY-MM-DD story-id" in ammamma/first_posts.txt"""
    f = Path('ammamma/first_posts.txt')
    rows = [x.split() for x in f.read_text(encoding='utf-8').splitlines()] if f.is_file() else []
    return {x[1] for x in rows if len(x) == 2 and x[0] == today()}


def extra_today():
    """each line of ammamma/extra_posts.txt with today's India date allows one more video today"""
    f = Path('ammamma/extra_posts.txt')
    return f.read_text(encoding='utf-8').split('\n').count(today()) if f.exists() else 0


def quiet(what):
    """is this a quiet day in India for "one post" or "no making"? (quiet_days.txt)"""
    f = Path('quiet_days.txt')
    return f.is_file() and any(x.startswith(today()) and what in x for x in f.read_text(encoding='utf-8').splitlines())


def slot_done(rels):
    when = r'\w+' if quiet('one post') else slot()  # one video on a quiet day: 9 pm only helps out when 6:30 pm failed
    return (
        sum(bool(re.search(rf'^{POSTED} \d+ {today()} {when}$', r['body'] or '', re.M)) for r in rels) > extra_today()
    )


def older(tag):
    """was this release made from a version of the code without the quality gate? Any other failure counts as no"""
    r = sp.run(
        ['gh', 'api', f'repos/{os.environ["GITHUB_REPOSITORY"]}/contents/quality/gate.py?ref={tag}'],
        capture_output=True,
        text=True,
    )
    return r.returncode != 0 and 'HTTP 404' in r.stderr


def approved(tag):
    """(may this video go out?, why): the quality gate's report must belong to exactly this file (quality/gate.py)"""
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from quality import gate

    r = json.loads(gh('api', f'repos/{os.environ["GITHUB_REPOSITORY"]}/releases/tags/{tag}'))
    files = {a['name']: a for a in r['assets']}
    report = None
    if gate.REPORT in files:
        report = json.loads(
            gh('api', '-H', 'Accept: application/octet-stream', files[gate.REPORT]['url'].split('api.github.com/')[-1])
        )
    return gate.allowed(report, (files.get('short.mp4') or {}).get('digest'), report is None and older(tag))


def own_copy(tag, report):
    """may the YouTube copy of this release be used? Its own checks must have passed, and it must be exactly that file. When only its points
    were too few, the owner's yes for the story counts for it too"""
    r = json.loads(gh('api', f'repos/{os.environ["GITHUB_REPOSITORY"]}/releases/tags/{tag}'))
    names = {a['name']: a for a in r['assets']}
    if COPY not in names or not report:
        return False
    if any(report['hard'].values()) or report.get('dry_run'):
        return False
    return report.get('video_sha256') == (names[COPY].get('digest') or '').removeprefix('sha256:')


def best_video(tag):
    """the file for Instagram: in releases made before 2026-12-31 the copy with the new opening, when its own checks passed (the owner's wish)"""
    assets = json.loads(gh('api', f'repos/{os.environ["GITHUB_REPOSITORY"]}/releases/tags/{tag}'))['assets']
    url = next((a['url'] for a in assets if a['name'] == COPY_REPORT), None)
    if not url:
        return 'short.mp4'
    report = json.loads(gh('api', '-H', 'Accept: application/octet-stream', url.split('api.github.com/')[-1]))
    return COPY if own_copy(tag, report) else 'short.mp4'


def review(tag):
    """the quality gate did not approve this video: the owner decides (workflow "Quality: approve a video")"""
    from_report = Path('out/quality-report.json')
    r = json.loads(from_report.read_text(encoding='utf-8'))
    set_state(tag, REVIEW)
    why = '\n'.join(f'- {x}' for x in reasons(r))
    way = (
        'A check that must be right failed, so it cannot be approved by hand. Correct the story and make it again.'
        if any(r['hard'].values())
        else f'Good enough all the same? Actions → **Quality: approve a video** → `{tag}`.'
    )
    tell(
        f'🟡 Not published, please look: {r["title"]}',
        f'the quality check gave {r["score"]} of 100 points.\n\n{why}\n\n▶️ https://github.com/{os.environ["GITHUB_REPOSITORY"]}/releases/tag/{tag}\n\n{way}',
    )


def reasons(r):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from quality import gate

    return gate.reasons(r)


def tell(title, text, number=None):
    """GitHub e-mails (and pushes to its phone app) every issue or comment that names the owner"""
    repo, text = os.environ['GITHUB_REPOSITORY'], f'@{OWNER} {text}'
    if number:
        gh('issue', 'comment', str(number), '--repo', repo, '--body', text)
        return number
    return gh('issue', 'create', '--repo', repo, '--title', title, '--body', text).strip().rsplit('/', 1)[-1]


def notice(body):
    m = re.search(r'^notice: #(\d+)', body or '', re.M)
    return m and m[1]


def ready(tag):
    repo, title = os.environ['GITHUB_REPOSITORY'], os.environ.get('TITLE', tag)
    n = tell(
        f'🎬 Ready: {title}',
        f'the next story is ready.\n\n**{title}**\n\n▶️ Watch it and see the thumbnail: https://github.com/{repo}/releases/tag/{tag}\n\n'
        'It goes to Instagram by itself at the next posting time (**6:30 pm or 9 pm India time**, two videos a day). To stop it, close this issue before then.',
    )
    body = json.loads(gh('release', 'view', tag, '--repo', repo, '--json', 'body'))['body']
    gh('release', 'edit', tag, '--repo', repo, '--notes', f'{body}\nnotice: #{n}\n\n{READY}')
    print('In line for the next post')


def due(last=False):
    rels = releases()
    if not slot():
        print('Not the posting time')
        return
    if slot_done(rels):
        print('Already posted for this time')
        return
    line = in_line(rels)
    for old in rels:  # a remade story replaces its earlier copies for good
        if state(old['body']) == 'ready' and old not in line:
            set_state(old['tag_name'], HELD)
            print('Held: a newer copy is in line')
    if not line:
        if last:
            tell(
                '⚠️ No story was posted today',
                'no finished video was in line at the posting time. The next one is made for the next posting time.',
            )
        print('Nothing in line')
        return
    closed = lambda r: (
        (n := notice(r['body']))
        and json.loads(gh('issue', 'view', n, '--repo', os.environ['GITHUB_REPOSITORY'], '--json', 'state'))['state']
        == 'CLOSED'
    )
    r = line[0]
    ok, why = approved(r['tag_name'])
    print('Quality gate:', why)
    if not ok:
        set_state(r['tag_name'], REVIEW)
        tell('🟡 Not posted, please look', f'{r["tag_name"]} was next in line, but it has no approval: {why}')
        return
    if closed(r):
        set_state(r['tag_name'], HELD)
        print('Held: its notice was closed')
        return  # any other story keeps its own time
    post(r['tag_name'])


def story_of(tag):
    m = re.fullmatch(r'ammamma-([a-z0-9_-]+)-\d+', tag)
    return m and m[1]


def hashtags(day=None):
    return TAGS + ' ' + TRENDING[datetime.date.fromisoformat(day or today()).toordinal() % len(TRENDING)]


def caption(meta):
    part = f' · {meta["label"]}' if meta.get('label') else ''
    more = '⏳ మిగతా కథ తర్వాతి వీడియోలో! ' if meta.get('part') and meta['part'][0] < meta['part'][1] else ''
    te, en = meta.get('caption') or (meta['script'][-1], meta['english'][-1])
    return f'{meta["title"]}{part} 👵🏽📖\n\n✨ {te}\n{en}\n\n{more}మరిన్ని కథల కోసం ఫాలో అవ్వండి 💛\n\n{hashtags()}'


def call(url, data=None, headers=None, label='Instagram'):
    auth = {'Authorization': 'Bearer ' + os.environ['INSTAGRAM_TOKEN']}
    req = urllib.request.Request(url, data, {**auth, **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            reply = json.loads(e.read())
        except Exception:
            reply = {}
        err, info = reply.get('error') or {}, reply.get('debug_info') or {}
        code = err.get('code')
        why = f'{info.get("type") or err.get("type")}: {info.get("message") or err.get("error_user_msg") or err.get("message")}'
        why = why.replace(os.environ['INSTAGRAM_TOKEN'], '***').strip()[:300]
        sys.exit(
            f'{label}: HTTP {e.code}, Meta error code {code}, {why}'
            + (' (token expired or lacks permission)' if code in (10, 190, 200) else '')
        )
    except (TimeoutError, urllib.error.URLError):
        sys.exit(f'{label}: connection failed')


def account(base):
    """the channel's Instagram ID, found through its linked Page; never any other account the token can see"""
    pages = call(f'{base}/me/accounts?fields=instagram_business_account{{id,username}}&limit=100', label='Account')[
        'data'
    ]
    for p in pages:
        ig = p.get('instagram_business_account') or {}
        if ig.get('username') == CHANNEL:
            return ig['id']
    sys.exit(f'The token cannot see @{CHANNEL}. Assign its Page and Instagram account to the system user.')


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def link(repo, tag, name='short.mp4'):
    """GitHub's signed link to the release video. It works without a login for a few minutes, so Instagram can fetch the
    file while the repository stays private. It is never printed."""
    assets = json.loads(gh('api', f'repos/{repo}/releases/tags/{tag}'))['assets']
    asset = next((a for a in assets if a['name'] == name), None)
    if not asset:
        if name != 'short.mp4':
            return None
        sys.exit('This release has no video')
    req = urllib.request.Request(
        asset['url'],
        headers={'Accept': 'application/octet-stream', 'Authorization': 'Bearer ' + os.environ['GH_TOKEN']},
    )
    try:
        urllib.request.build_opener(NoRedirect).open(req, timeout=60)
    except urllib.error.HTTPError as e:
        if e.code in (301, 302, 307) and e.headers.get('Location'):
            return e.headers['Location']
        sys.exit(f'GitHub: HTTP {e.code} for the video link')
    sys.exit('GitHub gave no link for the video')


def post(tag, live=True, again=False):
    if not os.getenv('INSTAGRAM_TOKEN', '').strip():
        sys.exit('Missing repository setting INSTAGRAM_TOKEN')
    if not story_of(tag):
        sys.exit('Not a story release')
    repo = os.environ['GITHUB_REPOSITORY']
    body = json.loads(gh('release', 'view', tag, '--repo', repo, '--json', 'body'))['body']
    # again: the owner deleted the old reel and asked for a new one. Never used by the daily run.
    if live and state(body) in (('started',) if again else ('started', 'posted')):
        sys.exit(
            'This video was already posted or attempted. Check Instagram. To retry, remove the "instagram:" line from the release notes.'
        )
    if live:
        ok, why = approved(tag)
        if not ok:
            sys.exit(f'Not posted: {why}')
    out = Path('publish')
    out.mkdir(exist_ok=True)
    gh('release', 'download', tag, '--repo', repo, '--dir', str(out), '--clobber', '-p', 'meta.json')
    meta = json.loads((out / 'meta.json').read_text())
    if not meta['narrated']:
        sys.exit('This video has no narration, so it will not be posted.')
    base = f'https://graph.facebook.com/{API}'
    user = account(base)
    fields = dict(
        media_type='REELS', video_url=link(repo, tag, best_video(tag)), caption=caption(meta), share_to_feed='true'
    )
    fields.update(is_ai_generated='true')  # Instagram's AI label: pictures and voices are made with AI tools
    thumb = link(repo, tag, 'cover.jpg')
    fields.update(dict(cover_url=thumb) if thumb else dict(thumb_offset='1500'))
    form = urllib.parse.urlencode(fields).encode()
    box = call(f'{base}/{user}/media', form, label='Create')['id']
    for _ in range(20):
        reply = call(f'{base}/{box}?fields=status_code,status', label='Status')
        phase = reply['status_code']
        if phase == 'FINISHED':
            break
        if phase in ('ERROR', 'EXPIRED'):
            sys.exit(f'Instagram could not process the video: {str(reply.get("status"))[:200]}')
        time.sleep(30)
    else:
        sys.exit('Instagram is still processing the video. Nothing was posted.')
    if not live:
        print('Instagram accepts the video and its thumbnail. Nothing was posted.')
        return
    # Mark first: a lost reply must never lead to the same story being posted twice.
    set_state(tag, STARTED)
    media = call(
        f'{base}/{user}/media_publish', urllib.parse.urlencode({'creation_id': box}).encode(), label='Publish'
    )['id']
    set_state(tag, f'{POSTED} {media} {today()} {slot()}')
    if os.environ.get('GITHUB_OUTPUT'):
        open(os.environ['GITHUB_OUTPUT'], 'a').write('posted=yes\n')
    print('Posted to Instagram')
    try:
        where = call(f'{base}/{media}?fields=permalink', label='Link')['permalink']
    except SystemExit:
        where = f'https://www.instagram.com/{CHANNEL}/'
    n = notice(body)
    tell(f'✅ Posted: {meta["title"]}', f'the story is live on Instagram ({CHANNEL}): {where}', n)
    if n:
        gh('issue', 'close', n, '--repo', repo)


if __name__ == '__main__':
    what, rest = sys.argv[1], sys.argv[2:]
    if what == 'post':
        post(rest[0])
    elif what == 'try':
        post(rest[0], live=False)
    elif what == 'repost':
        post(rest[0], again=True)
    elif what == 'ready':
        ready(rest[0])
    elif what == 'review':
        review(rest[0])
    elif what == 'due':
        for i in range(1 + extra_today()):
            due(rest == ['last'] and i == 0)  # an extra day: two stories, one right after the other
    elif what == 'needed':
        if quiet('no making'):
            sys.exit('A quiet day (quiet_days.txt): nothing new is made')
        rels = releases()
        if len(in_line(rels)) >= 4 * (1 + extra_today()):
            sys.exit('The next four videos are already waiting')
        if (
            sum(state(r['body']) == 'review' for r in rels) >= 3
        ):  # cost control: no more paid voices until the owner has looked
            sys.exit('Three videos wait for the owner: nothing new is made until then')
    elif what == 'problem':
        tell(
            '⚠️ ' + rest[0],
            f'{rest[0]}. Details: https://github.com/{os.environ["GITHUB_REPOSITORY"]}/actions/runs/{os.environ.get("GITHUB_RUN_ID", "")}',
        )
    else:
        sys.exit('Unknown command')
