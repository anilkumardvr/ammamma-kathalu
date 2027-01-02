import base64
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, 'ammamma')
import numpy as np
import providers as p


def mp3(sec=2):
    return subprocess.check_output(
        ['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', f'sine=300:d={sec}', '-f', 'mp3', 'pipe:1']
    )


class Audio(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.calls = []
        for m in (
            mock.patch.object(p, 'CACHE', Path(t.name) / 'c'),
            mock.patch.object(p.audio, 'hear', return_value=None),
            mock.patch.dict(os.environ, dict(ELEVENLABS_API_KEY='k', AMMAMMA_VOICE_ID='v')),
        ):
            m.start()
            self.addCleanup(m.stop)

    def reply(self, line, drop=0):
        n = len(line) - drop

        def post(url, h, body, label, attempts=1):
            self.calls.append(url)
            return json.dumps(
                dict(
                    audio_base64=base64.b64encode(mp3()).decode(),
                    alignment=dict(
                        characters=list(line)[:n],
                        character_start_times_seconds=[i * 0.1 for i in range(n)],
                        character_end_times_seconds=[i * 0.1 + 0.1 for i in range(n)],
                    ),
                )
            ).encode()

        return mock.patch.object(p, 'post', post)

    def test_words_and_cache(self):
        line = 'పిల్లలూ, ఒక కాకి'
        with self.reply(line):
            x, w = p.narrate(line)
            p.narrate(line)
        self.assertEqual(len(w), 3)
        self.assertEqual(len(self.calls), 1)
        self.assertTrue(all(0 <= a <= b <= len(x) / p.SR for a, b in w))

    def test_bad_timing_falls_back(self):
        with self.reply('ఒక కాకి', drop=5):
            self.assertIsNone(p.narrate('ఒక కాకి')[1])
        self.assertIsNone(p.words(None))

    def test_voice_directions_are_not_captions(self):
        line = '[low mysterious voice] ఒక కాకి [laughs]'
        self.assertEqual(p.plain(line), 'ఒక కాకి')
        t = [[i, i + 1] for i in range(6)]
        self.assertEqual(p.spoken(line, t), [[3, 4], [4, 5]])
        self.assertEqual(p.spoken(line, t[:2]), t[:2])
        self.assertIsNone(p.spoken(line, t[:4]))

    def test_characters_speak_in_their_own_voices(self):
        line = 'రాజు అన్నాడు: {betaal} [laughing] ఒక కాకి {ammamma} అని.'
        cast = dict(betaal=dict(id='b', pitch=1.1, tempo=0.94, echo=True))
        self.assertEqual(p.plain(line), 'రాజు అన్నాడు: ఒక కాకి అని.')
        self.assertEqual([w for w, _ in p.turns(line)], ['ammamma', 'betaal', 'ammamma'])

        def post(url, h, body, label, attempts=1):
            self.calls.append(url.split('/')[5])
            s = body['text']
            return json.dumps(
                dict(
                    audio_base64=base64.b64encode(mp3()).decode(),
                    alignment=dict(
                        characters=list(s),
                        character_start_times_seconds=[i * 0.05 for i in range(len(s))],
                        character_end_times_seconds=[i * 0.05 + 0.05 for i in range(len(s))],
                    ),
                )
            ).encode()

        with mock.patch.object(p, 'post', post):
            x, w = p.dialogue(line, cast)
        self.assertEqual(self.calls, ['v', 'b', 'v'])
        self.assertEqual(len(w), 5)
        self.assertTrue(all(a[0] < b[0] for a, b in zip(w, w[1:])))
        self.assertLess(w[-1][1], len(x) / p.SR + 0.01)

    def test_a_line_that_lost_words_is_spoken_again(self):
        got = []

        def speak(line, cast=None, seed=0):
            got.append(seed)
            return np.ones(p.SR * (1 if seed == 0 else 4)), None

        with mock.patch.object(p, 'speak', speak):
            x, _ = p.narrate('అ' * 60, dict(id='b'))
        self.assertEqual(got, [0, 1])
        self.assertEqual(len(x), p.SR * 4)

    def test_a_quicker_opening_keeps_its_word_timing(self):
        x, w = p.faster(np.sin(np.arange(p.SR * 4) * 0.05), [[0, 2], [2, 4]], 1.25)
        self.assertAlmostEqual(len(x) / p.SR, 3.2, 1)
        self.assertEqual(w, [[0, 1.6], [1.6, 3.2]])

    def test_without_its_music_there_is_no_video(self):
        def no(*a, **k):
            raise SystemExit('Music: HTTP 402')

        with mock.patch.object(p, 'post', no):
            with self.assertRaises(SystemExit):
                p.music('x')


class SpokenTwice(unittest.TestCase):
    def test_words_heard_twice(self):
        self.assertEqual(p.audio.doubled('ఎలా తెలుసుకుందామా సుకుందామా?', 'ఎలా తెలుసుకుందామా?'), ['సుకుందామా'])
        self.assertEqual(p.audio.doubled('ఎలా తెలుసుకుందామా', 'ఎలా తెలుసుకుందామా?'), [])
        self.assertEqual(p.audio.doubled('టక్ టక్ అని చప్పుడు', 'టక్, టక్ అని చప్పుడు!'), [])

    def test_the_sound_of_a_repeated_word(self):
        import numpy as np

        r, sr = np.random.default_rng(1), 16000
        word = lambda: np.concatenate(
            [np.sin(2 * np.pi * r.uniform(200, 3000) * np.arange(1600) / sr) for _ in range(5)]
        )
        a, b, c, d = (word() * 0.3 for _ in range(4))
        self.assertGreater(p.audio.echo(np.concatenate([a, b, b, c]), sr), 0.9)
        self.assertLess(p.audio.echo(np.concatenate([a, b, c, d]), sr), 0.9)


class SpeakAgain(unittest.TestCase):
    def test_only_new_lines_are_counted(self):
        with (
            tempfile.TemporaryDirectory() as t,
            mock.patch.object(p, 'CACHE', Path(t)),
            mock.patch.dict(os.environ, dict(AMMAMMA_VOICE_ID='v', ELEVENLABS_API_KEY='k')),
            mock.patch.object(p, 'post', return_value=b'x'),
        ):
            line, voices = 'ఒకటి {man} రెండు', dict(man=dict(id='m'))
            self.assertEqual(p.unrecorded(line, voices), len('ఒకటి') + len('రెండు'))
            p.eleven(*p.request('ఒకటి'), 'Narration')
            self.assertEqual(p.unrecorded(line, voices), len('రెండు'))

    def test_a_line_with_a_word_twice_is_spoken_once_more(self):
        x = np.ones(p.SR * 3, 'f4') * 0.1
        with (
            tempfile.TemporaryDirectory() as t,
            mock.patch.object(p, 'CACHE', Path(t)),
            mock.patch.object(p, 'LISTEN_ALL', True),
            mock.patch.dict(os.environ, dict(AMMAMMA_VOICE_ID='v')),
            mock.patch.object(p, 'speak', return_value=(x, None)) as spoke,
            mock.patch.object(p.audio, 'hear', side_effect=['ఎలా తెలుసుకుందామా సుకుందామా', 'ఎలా తెలుసుకుందామా']),
        ):
            p.narrate('ఎలా తెలుసుకుందామా?')
            p.narrate('ఎలా తెలుసుకుందామా?')  # heard before: nothing is paid again
        self.assertEqual([c.args[2] for c in spoke.call_args_list], [0, 1, 0, 1])


if __name__ == '__main__':
    unittest.main()
