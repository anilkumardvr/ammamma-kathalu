import json
import os
import subprocess as sp
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, 'ammamma')
import studio as s

ROOT = Path.cwd()


class Studio(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        os.chdir(t.name)
        self.addCleanup(os.chdir, ROOT)
        Path('ammamma/stories').mkdir(parents=True)
        Path('ammamma/stories/x.yaml').write_text('cover: c\nshots: [[a,A,glow],[b,same,glow],[c,C,glow]]\n')
        self.store, self.log, self.end = {}, [], 'success'
        m = mock.patch.object(s, 'gh', self.gh)
        m.start()
        self.addCleanup(m.stop)
        m = mock.patch.dict(os.environ, GITHUB_REPOSITORY='o/r', MAIN='o/r', GITHUB_RUN_ID='9')
        m.start()
        self.addCleanup(m.stop)

    def draw(self):
        for n in s.files('x'):
            f = s.ART / 'x' / n
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(n)

    def gh(self, *a):
        self.log.append(a)
        if a[:2] == ('release', 'upload'):
            self.store[Path(a[3]).name] = Path(a[3]).read_bytes()
        if a[:2] == ('release', 'download'):
            n = a[a.index('-p') + 1]
            if n not in self.store:
                raise sp.CalledProcessError(1, 'gh')
            Path('art-in').mkdir(exist_ok=True)
            Path('art-in', n).write_bytes(self.store[n])
        if a[0] == 'api' and 'POST' in a and self.end == 'success':
            self.draw()
            s.deliver('x', 'k')
            [f.unlink() for f in (s.ART / 'x').iterdir()]
        if a[0] == 'api' and 'runs?' in a[1]:
            return json.dumps(
                {'workflow_runs': [dict(display_title='x 9-1', status='completed', conclusion=self.end, html_url='u')]}
            )
        return ''

    def test_same_scenes_need_no_picture(self):
        self.assertEqual(s.files('x'), ['characters.png', '01.png', '03.png', '04.png'])

    def test_drawn_once_then_reused(self):
        s.get('x', 'k', 0)
        self.assertTrue(s.complete('x'))
        s.get('x', 'k', 0)
        [f.unlink() for f in (s.ART / 'x').iterdir()]
        s.get('x', 'k', 0)
        self.assertEqual(sum('POST' in a for a in self.log), 1)

    def test_changed_scenes_are_drawn_again(self):
        self.store['old.tar'] = b''
        s.get('x', 'k', 0)
        self.assertEqual(sum('POST' in a for a in self.log), 1)

    def test_a_failed_studio_stops_the_video(self):
        self.end = 'failure'
        with self.assertRaises(SystemExit):
            s.get('x', 'k', 0)


if __name__ == '__main__':
    unittest.main()
