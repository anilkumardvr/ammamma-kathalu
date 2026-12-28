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


if __name__ == '__main__':
    unittest.main()
