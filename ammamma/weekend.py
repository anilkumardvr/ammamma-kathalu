"""The big widescreen weekend story for YouTube, two a week by themselves (.github/workflows/weekend.yml, rules in WEEKEND.md).

  python ammamma/weekend.py step      what comes next? prints id= and step=write|make|none
  python ammamma/weekend.py post ID   uploads out/short.mp4; YouTube itself publishes it on Saturday or Sunday at 5:00 pm India time
  python ammamma/weekend.py again ID  a booked video was made again: out/ goes up as a new video at the same time, the old one stays private
  python ammamma/weekend.py move ID DAY  a booked video goes out on another Saturday or Sunday, e.g. 2027-01-09
  python ammamma/weekend.py retime    a booked video moves to today's rule for the hour, when TIMES was changed after it was booked
  python ammamma/weekend.py live      tells the owner about a video that YouTube has published since
  python ammamma/weekend.py keep ID   keeps the Reel (reel/short.mp4, reel/cover.jpg) in the release reel-<ID> until its video is live
  python ammamma/weekend.py reel      posts the Reel of a video that is live. ammamma/weekend_reels.txt: id | started, or the Instagram link

Stories are ammamma/stories/weekend-<its day>.yaml. ammamma/weekend_posted.txt: id | title | YouTube id | state | time (UTC).
State: uploading, private (the last step failed: tried again), booked, live, held. Until the owner has approved the first weekend
story (it is then in ammamma/stories/ as the model), nothing is written or made.
"""

import datetime as dt
import hashlib
import json
import os
import re
import subprocess as sp
import sys
import time
import urllib.parse
from pathlib import Path

import publish as ig
import youtube
import yt_api

DONE, STORIES, OUT = Path('ammamma/weekend_posted.txt'), Path('ammamma/stories'), Path('out')
INDIA = dt.timezone(dt.timedelta(hours=5, minutes=30))
OWNER = 'anilkumardvr'
TIMES = {
    5: 17,
    6: 17,
}  # India: one long story on each evening, ready before most people watch, 8 to 11 pm (the owner's wish of 2026-12-27)
LISTS = ['Kathalu', 'కథలు', 'Stories', 'Weekend', 'Long', 'Ghost']


def now():
    return dt.datetime.now(dt.timezone.utc)


def gh(*a):
    return sp.run(['gh', *a], check=True, capture_output=True, text=True).stdout


def rows():
    return (
        [[x.strip() for x in l.split('|')] for l in DONE.read_text(encoding='utf-8').splitlines() if l.count('|') == 4]
        if DONE.is_file()
        else []
    )


def utc(t):
    return t.astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def when(s):
    return dt.datetime.strptime(s, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=dt.timezone.utc)


def write(lines):
    DONE.write_text(''.join(' | '.join(r) + '\n' for r in lines), encoding='utf-8')


def save(story, title, video, state, at):
    write([r for r in rows() if r[0] != story] + [[story, title.replace('|', '/'), video, state, at]])


def slot():
    """the next free Saturday or Sunday, 5 pm"""
    t = now().astimezone(INDIA)
    day = t.date()
    taken = {r[4] for r in rows()}
    while True:
        if day.weekday() in TIMES:
            at = dt.datetime.combine(day, dt.time(TIMES[day.weekday()]), INDIA)
            if at - t > dt.timedelta(minutes=30) and utc(at) not in taken:
                return at
        day += dt.timedelta(days=1)


def refused(story):
    """held by the quality gate, not approved since, and the story file not corrected since: it is not made and paid for again and again"""
    get = lambda n: (
        [json.loads(x) for x in Path(f'history/{n}.jsonl').read_text(encoding='utf-8').splitlines() if x]
        if Path(f'history/{n}.jsonl').is_file()
        else []
    )
    held = max((x for x in get('manual_review') if x['story'] == story), key=lambda x: x['at'], default=None)
    if not held or any(x['story'] == story and x['at'] > held['at'] for x in get('approvals')):
        return False
    f = STORIES / f'{story}.yaml'
    return f.is_file() and hashlib.sha256(f.read_bytes()).hexdigest() == held.get('file')


