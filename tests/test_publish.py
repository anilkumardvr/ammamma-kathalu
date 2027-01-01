import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import yaml

sys.path.insert(0, 'ammamma')
import plan
import publish as p


class Stories(unittest.TestCase):
    def test_every_story_has_a_valid_caption(self):
        for f in Path('ammamma/stories').glob('*.yaml'):
            s = yaml.safe_load(f.read_text())
            n = len(s['shots'])
            if s.get('wide'):
                self.assertTrue(30 <= n <= 66 and s['teaser'] < n, f.name)
                continue
            self.assertTrue(9 <= n <= 20 if s.get('long') else n == 10, f.name)
            self.assertEqual(len(s['english']), n, f.name)
            m = dict(title=s['title'], script=[x[0] for x in s['shots']], english=s['english'])
            self.assertLessEqual(len(p.caption(m)), 2200)
            self.assertNotIn('మిగతా కథ', p.caption(m))
            self.assertIn('మిగతా కథ', p.caption({**m, 'part': [1, 2], 'label': 'x'}))
            self.assertNotIn('మిగతా కథ', p.caption({**m, 'part': [2, 2], 'label': 'x'}))

    def test_five_hashtags_a_new_trending_pair_every_day(self):
        sets = [p.hashtags(f'2026-12-{d}').split() for d in (25, 26, 27)]
        self.assertTrue(all(len(set(s)) == 5 for s in sets))
        self.assertEqual(len({tuple(s) for s in sets}), 3)
        self.assertEqual(p.caption(dict(title='t', script=['x'], english=['y'])).count('#'), 5)

    def test_release_names(self):
        self.assertEqual(p.story_of('ammamma-betaal-01-delicate-queens-123'), 'betaal-01-delicate-queens')
        self.assertFalse(p.story_of('other-1'))

    def test_plan(self):
        with tempfile.TemporaryDirectory() as d:
            a = Path(d)
            (a / 'stories').mkdir()
            (a / 'tales.yml').write_text('tales: [{id: a, kind: k, hint: h}, {id: b, kind: k, hint: h}]')
            with mock.patch.multiple(plan, A=a, STORIES=a / 'stories'):
                self.assertEqual(plan.pick()['id'], 'a')
                for n in ('a-p1', 'a-p2'):
                    (a / f'stories/{n}.yaml').write_text('')
                self.assertEqual(plan.files('a'), ['a-p1', 'a-p2'])
                self.assertEqual(plan.pick()['id'], 'b')
                (a / 'waiting.txt').write_text('a-p1\na-p2\n')
                (a / 'done.txt').write_text('a-p1\n')
                self.assertIsNone(plan.pick())
                (a / 'done.txt').write_text('a-p1\na-p2\n')
                (a / 'stories/b.yaml').write_text('')
                self.assertTrue(plan.pick()['id'].startswith('katha-2'))

    def test_a_series_rests_between_its_stories(self):
        with tempfile.TemporaryDirectory() as d:
            a = Path(d)
            (a / 'stories').mkdir()
            (a / 'tales.yml').write_text('tales: [{id: new, kind: k, hint: h}]')
            (a / 'waiting.txt').write_text('r2\nx\n')
            with mock.patch.multiple(plan, A=a, STORIES=a / 'stories', series=lambda: [{'r1', 'r2'}]):
                (a / 'done.txt').write_text('r1\n')
                self.assertEqual(plan.queue(), ['x'])
                (a / 'done.txt').write_text('r1\nx\n')
                self.assertEqual(plan.queue(), [])
                self.assertEqual(plan.pick()['id'], 'new')  # meanwhile another tale is written
                (a / 'done.txt').write_text('r1\nx\ny\nz\n')
                self.assertEqual(plan.queue(), ['r2'])


class Fake:
    """an in-memory GitHub and Instagram"""

    def __init__(self, rels, name='ammammakathaluworld', narrated=True, fail=None, closed=(), ok=True):
        self.rels = {t: b for t, b in rels}
        self.name, self.narrated, self.fail, self.closed = name, narrated, fail, closed
        self.ok = ok
        self.log = []

    def gh(self, *a):
        if a[0] == 'api':
            return json.dumps(
                [[dict(tag_name=t, body=b, created_at=str(i)) for i, (t, b) in enumerate(self.rels.items())]]
            )
        if a[:2] == ('release', 'view'):
            return json.dumps(dict(body=self.rels[a[2]]))
        if a[:2] == ('release', 'edit'):
            self.rels[a[2]] = a[-1]
        if a[:2] == ('release', 'download'):
            Path('publish/meta.json').write_text(
                json.dumps(dict(title='t', script=['x'], english=['y'], narrated=self.narrated))
            )
        if a[0] == 'issue':
            self.log.append(a[1])
        if a[:2] == ('issue', 'create'):
            return 'https://github.com/o/r/issues/7\n'
        if a[:2] == ('issue', 'view'):
            return json.dumps(dict(state='CLOSED' if a[2] in self.closed else 'OPEN'))
        return ''

    def call(self, url, data=None, headers=None, label=''):
        self.log.append(label)
        if label == self.fail:
            sys.exit('failed')
        if label == 'Account':
            return dict(data=[dict(id='1'), dict(instagram_business_account=dict(id='9', username=self.name))])
        return dict(id='77', status_code='FINISHED', permalink='https://i/x')

    def run(self, f, *a, **k):
        old = os.getcwd()
        with (
            tempfile.TemporaryDirectory() as d,
            mock.patch.dict(os.environ, dict(INSTAGRAM_TOKEN='x', GITHUB_REPOSITORY='o/r')),
            mock.patch.object(p, 'gh', self.gh),
            mock.patch.object(p, 'call', self.call),
            mock.patch.object(p, 'link', lambda *a: 'https://x'),
            mock.patch.object(p, 'approved', lambda tag: (self.ok, 'because')),
            mock.patch.object(p, 'best_video', lambda tag: 'short.mp4'),
        ):
            os.chdir(d)
            try:
                f(*a, **k)
                return True
            except SystemExit:
                return False
            finally:
                os.chdir(old)


