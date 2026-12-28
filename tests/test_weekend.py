import hashlib
import json
import os
import subprocess as sp
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, 'ammamma')
import weekend as w
import yaml

ROOT = Path.cwd()


class Week(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        os.chdir(t.name)
        self.addCleanup(os.chdir, ROOT)
        w.STORIES.mkdir(parents=True)
        w.OUT.mkdir()
        self.at('2030-01-04T04:00:00Z')
        self.log = []  # a Friday
        for m in (
            mock.patch.object(w, 'now', lambda: self.t),
            mock.patch.object(w, 'gh', lambda *a: self.log.append(a) or 'x/1'),
            mock.patch.dict(os.environ, {'GITHUB_REPOSITORY': 'o/r'}),
        ):
            m.start()
            self.addCleanup(m.stop)

    def at(self, s):
        self.t = w.when(s)

    def test_waits_for_the_first_approved_story_then_two_a_weekend(self):
        self.assertEqual(w.step(), ('weekend-2030-01-05', 'none'))
        (w.STORIES / 'weekend-2029-12-30.yaml').write_text('x')
        self.assertEqual(w.step(), ('weekend-2029-12-30', 'make'))
        w.save('weekend-2029-12-30', 't', 'V', 'booked', '2030-01-05T11:30:00Z')
        self.assertEqual(w.step(), ('weekend-2030-01-06', 'write'))
        w.save('weekend-2030-01-06', 't', 'V', 'booked', '2030-01-06T11:30:00Z')
        self.assertEqual(w.step()[1], 'none')
        self.at('2030-01-10T15:30:00Z')
        self.assertEqual(w.step(), ('weekend-2030-01-12', 'write'))

    def test_a_held_story_waits_and_the_next_one_goes_on(self):
        s, line = 'weekend-2029-12-30', lambda n, **k: (Path('history') / f'{n}.jsonl').write_text(json.dumps(k) + '\n')
        f = w.STORIES / f'{s}.yaml'
        f.write_text('topic: a\nshots: []\n')
        Path('history').mkdir()
        self.assertFalse(w.refused(s))
        line('manual_review', story=s, at='2030-01-01T00:00:00Z', file=hashlib.sha256(f.read_bytes()).hexdigest())
        self.assertTrue(w.refused(s))
        self.assertEqual(w.step(), ('weekend-2030-01-05', 'write'))
        line('approvals', story=s, at='2030-01-02T00:00:00Z')
        self.assertFalse(w.refused(s))
        line('approvals', story=s, at='2029-01-02T00:00:00Z')
        f.write_text('topic: a, corrected\nshots: []\n')
        self.assertFalse(w.refused(s))

    def test_upload_is_booked_for_sunday_made_for_kids_then_live(self):
        s = 'weekend-2030-01-06'
        self.at('2030-01-05T16:00:00Z')
        (w.OUT / 'meta.json').write_text(
            json.dumps(dict(story=s, wide=True, narrated=True, title='కథ', caption=['a', 'b']))
        )
        api = mock.Mock()
        api.upload.return_value = 'V'
        api.finish.side_effect = OSError
        with mock.patch.object(w, 'channel', lambda: api):
            with self.assertRaises(OSError):
                w.post(s, 0)
            self.assertEqual(w.step(), (s, 'make'))
            api.finish.side_effect = None
            api.finish.return_value = []
            w.post(s, 0)
            self.assertEqual(
                (api.upload.call_count, api.upload.call_args.args[4], api.finish.call_args.kwargs['at']),
                (1, True, '2030-01-06T11:30:00Z'),
            )
            self.assertNotIn('#Shorts', api.upload.call_args.args[2])
            with self.assertRaises(SystemExit):
                w.post(s, 0)
            api.state.return_value = 'public'
            self.at('2030-01-06T12:41:00Z')
            w.live()
            w.live()
        self.assertEqual(w.rows()[0][3], 'live')
        self.assertEqual(sum('Posted' in ' '.join(a) for a in self.log), 1)


class Retime(Week):
    def test_a_booked_story_moves_to_the_new_hour(self):
        w.save('weekend-2030-01-06', 't', 'V', 'booked', '2030-01-06T05:30:00Z')
        api = mock.Mock()
        api.state.return_value = 'private'
        with mock.patch.object(w, 'channel', lambda: api):
            w.retime()
            w.retime()
        api.show.assert_called_once_with('V', kids=True, at='2030-01-06T11:30:00Z')
        self.assertEqual(w.rows()[0][4], '2030-01-06T11:30:00Z')


class Move(Week):
    def test_a_booked_story_moves_to_another_free_day_only(self):
        w.save('weekend-2030-01-06', 't', 'V', 'booked', '2030-01-06T11:30:00Z')
        w.save('weekend-2030-01-12', 't', 'W', 'booked', '2030-01-12T11:30:00Z')
        api = mock.Mock()
        api.state.return_value = 'private'
        with mock.patch.object(w, 'channel', lambda: api):
            for day in ('2030-01-12', '2030-01-14'):
                with self.assertRaises(SystemExit):
                    w.move('weekend-2030-01-06', day)
            w.move('weekend-2030-01-06', '2030-01-13')
        api.show.assert_called_once_with('V', kids=True, at='2030-01-13T11:30:00Z')


class Again(Week):
    def test_the_new_video_takes_the_time_of_the_old_one_and_a_failed_upload_changes_nothing(self):
        s, at = 'weekend-2030-01-06', '2030-01-06T11:30:00Z'
        self.at('2030-01-02T10:00:00Z')
        w.save(s, 't', 'OLD', 'booked', at)
        (w.OUT / 'meta.json').write_text(json.dumps(dict(story=s, wide=True, narrated=True, title='కథ')))
        api = mock.Mock()
        api.upload.side_effect = OSError
        with mock.patch.object(w, 'channel', lambda: api):
            with self.assertRaises(OSError):
                w.again(s)
            api.show.assert_not_called()
            self.assertEqual(w.rows()[0][2:], ['OLD', 'booked', at])
            api.upload.side_effect, api.upload.return_value, api.finish.return_value = None, 'NEW', []
            w.again(s)
        api.show.assert_called_once_with('OLD', 'private', True)
        self.assertEqual(api.finish.call_args.kwargs['at'], at)
        self.assertEqual(w.rows()[0][2:], ['NEW', 'booked', at])


class Audience(Week):
    def test_only_a_story_for_everyone_is_not_made_for_kids(self):
        w.STORIES.mkdir(parents=True, exist_ok=True)
        (w.STORIES / 'weekend-2030-01-05.yaml').write_text('audience: everyone\n')
        (w.STORIES / 'weekend-2030-01-06.yaml').write_text('long: true\n')
        self.assertFalse(w.kids('weekend-2030-01-05'))
        self.assertTrue(w.kids('weekend-2030-01-06'))
        self.assertTrue(w.kids('weekend-2030-01-12'))
        self.assertFalse(w.youtube.for_kids({'audience': 'everyone'}))
        self.assertTrue(w.youtube.for_kids({}))
        self.assertFalse([x for x in w.WORDS if 'kids' in x or 'పిల్లల' in x])


class Render(unittest.TestCase):
    def test_a_small_widescreen_story(self):
        s = yaml.safe_load(Path('ammamma/stories/betaal-07-the-greedy-cook.yaml').read_text())
        s.update(wide=True, thumb='రాత్రి ఏడ్చే చెట్టు', title='వెడల్పు కథ')
        x = s['shots']
        s['shots'] = (x + [['ఇది ఇంకో చిన్న వరుస మాత్రమే.', y[1], 'mist'] for y in x])[:36]
        s['shots'][5][1] = 'same'
        f = Path('ammamma/stories/zz-wide-test.yaml')
        f.write_text(yaml.safe_dump(s, allow_unicode=True))
        self.addCleanup(f.unlink)
        code = "import sys;sys.path.insert(0,'ammamma');import make as m,pathlib\nfor i in list(range(4))+['cover']: m.ff('-f','lavfi','-i','color=teal:s=1920x1080','-frames:v','1','-pix_fmt','rgb24','-f','rawvideo',m.WORK/f'{i}.rgb')\nm.shots[:]=m.shots[:4]; m.N=4; m.render(True); m.cover()"
        r = sp.run(
            [sys.executable, '-c', code], env={**os.environ, 'STORY': 'zz-wide-test'}, capture_output=True, text=True
        )
        self.assertIn('Verified 1920x1080', r.stdout, r.stderr)
        self.assertIn(
            '1280x720',
            sp.run(
                [
                    'ffprobe',
                    '-v',
                    'error',
                    '-show_entries',
                    'stream=width,height',
                    '-of',
                    'csv=p=0:s=x',
                    'out/cover.jpg',
                ],
                capture_output=True,
                text=True,
            ).stdout,
        )


class Reel(unittest.TestCase):
    def test_the_half_ends_with_the_line_that_sends_people_to_youtube(self):
        code = "import sys;sys.path.insert(0,'ammamma');import make as m;print(m.N,m.story['teaser'],m.CTA==m.brand['reel'],m.OUT,m.PH)"
        r = sp.run(
            [sys.executable, '-c', code],
            env={**os.environ, 'STORY': 'weekend-2026-12-27', 'REEL': '1'},
            capture_output=True,
            text=True,
        )
        self.assertEqual(r.stdout.split(), ['25', '25', 'True', 'reel', '1920'], r.stderr)


if __name__ == '__main__':
    unittest.main()