def step():
    done = {r[0]: r for r in rows()}
    have = sorted(f.stem for f in STORIES.glob('weekend-*.yaml'))
    for r in done.values():
        if r[3] == 'private':
            return r[0], 'make'
    if os.getenv('AHEAD') == 'true':  # by hand: only write the next one that has no story yet, days before its turn
        day = slot().date()
        while day.weekday() not in TIMES or f'weekend-{day}' in have:
            day += dt.timedelta(days=1)
        return f'weekend-{day}', 'write'
    held = lambda i: re.search(
        r'^hold: true', (STORIES / f'{i}.yaml').read_text(encoding='utf-8'), re.M
    )  # waits for the owner's yes
    left = [
        i for i in have if i not in done and not refused(i)
    ]  # a held one waits; the next one is not kept waiting by it
    if left and held(left[0]):
        return left[0], 'none'
    if left:
        return left[0], 'make'
    story = f'weekend-{slot().date()}'
    if not have or story in have or slot() - now() > dt.timedelta(days=4):
        return story, 'none'  # no approved model yet, or this weekend has both stories
    return story, 'write'


def tell(title, text, close=False):
    n = (
        gh('issue', 'create', '--repo', os.environ['GITHUB_REPOSITORY'], '--title', title, '--body', f'@{OWNER} {text}')
        .strip()
        .rsplit('/', 1)[-1]
    )
    if close:
        gh('issue', 'close', n, '--repo', os.environ['GITHUB_REPOSITORY'])


def channel():
    api = yt_api.YouTube(os.environ['YOUTUBE_SIGNIN'])
    api.channel()
    return api


def details(meta):
    te, en = meta.get('caption') or ('', '')
    tags = '#AmmammaKathalu #TeluguStories #TeluguGhostStories #TeluguKathalu'
    return (
        f'{meta["title"]} | Telugu Ghost Story'[:100],
        f'{te} 👻\n{en}\n\nఅమ్మమ్మ చెప్పే దెయ్యం కథ. ప్రతి శనివారం, ఆదివారం ఒక కొత్త పెద్ద కథ! Subscribe చేసుకోండి.\nA long animated ghost story in Telugu, told by Ammamma. New ones every Saturday and Sunday.\n\n{youtube.about(meta)}\n\n{tags}',
    )


WORDS = ['Telugu ghost stories', 'Telugu horror stories', 'దెయ్యం కథలు', 'దెయ్యాల కథలు'] + [
    w for w in youtube.WORDS if not any(x in w for x in ('moral', 'kids', 'neethi', 'నీతి', 'పిల్లల', 'bedtime'))
]


def post(story, pause=15):
    meta = json.loads((OUT / 'meta.json').read_text(encoding='utf-8'))
    old = {r[0]: r for r in rows()}.get(story)
    if meta['story'] != story or not meta.get('wide') or not meta['narrated']:
        sys.exit('out/ holds another video')
    if old and old[3] != 'private':
        sys.exit(f'{story} is already on YouTube ({old[3]}): see {DONE}')
    api, (title, text), video = channel(), details(meta), old[2] if old else ''
    if not video:
        save(story, title, '', 'uploading', '')  # first: it must never go up twice
        try:
            video = api.upload(OUT / 'short.mp4', title, text, WORDS, youtube.for_kids(meta), pause)
        except Exception as e:
            if getattr(e, 'code', 500) < 500:
                write([r for r in rows() if r[0] != story])
            raise
        save(story, title, video, 'private', '')
    at = slot()
    missing = api.finish(
        video, OUT / 'cover.jpg', [] if old else LISTS, youtube.for_kids(meta), pause=pause, at=utc(at)
    )
    save(story, title, video, 'booked', utc(at))
    text = (
        f'the big weekend story is on YouTube and goes public by itself on **{at:%A %d %B} at {at:%I:%M %p} India time**.\n\n**{title}**\n\n'
        f'▶️ Watch it before anyone else: https://studio.youtube.com/video/{video}/edit\n\nNothing to do. To stop it, set it to Private there.'
        + ''.join(f'\n\n⚠️ Without its {x}' for x in missing)
    )
    print(text)
    tell(f'🎬 Ready for {at:%A}: {title}', text)


