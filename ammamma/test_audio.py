import base64, json, os, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest import mock
sys.path.insert(0,'ammamma')
import numpy as np
import providers as p

def mp3(sec=2):
    return subprocess.check_output(['ffmpeg','-v','error','-f','lavfi','-i',f'sine=300:d={sec}','-f','mp3','pipe:1'])

class Audio(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.calls=[]
        for m in (mock.patch.object(p,'CACHE',Path(t.name)/'c'),mock.patch.dict(os.environ,dict(ELEVENLABS_API_KEY='k',AMMAMMA_VOICE_ID='v'))):
            m.start(); self.addCleanup(m.stop)
    def reply(self,line,drop=0):
        n=len(line)-drop
        def post(url,h,body,label,attempts=1):
            self.calls.append(url)
            return json.dumps(dict(audio_base64=base64.b64encode(mp3()).decode(),alignment=dict(characters=list(line)[:n],
                character_start_times_seconds=[i*.1 for i in range(n)],character_end_times_seconds=[i*.1+.1 for i in range(n)]))).encode()
        return mock.patch.object(p,'post',post)
    def test_words_and_cache(self):
        line='పిల్లలూ, ఒక కాకి'
        with self.reply(line):
            x,w=p.narrate(line); p.narrate(line)
        self.assertEqual(len(w),3); self.assertEqual(len(self.calls),1)
        self.assertTrue(all(0<=a<=b<=len(x)/p.SR for a,b in w))
    def test_bad_timing_falls_back(self):
        with self.reply('ఒక కాకి',drop=5): self.assertIsNone(p.narrate('ఒక కాకి')[1])
        self.assertIsNone(p.words(None))
    def test_voice_directions_are_not_captions(self):
        line='[low mysterious voice] ఒక కాకి [laughs]'; self.assertEqual(p.plain(line),'ఒక కాకి')
        t=[[i,i+1] for i in range(6)]; self.assertEqual(p.spoken(line,t),[[3,4],[4,5]]); self.assertEqual(p.spoken(line,t[:2]),t[:2]); self.assertIsNone(p.spoken(line,t[:4]))
    def test_music_failure_is_not_fatal(self):
        def no(*a,**k): raise SystemExit('Music: HTTP 402')
        with mock.patch.object(p,'post',no): self.assertIsNone(p.music('x'))

if __name__=='__main__': unittest.main()
