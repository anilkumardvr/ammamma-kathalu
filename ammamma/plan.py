"""What to write today. Usage: python ammamma/plan.py pick [ID] | files ID | queue"""

import datetime
import json
import sys
from pathlib import Path

import yaml

A = Path('ammamma')
STORIES = A / 'stories'


def files(tale):
    """story ids of a tale: one, or its parts in order (tale-p1, tale-p2, ...)"""
    if (STORIES / f'{tale}.yaml').exists():
        return [tale]
    out = []
    while (STORIES / f'{tale}-p{len(out) + 1}.yaml').exists():
        out.append(f'{tale}-p{len(out) + 1}')
    return out


def ids(name):
    f = A / name
    return f.read_text(encoding='utf-8').split() if f.exists() else []


GAP = 3  # so many other stories between two about the same people (the owner's wish of 2026-12-31: not Ravi every day)


def series():
    """the stories about the same people, from quality/config.yaml"""
    f = Path('quality/config.yaml')
    c = yaml.safe_load(f.read_text(encoding='utf-8')) if f.exists() else {}
    return [set(s['stories']) for s in (c.get('originality') or {}).get('series') or []]


def queue():
    """the waiting stories that may be made now, in order. One of a series rests until GAP others were made after the last one"""
    done = ids('done.txt')
    rest = set().union(*(s for s in series() if s & set(done[-GAP:])), set())
    return [i for i in ids('waiting.txt') if i not in done and i not in rest]


def pick(want=''):
    """a story already waiting is used up first, so the parts of a long tale follow each other day by day"""
    if not want and queue():
        return None
    tales = yaml.safe_load((A / 'tales.yml').read_text(encoding='utf-8'))['tales']
    if want:
        t = next((x for x in tales if x['id'] == want), None)
    else:
        t = next((x for x in tales if not files(x['id'])), None)
    new, n = (
        'katha-' + datetime.date.today().strftime('%Y%m%d'),
        1,
    )  # after the last tale of the list: two new ones a day
    while files(new + (f'-{n}' if n > 1 else '')):
        n += 1
    return t or dict(
        id=want or new + (f'-{n}' if n > 1 else ''),
        kind='original',
        hint='Invent a new original tale with a surprise and a kind, clear lesson, different from every story in ammamma/stories/ and every hint in ammamma/tales.yml.',
    )


if __name__ == '__main__':
    if sys.argv[1] == 'queue':
        print('\n'.join(queue()))
    elif sys.argv[1] == 'files':
        print('\n'.join(files(sys.argv[2])) or sys.exit('No story file was written'))
    else:
        t = pick(sys.argv[2] if len(sys.argv) > 2 else '')
        if t:
            print(
                f'id={t["id"]}\nkind={t["kind"]}\nhint={json.dumps(t["hint"], ensure_ascii=False)}\nexists={"true" if files(t["id"]) else "false"}'
            )
        else:
            print('id=')
