import os
import subprocess
import sys
import unittest


class Length(unittest.TestCase):
    def test_pauses_keep_the_length_and_the_pace_of_the_voice(self):
        """only at her normal pace do Ammamma's talking clips fit her lips"""
        code = (
            'import sys; sys.path.insert(0, "ammamma"); import make as m\n'
            'for speech in range(148, 169, 2):\n'
            '    n, quick = 21, 3\n'
            '    g = m.pause(speech, n, quick)\n'
            '    total = speech + 0.42 + quick * min(g, 0.32) + (n - quick) * g\n'
            '    assert 0.2 <= g <= 0.75 and 157 < total <= m.LONGEST - 2, (speech, g, total)\n'
            'assert m.pause(158, 21, 3) == 0.4\n'
        )
        story = 'katha-26-the-upside-down-paper'
        r = subprocess.run(
            [sys.executable, '-c', code], env={**os.environ, 'STORY': story}, capture_output=True, text=True
        )
        self.assertEqual(r.returncode, 0, r.stderr[-600:])


if __name__ == '__main__':
    unittest.main()
