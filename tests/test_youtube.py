import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, 'ammamma')
import youtube as y
import yt_api

DAY = '2030-01-05'


def rel(i, when, extra=''):
    return dict(tag_name=f'ammamma-s{i}-{i}', body=f'x\n\ninstagram: posted 9 {when}{extra}')


class Fake:
    def __init__(self, *a):
        pass

    def channel(self):
        return 'A'

    def upload(self, f, title, text, tags, kids, pause=0):
        T.ups.append((title, kids))
        if T.up_error:
            raise T.up_error
        return 'V'

    def finish(self, video, cover, names, kids, privacy='public', pause=0):
        if T.end_error:
            raise T.end_error
        T.ends.append((video, bool(names), privacy))
        return T.missing


class T:
    pass


def failed(code):
    e = yt_api.Failed('no')
    e.code = code
    return e


class YouTube(unittest.TestCase):
    def setUp(self):
        T.ups, T.ends, T.up_error, T.end_error, T.missing = [], [], None, None, []
        self.told, self.held = [], ()
        self.rels = [rel(1, '2030-01-03 pm'), rel(2, f'{DAY} am'), rel(3, f'{DAY} pm')]

        def mark(tag, line):
            r = next(r for r in self.rels if r['tag_name'] == tag)
            r['body'] = re.sub(r'\n*^youtube: .*$', '', r['body'], flags=re.M) + (f'\n\n{line}' if line else '')

        for m in (
            mock.patch.object(y, 'mark', mark),
            mock.patch.object(y, 'files', lambda t: (t, 'text', y.WORDS, True)),
            mock.patch.object(yt_api, 'YouTube', Fake),
            mock.patch.object(y.ig, 'releases', lambda: self.rels),
            mock.patch.object(y.ig, 'today', lambda: DAY),
            mock.patch.object(y.ig, 'approved', lambda tag: (tag not in self.held, 'because')),
            mock.patch.object(y.ig, 'tell', lambda *a: self.told.append(a) or 5),
            mock.patch.object(y.ig, 'gh', lambda *a: ''),
            mock.patch.dict(os.environ, GITHUB_REPOSITORY='o/r', YOUTUBE_SIGNIN='{}'),
        ):
            m.start()
            self.addCleanup(m.stop)

    def test_morning_and_evening_go_out_once_made_for_kids(self):
        y.main('post', 0)
        y.main('post', 0)
        self.assertEqual(T.ups, [('ammamma-s2-2', True), ('ammamma-s3-3', True)])
        self.assertEqual(len(self.told), 2)
        self.assertIn('youtube: posted https://youtube.com/shorts/V', self.rels[2]['body'])

    def test_a_held_video_is_not_uploaded(self):
        self.held = ('ammamma-s2-2',)
        y.main('post', 0)
        self.assertEqual(T.ups, [('ammamma-s3-3', True)])

    def test_stories_from_before_are_left_alone(self):
        self.rels = [rel(1, '2026-12-25 pm')]
        with mock.patch.object(y.ig, 'today', lambda: '2026-12-26'):
            y.main('post', 0)
        self.assertEqual(T.ups, [])

    def test_refused_is_tried_again_but_unclear_is_not(self):
        T.up_error = failed(400)
        with self.assertRaises(yt_api.Failed):
            y.main('post', 0)
        self.assertEqual(len(y.due(self.rels, DAY)), 2)
        T.up_error = failed(503)
        with self.assertRaises(yt_api.Failed):
            y.main('post', 0)
        self.assertEqual(y.due(self.rels, DAY), ['ammamma-s3-3'])

    def test_an_uploaded_story_is_only_made_public_the_next_time(self):
        self.rels.pop()
        T.end_error = failed(500)
        with self.assertRaises(yt_api.Failed):
            y.main('post', 0)
        T.end_error = None
        y.main('post', 0)
        self.assertEqual(len(T.ups), 1)
        self.assertEqual(T.ends, [('V', False, 'public')])

    def test_a_missing_thumbnail_is_told(self):
        T.missing = ['thumbnail (x)']
        y.main('post', 0)
        self.assertIn('thumbnail', self.told[0][1])

    def test_title_fits(self):
        t, d = y.details(dict(title='అ' * 90, caption=['a', 'b']))
        self.assertEqual(len(t), 100)
        self.assertLess(len(d.encode()), 4900)

    def test_the_description_is_about_this_story(self):
        d = y.details(dict(title='a', caption=['a', 'b'], moral='Share.', kind='original', source='Original story'))[1]
        self.assertIn('teaches: Share.', d)
        self.assertIn('An original story', d)
        self.assertIn('made with AI', d)
        self.assertNotIn('Viral', d)
        d = y.details(dict(title='a', caption=['a', 'b'], kind='traditional', source='Traditional Indian folk tale'))[1]
        self.assertIn('An old Indian folk tale', d)


class Audience(unittest.TestCase):
    def test_the_shared_video_of_a_story_for_everyone_is_not_made_for_kids(self):
        for neutral, audience, kids in ((True, 'everyone', False), (True, None, True), (False, 'everyone', True)):
            with tempfile.TemporaryDirectory() as d:
                meta = dict(title='t', caption=['a', 'b'], audience=audience, neutral=neutral)
                gh = lambda *a: (Path(d) / 'meta.json').write_text(json.dumps(meta))
                with (
                    mock.patch.object(y, 'OUT', Path(d)),
                    mock.patch.object(y.ig, 'gh', gh),
                    mock.patch.object(y.ig, 'own_copy', lambda *a: False),
                    mock.patch.dict(os.environ, GITHUB_REPOSITORY='a/b'),
                ):
                    self.assertEqual(y.files('tag')[3], kids)

    def test_only_the_good_own_copy_of_a_story_for_everyone_is_not_made_for_kids(self):
        good = dict(hard=dict(file=[]), video_sha256='abc', decision='approved')
        for report, audience, digest, want in (
            (good, 'everyone', 'abc', (False, 'own')),
            (good, None, 'abc', (True, 'own')),
            (good, 'everyone', 'other', (True, 'shared')),
            (good | dict(hard=dict(file=['blurred'])), 'everyone', 'abc', (True, 'shared')),
            (None, 'everyone', 'abc', (True, 'shared')),
        ):
            with tempfile.TemporaryDirectory() as d:
                out = Path(d)

                def gh(*a):
                    if a[0] == 'api':
                        return json.dumps(dict(assets=[dict(name='youtube.mp4', digest='sha256:' + digest)]))
                    meta = dict(title='t', caption=['a', 'b'], audience=audience)
                    (out / 'meta.json').write_text(json.dumps(meta))
                    (out / 'short.mp4').write_text('shared')
                    if report:
                        (out / 'youtube.mp4').write_text('own')
                        (out / 'youtube-report.json').write_text(json.dumps(report))

                with (
                    mock.patch.object(y, 'OUT', out),
                    mock.patch.object(y.ig, 'gh', gh),
                    mock.patch.dict(os.environ, GITHUB_REPOSITORY='a/b'),
                ):
                    title, text, words, kids = y.files('tag')
                self.assertEqual((kids, (out / 'short.mp4').read_text()), want)
                self.assertEqual('Kids' in title, kids)
                self.assertEqual(any('kids' in w for w in words), kids)


if __name__ == '__main__':
    unittest.main()