A, B = 'ammamma-a-1', 'ammamma-b-2'


class Post(unittest.TestCase):
    def test_success(self):
        f = Fake([(A, 'n')])
        self.assertTrue(f.run(p.post, A))
        self.assertEqual(f.log, ['Account', 'Create', 'Status', 'Publish', 'Link', 'create'])
        self.assertIn(f'{p.POSTED} 77 {p.today()} {p.slot()}', f.rels[A])

    def test_instagram_gets_the_ai_label(self):
        sent = []
        f = Fake([(A, 'n')])
        call = f.call
        f.call = lambda url, data=None, headers=None, label='': (
            sent.append((label, data)) or call(url, data, headers, label)
        )
        self.assertTrue(f.run(p.post, A))
        self.assertIn(b'is_ai_generated=true', dict(sent)['Create'])

    def test_without_the_gates_yes_nothing_is_posted(self):
        f = Fake([(A, p.READY)], ok=False)
        self.assertFalse(f.run(p.post, A))
        self.assertEqual(f.log, [])
        with mock.patch.object(p, 'slot', lambda *a: 'pm'):
            self.assertTrue(f.run(p.due))
        self.assertEqual((f.log, p.state(f.rels[A])), (['create'], 'review'))

    def test_instagram_gets_the_copy_with_the_new_opening_when_it_is_good(self):
        for hard, digest, want in (
            ({}, 'ab', 'youtube.mp4'),
            ({'file': ['x']}, 'ab', 'short.mp4'),
            ({}, 'cd', 'short.mp4'),
        ):
            names = ('short.mp4', 'youtube.mp4', 'youtube-report.json')
            assets = [dict(name=n, digest=f'sha256:{digest}', url=f'https://api.github.com/x/{n}') for n in names]
            report = dict(hard=hard, video_sha256='ab')
            gh = lambda *a: json.dumps(report if 'octet-stream' in ' '.join(a) else dict(assets=assets))
            with mock.patch.object(p, 'gh', gh), mock.patch.dict(os.environ, GITHUB_REPOSITORY='o/r'):
                self.assertEqual(p.best_video(A), want)

    def test_the_report_must_belong_to_the_file(self):
        report = dict(decision='approved', score=90, video_sha256='ab', hard={})
        asset = lambda n, d=None: dict(name=n, digest=d, url=f'https://api.github.com/x/{n}')

        def gh(*a):
            if 'octet-stream' in ' '.join(a):
                return json.dumps(report)
            return json.dumps(dict(assets=[asset('short.mp4', self.digest), asset('quality-report.json')]))

        with mock.patch.object(p, 'gh', gh), mock.patch.dict(os.environ, GITHUB_REPOSITORY='o/r'):
            self.digest = 'sha256:ab'
            self.assertTrue(p.approved(A)[0])
            self.digest = 'sha256:cd'
            self.assertFalse(p.approved(A)[0])

    def test_only_a_clear_404_makes_a_video_older_than_the_gate(self):
        with mock.patch.dict(os.environ, GITHUB_REPOSITORY='o/r'):
            for code, err, want in ((1, 'gh: Not Found (HTTP 404)', True), (1, 'HTTP 502', False), (0, '', False)):
                with mock.patch.object(p.sp, 'run', lambda *a, **k: mock.Mock(returncode=code, stderr=err)):
                    self.assertEqual(p.older(A), want)

    def test_never_twice(self):
        for b in (p.STARTED, p.POSTED + ' 1'):
            f = Fake([(A, b)])
            self.assertFalse(f.run(p.post, A))
            self.assertNotIn('Create', f.log)

    def test_repost_only_when_asked(self):
        f = Fake([(A, p.POSTED + ' 1')])
        self.assertTrue(f.run(p.post, A, again=True))
        self.assertIn(' 77 ', f.rels[A])
        f = Fake([(A, p.STARTED)])
        self.assertFalse(f.run(p.post, A, again=True))
        self.assertNotIn('Create', f.log)

    def test_lost_reply_stays_marked(self):
        f = Fake([(A, p.READY)], fail='Publish')
        self.assertFalse(f.run(p.post, A))
        self.assertEqual(p.state(f.rels[A]), 'started')

    def test_try_posts_nothing(self):
        f = Fake([(A, 'n')])
        self.assertTrue(f.run(p.post, A, live=False))
        self.assertNotIn('Publish', f.log)
        self.assertEqual(f.rels[A], 'n')

    def test_refusals(self):
        for k in (dict(narrated=False), dict(name='meekutelusaworld')):
            f = Fake([(A, 'n')], **k)
            self.assertFalse(f.run(p.post, A))
            self.assertNotIn('Create', f.log)