def again(story):
    old = {r[0]: r for r in rows()}.get(story)
    if not old or old[3] != 'booked' or when(old[4]) - now() < dt.timedelta(hours=6):
        sys.exit(f'{story} is not booked, or it is nearly its time')
    meta = json.loads((OUT / 'meta.json').read_text(encoding='utf-8'))
    if meta['story'] != story or not meta.get('wide') or not meta['narrated']:
        sys.exit('out/ holds another video')
    api, (title, text) = channel(), details(meta)
    # the new one first: when the upload fails, the old one simply keeps its time
    video = api.upload(OUT / 'short.mp4', title, text, WORDS, youtube.for_kids(meta))
    api.show(old[2], 'private', kids(story))  # it has no time any more, so it can never go out beside the new one
    save(story, title, video, 'private', '')
    missing = api.finish(video, OUT / 'cover.jpg', LISTS, youtube.for_kids(meta), at=old[4])
    save(story, title, video, 'booked', old[4])
    print(f'{story}: {old[2]} -> {video}, {old[4]}' + ''.join(f'\nWithout its {x}' for x in missing))


def keep(story):
    meta = json.loads(Path('reel/meta.json').read_text(encoding='utf-8'))
    repo = os.environ['GITHUB_REPOSITORY']
    if meta['story'] != story:
        sys.exit('reel/ holds another story')
    te = (meta.get('caption') or [''])[0]
    Path('reel/caption.txt').write_text(
        f'{meta["title"]} 👵🏽📖\n\n✨ {te}\n\n▶️ పూర్తి కథ మన YouTube ఛానల్‌లో ఉంది: @AmmammaKathaluWorld\n🔗 లింక్ బయోలో ఉంది. Subscribe చేసుకోండి బంగారాలూ!\n\n{ig.hashtags()}',
        encoding='utf-8',
    )
    files = [f'reel/{n}' for n in ('short.mp4', 'cover.jpg', 'caption.txt')]
    try:
        gh('release', 'view', f'reel-{story}', '--repo', repo, '--json', 'tagName')
        gh('release', 'upload', f'reel-{story}', *files, '--clobber', '--repo', repo)
    except sp.CalledProcessError:
        gh(
            'release',
            'create',
            f'reel-{story}',
            *files,
            '--repo',
            repo,
            '--prerelease',
            '--title',
            f'📱 {meta["title"]}',
            '--notes',
            'The first half for Instagram. It is posted by itself when the full video is live on YouTube.',
        )
    print('Reel kept')


def reel():
    """after the full video, never before it, and never twice"""
    f = Path('ammamma/weekend_reels.txt')
    repo = os.environ['GITHUB_REPOSITORY']
    had = {l.split('|')[0].strip() for l in f.read_text(encoding='utf-8').splitlines()} if f.is_file() else set()
    for story, title, video, state, at in rows():
        if state != 'live' or story in had or now() - when(at) > dt.timedelta(days=3):
            continue
        tag = f'reel-{story}'
        try:
            gh('release', 'download', tag, '--repo', repo, '--dir', 'reel-post', '--clobber', '-p', 'caption.txt')
        except sp.CalledProcessError:
            print('No Reel for', story)
            continue
        base = f'https://graph.facebook.com/{ig.API}'
        user = ig.account(base)
        old = f.read_text(encoding='utf-8') if f.is_file() else ''
        form = lambda **k: urllib.parse.urlencode(k).encode()
        box = ig.call(
            f'{base}/{user}/media',
            form(
                media_type='REELS',
                video_url=ig.link(repo, tag),
                cover_url=ig.link(repo, tag, 'cover.jpg'),
                share_to_feed='true',
                is_ai_generated='true',
                caption=Path('reel-post/caption.txt').read_text(encoding='utf-8'),
            ),
            label='Create',
        )['id']
        for _ in range(40):
            reply = ig.call(f'{base}/{box}?fields=status_code,status', label='Status')
            if reply['status_code'] == 'FINISHED':
                break
            if reply['status_code'] in ('ERROR', 'EXPIRED'):
                sys.exit(f'Instagram could not process the Reel: {str(reply.get("status"))[:200]}')
            time.sleep(30)
        else:
            sys.exit('Instagram is still processing the Reel. Nothing was posted.')
        f.write_text(old + f'{story} | started\n', encoding='utf-8')  # first: it must never be posted twice
        media = ig.call(f'{base}/{user}/media_publish', form(creation_id=box), label='Publish')['id']
        try:
            where = ig.call(f'{base}/{media}?fields=permalink', label='Link')['permalink']
        except SystemExit:
            where = f'https://www.instagram.com/{ig.CHANNEL}/'
        f.write_text(old + f'{story} | {where}\n', encoding='utf-8')
        tell(
            f'✅ Posted: first half of {title}',
            f'the first half is on Instagram: {where}\n\nThe full story: https://youtu.be/{video}',
            True,
        )
        print('Reel:', where)


