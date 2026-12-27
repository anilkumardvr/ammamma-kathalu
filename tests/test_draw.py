"""draw.py with a stand-in codex that takes time and answers in its own session folder."""

import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, 'ammamma')
import chatgpt as c
import draw

FAKE = """#!/usr/bin/env python3
import os,sys,pathlib,time,uuid,re
h=pathlib.Path(os.environ['CODEX_HOME']); t=sys.stdin.read(); m=re.search(r'Scene: SCENE(\\d+)',t); k=int(m[1]) if m else 0; s=str(uuid.uuid4())
mode=(h/'mode').read_text(); time.sleep(.3+.05*(k%3))
if mode=='limit' and k>4: print('usage limit',file=sys.stderr); sys.exit(1)
print('session id: '+(s if mode!='unnamed' else 'x'),file=sys.stderr)
d=h/'generated_images'/s; d.mkdir(parents=True); (d/'ig.png').write_bytes(bytes([k])*30000)
"""


class Together(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        d = self.d = Path(t.name).resolve()
        old = os.getcwd()
        os.chdir(d)
        self.addCleanup(os.chdir, old)
        Path('bin').mkdir()
        Path('bin/codex').write_text(FAKE)
        Path('bin/codex').chmod(0o755)
        Path('ammamma/stories').mkdir(parents=True)
        Path('ammamma/brand.yaml').write_text('look: l\n')
        Path('ammamma/stories/x.yaml').write_text(
            'world: w\ncover: SCENE13\nshots:\n' + ''.join(f'- [a, SCENE{i}, glow]\n' for i in range(1, 13))
        )
        for m in (
            mock.patch.object(c, 'HOME', d),
            mock.patch.object(c, 'TOGETHER', False),
            mock.patch.dict(os.environ, PATH=f'{d}/bin:{os.environ["PATH"]}'),
        ):
            m.start()
            self.addCleanup(m.stop)

    def go(self, mode, **k):
        (self.d / 'mode').write_text(mode)
        return draw.run('x', **k)

    def right(self):
        return [(self.d / f'ak-art/x/{i:02}.png').read_bytes()[0] for i in range(1, 14)] == list(range(1, 14))

    def test_every_picture_goes_to_its_own_shot(self):
        self.assertTrue(self.go('ok'))
        self.assertTrue(self.right())

    def test_several_at_once_is_faster(self):
        t = time.monotonic()
        self.go('ok')
        self.assertLess(time.monotonic() - t, 13 * 0.35)

    def test_without_session_names_one_after_the_other(self):
        self.assertTrue(self.go('unnamed'))
        self.assertTrue(self.right())

    def test_limit_keeps_what_is_drawn(self):
        with self.assertRaises(SystemExit):
            self.go('limit')
        self.assertTrue((self.d / 'ak-art/x/02.png').is_file())
        c.TOGETHER = False
        self.assertTrue(self.go('ok'))
        self.assertTrue(self.right())

    def test_time_is_up_then_goes_on(self):
        self.assertFalse(self.go('ok', seconds=0.5))
        c.TOGETHER = False
        self.assertTrue(self.go('ok'))
        self.assertTrue(self.right())


if __name__ == '__main__':
    unittest.main()
