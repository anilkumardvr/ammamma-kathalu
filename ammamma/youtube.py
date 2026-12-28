"""Every story goes to YouTube right after it is on Instagram, with its thumbnail, straight through the owner's own Google app.

  python ammamma/youtube.py post     the stories that Instagram has since yesterday and YouTube does not
  python ammamma/youtube.py test     uploads the newest story and leaves it private
  python ammamma/youtube.py check    does the sign-in work, and is it the right channel?

Needs the secret YOUTUBE_SIGNIN (made by the connect command); without it nothing happens. State lives in the release notes
("youtube: ..."), like Instagram's: uploading, then the video's id while it is still private, then posted.
"""

import datetime
import json
import os
import re
import sys
from pathlib import Path

import publish as ig
import yt_api

SINCE = '2026-12-26'  # earlier stories were uploaded by hand
# few and true: a pile of popular words counts as misleading in videos for children (YouTube's quality principles)
TAGS = '#AmmammaKathalu #TeluguStories #TeluguMoralStories #NeethiKathalu #Shorts'
WORDS = [
    'Telugu stories',
    'Telugu kathalu',
    'అమ్మమ్మ కథలు',
    'Ammamma Kathalu',
    'నీతి కథలు',
    'పిల్లల కథలు',
    'Telugu stories for kids',
    'Telugu moral stories',
    'neethi kathalu',
    'bedtime stories Telugu',
    'kids stories Telugu',
    'Telugu animated stories',
    'grandma stories',
]
LISTS = ['Kathalu', 'కథలు', 'Stories']  # added to the channel's playlists with one of these in the title
OUT = Path('publish')


def for_kids(meta):
    """YouTube's audience question, a legal statement (COPPA): only a story written for all ages may say no"""
    return meta.get('audience') != 'everyone'


def about(meta):
    """what is special about this very story, and how it was made: YouTube reads the descriptions when it reviews a channel"""
    old = 'traditional' in (meta.get('source') or '').lower() and meta.get('kind') != 'original'
    lines = [f'💛 What this story teaches: {meta["moral"]}'] if meta.get('moral') else []
    lines.append(
        '📖 An old Indian folk tale, retold in our own words.' if old else '📖 An original story from Ammamma Kathalu.'
    )
    return '\n'.join([*lines, '🎨 The pictures and voices are made with AI tools.'])


def details(meta):
    te, en = meta.get('caption') or (meta['script'][-1], meta['english'][-1])
    label = f' ({meta["label"]})' if meta.get('label') else ''
    title = f'{meta["title"]}{label} | Telugu Moral Story for Kids'
    return (
        title[:100],
        f'{te} 👵🏽📖\n{en}\n\nఅమ్మమ్మ చెప్పే నీతి కథ. మరిన్ని కథల కోసం Subscribe చేసుకోండి.\nA moral story for children in Telugu, told by Ammamma.\n\n{about(meta)}\n\n{TAGS}',
    )


def files(tag):
    OUT.mkdir(exist_ok=True)
    ig.gh(
        'release',
        'download',
        tag,
        '--repo',
        os.environ['GITHUB_REPOSITORY'],
        '--dir',
        str(OUT),
        '--clobber',
        '-p',
        'meta.json',
        '-p',
        'short.mp4',
        '-p',
        'cover.jpg',
    )
    return details(json.loads((OUT / 'meta.json').read_text(encoding='utf-8')))


def mark(tag, line):
    """replace the one "youtube:" line of a release"""
    repo = os.environ['GITHUB_REPOSITORY']
    body = json.loads(ig.gh('release', 'view', tag, '--repo', repo, '--json', 'body'))['body']
    body = re.sub(r'\n*^youtube: .*$', '', body, flags=re.M).rstrip()
    ig.gh('release', 'edit', tag, '--repo', repo, '--notes', body + (f'\n\n{line}' if line else ''))


def entry(r):
    m = re.search(r'^youtube: (.*)$', r['body'] or '', re.M)
    return m and m[1]


def due(rels, day):
    """on Instagram today or yesterday (India), and not on YouTube"""
    days = {day, (datetime.date.fromisoformat(day) - datetime.timedelta(days=1)).isoformat()}
    out = []
    for r in rels:
        m = re.search(rf'^{ig.POSTED} \d+ (\S+) (am|pm)$', r['body'] or '', re.M)
        if m and m[1] in days and m[1] >= SINCE and not entry(r):
            out.append(r['tag_name'])
    return out


def go(api, tag, video, title, first, pause):
    missing = api.finish(video, OUT / 'cover.jpg', LISTS if first else [], True, pause=pause)
    link = f'https://youtube.com/shorts/{video}'
    mark(tag, f'youtube: posted {link}')
    print('YouTube:', link, *missing)
    n = ig.tell(
        f'▶️ YouTube: {title}', f'the story is on YouTube: {link}' + ''.join(f'\n\n⚠️ Without its {x}' for x in missing)
    )
    ig.gh('issue', 'close', str(n), '--repo', os.environ['GITHUB_REPOSITORY'])


def main(what, pause=15):
    api = yt_api.YouTube(os.environ['YOUTUBE_SIGNIN'])
    print('YouTube channel:', api.channel())
    if what == 'check':
        return
    rels = ig.releases()
    if what == 'test':
        title, text = files(rels[-1]['tag_name'])
        video = api.upload(OUT / 'short.mp4', 'Test ' + title[:90], text, WORDS, True)
        missing = api.finish(video, OUT / 'cover.jpg', [], True, 'private', pause)
        print('Test video is private:', video, '· missing:', missing or 'nothing')
        return
    for r in rels:  # uploaded earlier but not public yet
        m = re.fullmatch(r'private (\S+)', entry(r) or '')
        if m:
            go(api, r['tag_name'], m[1], files(r['tag_name'])[0], False, pause)
    todo = due(rels, ig.today())
    if not todo:
        print('Nothing new for YouTube')
    for tag in todo:
        ok, why = ig.approved(tag)
        if not ok:
            print(f'::error::{tag} is not uploaded: {why}')
            continue
        title, text = files(tag)
        mark(tag, 'youtube: uploading')  # first: the same story must never go up twice
        try:
            video = api.upload(OUT / 'short.mp4', title, text, WORDS, True, pause)
        except yt_api.Failed as e:
            if getattr(e, 'code', 500) < 500:
                mark(tag, None)  # surely not there: the backup start tries again
            raise
        mark(tag, f'youtube: private {video}')
        go(api, tag, video, title, True, pause)


if __name__ == '__main__':
    if not os.environ.get('YOUTUBE_SIGNIN', '').strip():
        if sys.argv[1] == 'post':
            print('YouTube is not set up (no YOUTUBE_SIGNIN secret): nothing to do')
            sys.exit()
        sys.exit('Add the YOUTUBE_SIGNIN secret first')
    try:
        main(sys.argv[1])
    except yt_api.Failed as e:
        sys.exit(f'YouTube: {e}')
