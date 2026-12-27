import json
import os
import subprocess as sp
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, 'ammamma')
import flow as f

S = 'betaal-x'
STORY = (
    'title: t\nflow: {shot: 4, motion: "The queen shakes her head slowly."}\nshots: ['
    + ','.join(f'["line {i}", s, glow]' for i in range(1, 11))
    + ']\n'
)


class Flow(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d = Path(t.name)
        old = os.getcwd()
        os.chdir(self.d)
        self.addCleanup(os.chdir, old)
        (self.d / 'ammamma/stories').mkdir(parents=True)
        (self.d / f'ammamma/stories/{S}.yaml').write_text(STORY)
        self.assets = None
        self.files = {}
        self.log = []
        for m in (
            mock.patch.object(f.publish, 'gh', self.gh),
            mock.patch.dict(os.environ, dict(GITHUB_REPOSITORY='o/r')),
        ):
            m.start()
            self.addCleanup(m.stop)

    def gh(self, *a):
        self.log.append(a)
        if a[:2] == ('release', 'view'):
            if self.assets is None:
                raise sp.CalledProcessError(1, 'gh')
            return json.dumps(dict(assets=[dict(name=n) for n in self.assets]))
        if a[:2] == ('release', 'download'):
            (Path('flow-in') / a[-1]).write_bytes(self.files[a[-1]])
        if a[:2] == ('issue', 'create'):
            return 'https://x/issues/7'
        return ''

    def video(self, size, sec=3):
        sp.run(
            [
                'ffmpeg',
                '-v',
                'error',
                '-y',
                '-f',
                'lavfi',
                '-i',
                f'testsrc=s={size}:r=24:d={sec}',
                '-pix_fmt',
                'yuv420p',
                'v.mp4',
            ],
            check=True,
        )
        return Path('v.mp4').read_bytes()

    def test_todo(self):
        self.assertEqual(f.todo(), '')
        Path('ammamma/waiting.txt').write_text(f'old\n{S}\n')
        Path('ammamma/done.txt').write_text('old\n')
        self.assertEqual(f.todo(), S)
        self.assets = ['flow-picture.png']
        self.assertEqual(f.todo(), '')

    def test_offer(self):
        w = Path('ak-work') / S
        w.mkdir(parents=True)
        (w / '3.rgb').write_bytes(bytes(1080 * 1920 * 3))
        f.offer(S)
        made = next(a for a in self.log if a[:2] == ('release', 'create'))
        self.assertEqual(made[2], 'flow-' + S)
        self.assertTrue(Path(made[3]).stat().st_size)
        self.assertIn('The queen shakes her head slowly. Slow smooth', made[-1])
        self.assertIn('line 4', made[-1])
        self.assertTrue(any(a[:2] == ('issue', 'create') for a in self.log))
        self.assertIsNone(f.publish.story_of(made[2]))  # never mistaken for a finished video

    def test_fetch(self):
        out = Path(f'ammamma/clips/{S}/04.mp4')
        self.assertFalse(f.fetch(S))
        self.assets = ['flow-picture.png']
        self.assertFalse(f.fetch(S))
        self.assets = ['Queen_1.mp4']
        self.files['Queen_1.mp4'] = self.video('640x360')
        self.assertFalse(f.fetch(S))
        self.files['Queen_1.mp4'] = b'junk'
        self.assertFalse(f.fetch(S))
        self.assertFalse(out.exists())
        self.assets.append('Queen 2.MP4')
        self.files['Queen 2.MP4'] = self.video('720x1280')
        self.assertTrue(f.fetch(S))
        self.assertTrue(f.usable(out))

    def test_default_shot(self):
        Path(f'ammamma/stories/{S}.yaml').write_text(
            STORY.replace('flow: {shot: 4, motion: "The queen shakes her head slowly."}\n', '')
        )
        self.assertEqual(f.plan(S)[0], 5)


if __name__ == '__main__':
    unittest.main()