def at(hour, minute=0, day=5):
    import datetime

    return mock.patch.object(p, 'india', lambda: datetime.datetime(2030, 1, day, hour, minute))


class Daily(unittest.TestCase):
    def setUp(self):
        self.clock = at(18, 27)
        self.clock.start()
        self.addCleanup(self.clock.stop)

    def test_two_a_day_in_the_evening(self):
        f = Fake([(f'ammamma-{x}-1', p.READY) for x in 'abcd'])
        n = lambda: f.log.count('Publish')
        for clock, want in (
            (at(1, 30), 0),
            (at(6, 57), 0),
            (at(7, 57), 0),
            (at(11), 0),
            (at(18, 10), 0),
            (at(18, 27), 1),
            (at(20, 40), 1),
            (at(20, 57), 2),
            (at(23, 50), 2),
            (at(0, 30, 6), 2),
            (at(7, 57, 6), 2),
            (at(18, 27, 6), 3),
        ):
            with clock:
                f.run(p.due, True)
                self.assertEqual(n(), want)
        self.assertNotIn('⚠️', str(f.log))

    def test_four_videos_are_kept_ready(self):
        import runpy
        import subprocess

        def needed(n):
            rels = [dict(tag_name=f'ammamma-{x}-1', body=p.READY, created_at=x) for x in 'abcde'[:n]]
            with (
                mock.patch.object(Path, 'exists', lambda f: False),
                mock.patch.object(Path, 'is_file', lambda f: False),  # no quiet day
                mock.patch.dict(os.environ, GITHUB_REPOSITORY='o/r'),
                mock.patch.object(sys, 'argv', ['publish.py', 'needed']),
                mock.patch.object(subprocess, 'run', lambda *a, **k: mock.Mock(stdout=json.dumps([rels]))),
            ):
                try:
                    runpy.run_path('ammamma/publish.py', run_name='__main__')
                    return True
                except SystemExit:
                    return False

        self.assertEqual([needed(n) for n in range(6)], [True, True, True, True, False, False])

    def test_a_story_for_a_special_day_goes_first_only_on_that_day(self):
        rels = [dict(tag_name=f'ammamma-{x}-1', body=p.READY) for x in 'abc']
        names = lambda: [p.story_of(r['tag_name']) for r in p.in_line(rels)]
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / 'ammamma').mkdir()
            (Path(d) / 'ammamma/first_posts.txt').write_text('# note\n2027-01-01 c\n')
            old = os.getcwd()
            os.chdir(d)
            try:
                with mock.patch.object(p, 'today', lambda: '2027-01-01'):
                    self.assertEqual(names(), ['c', 'a', 'b'])
                with mock.patch.object(p, 'today', lambda: '2027-01-02'):
                    self.assertEqual(names(), ['a', 'b', 'c'])
            finally:
                os.chdir(old)

    def test_ready_then_one_a_time_in_order(self):
        f = Fake([(A, 'n'), (B, 'n')])
        f.run(p.ready, A)
        f.run(p.ready, B)
        self.assertEqual(p.notice(f.rels[A]), '7')
        self.assertTrue(f.run(p.due))
        self.assertEqual((p.state(f.rels[A]), p.state(f.rels[B])), ('posted', 'ready'))
        self.assertIn('close', f.log)
        n = f.log.count('Publish')
        f.run(p.due)
        self.assertEqual(f.log.count('Publish'), n)

    def test_closing_the_notice_holds_it(self):
        f = Fake([(A, 'n')], closed=('7',))
        f.run(p.ready, A)
        f.run(p.due)
        self.assertEqual(p.state(f.rels[A]), 'held')
        self.assertNotIn('Create', f.log)

    def test_a_remake_takes_the_place_of_a_held_video(self):
        f = Fake([(A, p.READY + '\nnotice: #7'), (B, p.READY), ('ammamma-a-3', p.READY)], closed=('7',))
        f.run(p.due)
        self.assertEqual([p.state(b) for b in f.rels.values()], ['held', 'ready', 'posted'])

    def test_only_the_newest_copy_of_a_story_is_posted(self):
        f = Fake([(A, p.READY), (B, p.READY), ('ammamma-a-3', p.READY), ('ammamma-a-4', p.READY)])
        f.run(p.due)
        self.assertEqual([p.state(b) for b in f.rels.values()], ['held', 'ready', 'held', 'posted'])

    def test_empty_line_reported_once(self):
        f = Fake([(A, 'n')])
        f.run(p.due)
        self.assertEqual(f.log, [])
        f.run(p.due, True)
        self.assertEqual(f.log, ['create'])


if __name__ == '__main__':
    unittest.main()
