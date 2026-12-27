import os
import subprocess as sp
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, 'ammamma')
os.environ['STORY'] = 'betaal-01-delicate-queens'
import make as m


class Clips(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.a = Path(t.name)
        p = mock.patch.object(m, 'A', self.a)
        p.start()
        self.addCleanup(p.stop)

    def make(self, name, sec=2):
        f = self.a / 'clips' / name
        f.parent.mkdir(parents=True, exist_ok=True)
        sp.run(
            [
                'ffmpeg',
                '-v',
                'error',
                '-y',
                '-f',
                'lavfi',
                '-i',
                f'testsrc=s=72x128:r=24:d={sec}',
                '-pix_fmt',
                'yuv420p',
                str(f),
            ],
            check=True,
        )
        return f

    def test_no_clip_keeps_the_picture(self):
        self.assertTrue(all(m.clip(i) is None for i in range(10)))

    def test_ending_is_the_last_shot_only(self):
        f = self.make('betaal-ending.mp4')
        self.assertEqual([m.clip(i) for i in range(10)], [None] * 9 + [f])
        with mock.patch.object(m, 'STORY', 'crow'):
            self.assertIsNone(m.clip(9))
        with mock.patch.object(m, 'PART', [1, 2]):
            self.assertIsNone(m.clip(9))
        with mock.patch.object(m, 'PART', [2, 2]):
            self.assertEqual(m.clip(9), f)

    def test_opening_is_the_first_shot_of_every_part(self):
        f = self.make('ammamma-opening.mp4')
        self.assertEqual([m.clip(i) for i in range(10)], [f] + [None] * 9)
        with mock.patch.object(m, 'STORY', 'crow'):
            self.assertIsNone(m.clip(0))
        with mock.patch.object(m, 'PART', [2, 3]):
            self.assertEqual(m.clip(0), f)

    def test_story_clip_wins(self):
        self.make('betaal-ending.mp4')
        own = self.make(m.STORY + '/10.mp4')
        self.assertEqual(m.clip(9), own)

    def test_talking_opening_only_for_her_own_words_and_when_switched_on(self):
        f = self.a / 'talking/opening.mp4'
        f.parent.mkdir()
        f.write_bytes(b'x')
        own = [[m.OPENING, '', 'glow']] + [['x', '', 'glow']] * 9
        with mock.patch.object(m, 'LONG', True), mock.patch.object(m, 'shots', own):
            with mock.patch.dict(os.environ, {'TALKING': 'off'}):
                self.assertIsNone(m.clip(0))
            with mock.patch.dict(os.environ, {'TALKING': 'on'}):
                self.assertEqual([m.clip(i) for i in range(3)], [f, None, None])
        with mock.patch.object(m, 'LONG', True), mock.patch.dict(os.environ, {'TALKING': 'on'}):
            self.assertIsNone(m.clip(0))

    def test_talking_clip_keeps_its_speed(self):
        self.assertIn('setpts=PTS*1.0000', ' '.join(m.clip_frames(self.make('../talking/x.mp4'), 63)))

    def test_exact_length(self):
        f = self.make('x.mp4')
        for n in (36, 60, 95):
            self.assertEqual(len(sp.check_output(m.clip_frames(f, n))), n * 1080 * 1920 * 3)


if __name__ == '__main__':
    unittest.main()
