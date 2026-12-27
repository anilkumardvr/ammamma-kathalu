"""Runs the real adapter against a stand-in codex program."""

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, 'ammamma')
import chatgpt as c

FAKE = """#!/usr/bin/env python3
import os,sys,pathlib,time
h=pathlib.Path(os.environ['CODEX_HOME']); log=h/'log'; n=len(log.read_text().splitlines()) if log.exists() else 0
sys.stdin.read()
with log.open('a') as f: f.write(' '.join(sys.argv[1:])+'|'+','.join(k for k in os.environ if 'SECRET' in k)+'\\n')
mode=(h/'mode').read_text()
if mode=='limit' and n>=2: print('You have hit your usage limit',file=sys.stderr); sys.exit(1)
if mode=='flaky' and n==0: sys.exit(1)
if mode=='auth': print('401 Unauthorized',file=sys.stderr); sys.exit(1)
if mode=='plan': print('error=image generation failed: http 403 Forbidden',file=sys.stderr); sys.exit(0)
d=h/'generated_images'/'thread'; d.mkdir(parents=True,exist_ok=True); (d/f'{n}.png').write_bytes(bytes([n])*30000)
"""
STORY = dict(world='w')


class Draw(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d = Path(t.name)
        b = self.d / 'bin'
        b.mkdir()
        (b / 'codex').write_text(FAKE)
        (b / 'codex').chmod(0o755)
        for m in (
            mock.patch.object(c, 'HOME', self.d),
            mock.patch.dict(os.environ, {'PATH': f'{b}:{os.environ["PATH"]}', 'MY_SECRET': 'x'}),
        ):
            m.start()
            self.addCleanup(m.stop)

    def go(self, mode, shots=3):
        (self.d / 'mode').write_text(mode)
        for i in range(shots):
            c.draw(i, 's', STORY, 'l', self.d / 'art')

    def calls(self):
        return (self.d / 'log').read_text().splitlines()

    def test_sheet_once_then_referenced(self):
        self.go('ok')
        k = self.calls()
        self.assertEqual(len(k), 4)
        self.assertNotIn('--image', k[0])
        self.assertTrue(all('characters.png' in x for x in k[1:]))
        self.assertTrue(all(x.endswith('|') for x in k))  # no secrets passed on
        self.assertEqual((self.d / 'art/02.png').read_bytes()[0], 2)

    def test_limit_then_resume(self):
        with self.assertRaises(SystemExit) as e:
            self.go('limit')
        self.assertIn('limit', str(e.exception))
        n = len(self.calls())
        self.go('ok')
        self.assertEqual(len(self.calls()) - n, 2)

    def test_retry(self):
        self.go('flaky', 1)
        self.assertEqual(len(self.calls()), 3)

    def test_expired(self):
        with self.assertRaises(SystemExit) as e:
            self.go('auth')
        self.assertIn('sign-in', str(e.exception))

    def test_no_paid_plan(self):
        with self.assertRaises(SystemExit) as e:
            self.go('plan')
        self.assertIn('paid plan', str(e.exception))
        self.assertEqual(len(self.calls()), 1)


if __name__ == '__main__':
    unittest.main()