def kids(story):
    f = STORIES / f'{story}.yaml'
    return not (f.is_file() and re.search(r'^audience: everyone\s*$', f.read_text(encoding='utf-8'), re.M))


def retime():
    for story, title, video, state, at in rows():
        old = when(at).astimezone(INDIA) if state == 'booked' else None
        if not old or TIMES.get(old.weekday(), old.hour) == old.hour:
            continue
        new = old.replace(hour=TIMES[old.weekday()], minute=0)
        if min(new, old) - now() < dt.timedelta(minutes=20):
            continue
        api = channel()
        if api.state(video) == 'private':
            api.show(video, kids=kids(story), at=utc(new))
            save(story, title, video, 'booked', utc(new))
            print(f'{story}: {at} -> {utc(new)}')


def move(story, day):
    day = dt.date.fromisoformat(day)
    old = {r[0]: r for r in rows()}.get(story)
    if not old or old[3] != 'booked' or day.weekday() not in TIMES:
        sys.exit(f'{story} is not booked, or {day} is no Saturday or Sunday')
    at = utc(dt.datetime.combine(day, dt.time(TIMES[day.weekday()]), INDIA))
    if any(r[4] == at for r in rows()) or when(at) - now() < dt.timedelta(hours=1):
        sys.exit(f'{day} is taken or over')
    api = channel()
    if api.state(old[2]) != 'private':
        sys.exit('The video is already public')
    api.show(old[2], kids=kids(story), at=at)
    save(story, old[1], old[2], 'booked', at)
    print(f'{story}: {old[4]} -> {at}')


def live():
    due = [r for r in rows() if r[3] == 'booked' and when(r[4]) < now()]
    if not due:
        print('Nothing new is live')
        return
    api = channel()
    for story, title, video, _, at in due:
        if api.state(video) == 'public':
            save(story, title, video, 'live', at)
            tell(f'✅ Posted: {title}', f'the big weekend story is live on YouTube: https://youtu.be/{video}', True)
            print('Live:', video)
        elif now() - when(at) > dt.timedelta(hours=3):
            save(story, title, video, 'held', at)
            print('Not public: left as it is')


def quiet():
    """a day in India on which nothing new is made (quiet_days.txt); booked videos and their Reels go on"""
    f, day = Path('quiet_days.txt'), str((dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=5, minutes=30)).date())
    return f.is_file() and any(
        x.startswith(day) and 'no making' in x for x in f.read_text(encoding='utf-8').splitlines()
    )


if __name__ == '__main__':
    what = sys.argv[1]
    if what == 'step':
        print('id={}\nstep={}'.format(*(('', 'none') if quiet() else step())))
    elif what == 'post':
        post(sys.argv[2])
    elif what == 'again':
        again(sys.argv[2])
    elif what == 'retime':
        retime()
    elif what == 'move':
        move(sys.argv[2], sys.argv[3])
    elif what == 'live':
        live()
    elif what == 'keep':
        keep(sys.argv[2])
    elif what == 'reel':
        reel()
    else:
        sys.exit('Unknown command')
