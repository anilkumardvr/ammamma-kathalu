"""The channel's description on YouTube: `read description` shows it, `description` puts ammamma/brand/description.txt (and keywords.txt) there."""

import json
import os
import sys
from pathlib import Path

import yt_api

B = Path('ammamma/brand')
api = yt_api.YouTube(os.environ['YOUTUBE_SIGNIN'])
print('YouTube channel:', api.channel())
if sys.argv[1] == 'description':
    before = api.about()[0]
    w = B / 'keywords.txt'
    api.about(
        (B / 'description.txt').read_text(encoding='utf-8').strip(),
        w.read_text(encoding='utf-8').strip() if w.is_file() else None,
    )
    now = api.about()[0]
    print(
        'Other settings changed:',
        [k for k, v in before.items() if k not in ('description', 'keywords') and now.get(k) != v] or 'none',
    )
print('ABOUT', json.dumps(api.about(), ensure_ascii=False))
