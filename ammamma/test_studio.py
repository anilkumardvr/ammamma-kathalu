import json, os, subprocess as sp, sys, tempfile, unittest
from pathlib import Path
from unittest import mock
sys.path.insert(0,'ammamma')
import studio as s

STORY='title: t\nshots: ['+','.join('["l", s, glow]' for _ in range(3))+']\n'

class Studio(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); old=os.getcwd(); os.chdir(t.name); self.addCleanup(os.chdir,old)
        Path('ammamma/stories').mkdir(parents=True); self.rel={}; self.log=[]
        for i in 'abc': Path(f'ammamma/stories/{i}.yaml').write_text(STORY)
        Path('ammamma/waiting.txt').write_text('a\nb\nc\n'); Path('ammamma/done.txt').write_text('a\n')
        for m in (mock.patch.object(s.publish,'gh',self.gh),mock.patch.dict(os.environ,dict(GITHUB_REPOSITORY='o/studio',MAIN='o/main'))): m.start(); self.addCleanup(m.stop)
    def gh(self,*a):
        self.log.append(a); self.assertIn('o/main',a)
        if a[:2]==('release','view'):
            if a[2] not in self.rel: raise sp.CalledProcessError(1,'gh')
            return json.dumps(dict(assets=[dict(name=n) for n in self.rel[a[2]]]))
        if a[:2] in (('release','create'),('release','upload')): self.rel.setdefault(a[2],{}).update({Path(f).name:Path(f).read_bytes() for f in a[3:] if f.endswith('.jpg')})
        if a[:2]==('release','download'):
            for n,x in self.rel[a[2]].items(): (Path(a[a.index('--dir')+1])/n).write_bytes(x)
        return ''
    def draw(self,i):
        w=Path('ak-work')/i; w.mkdir(parents=True)
        for n in ('0','1','2','cover'): (w/f'{n}.rgb').write_bytes(bytes(1080*1920*3))
    def test_both_stories_are_drawn_in_order(self):
        self.assertFalse(s.fetch('b')); seen=[]
        while (n:=s.next_story()): seen.append(n); self.draw(n); s.deliver(n)
        self.assertEqual(seen,['b','c']); self.assertEqual(sum(a[:2]==('workflow','run') for a in self.log),2)
        self.assertTrue(s.fetch('b')); self.assertEqual(sorted(f.name for f in Path('ammamma/art/b').iterdir()),['01.jpg','02.jpg','03.jpg','cover.jpg'])
    def test_half_a_set_is_drawn_again(self):
        self.rel['art-b']={'01.jpg':b'x'}; self.assertEqual(s.next_story(),'b'); self.draw('b'); s.deliver('b'); self.assertEqual(s.next_story(),'c')

if __name__=='__main__': unittest.main()
