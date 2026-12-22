import json, os, re, sys, tempfile, unittest
from pathlib import Path
from unittest import mock
import yaml
sys.path.insert(0,'ammamma')
import publish as p

rel=lambda s,b='',n=1:dict(tag_name=f'ammamma-{s}-{n}',body=b)

class Queue(unittest.TestCase):
    def test_review_mode_skips_made(self):
        self.assertEqual(p.choose(['a','b'],[rel('a')],False),'b')
        self.assertEqual(p.choose(['a','b'],[rel('a','Narration: false.')],False),'a')
    def test_posting_mode_needs_posted(self):
        self.assertEqual(p.choose(['a','b'],[rel('a')],True),'a')
        self.assertEqual(p.choose(['a','b'],[rel('a',p.POSTED+' 9')],True),'b')
        self.assertEqual(p.choose(['a'],[rel('a',p.STARTED)],True),None)
    def test_stories_are_valid(self):
        for name in yaml.safe_load(Path('ammamma/queue.yaml').read_text()):
            s=yaml.safe_load(Path(f'ammamma/stories/{name}.yaml').read_text())
            self.assertEqual((len(s['shots']),len(s['english'])),(10,10),name)
            for te,scene,fx in s['shots']:
                self.assertIn(fx,['flight','rain','mist','glow','swarm'])
                self.assertTrue(re.search('[\u0c00-\u0c7f]',te) and len(te)<=70,te)
            self.assertLessEqual(len(p.caption(dict(title=s['title'],script=[x[0] for x in s['shots']],english=s['english']))),2200)

class Post(unittest.TestCase):
    def go(self, body='', narrated=True, fail=None):
        log=[]
        def gh(*a):
            log.append(a[:2]+(a[-1],))
            if a[1]=='view': return json.dumps(dict(body=body))
            if a[1]=='download':
                Path('publish/short.mp4').write_bytes(b'v'); Path('publish/meta.json').write_text(json.dumps(dict(title='t',script=['x'],english=['y'],narrated=narrated)))
            return ''
        def call(url,data=None,headers=None,label=''):
            log.append(label)
            if label==fail: sys.exit('failed')
            return dict(id='7',status_code='FINISHED')
        env=dict(INSTAGRAM_TOKEN='x',INSTAGRAM_USER_ID='1',GITHUB_REPOSITORY='o/r')
        old=os.getcwd()
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ,env), mock.patch.object(p,'gh',gh), mock.patch.object(p,'call',call):
            os.chdir(d)
            try: p.post('ammamma-a-1'); ok=True
            except SystemExit: ok=False
            finally: os.chdir(old)
        return ok,log
    def test_success_order(self):
        ok,log=self.go(); self.assertTrue(ok)
        self.assertEqual([x for x in log if isinstance(x,str)],['Create','Upload','Status','Publish'])
        self.assertIn(p.POSTED,log[-1][2])
    def test_never_twice(self):
        for b in (p.STARTED,p.POSTED+' 1'):
            ok,log=self.go(b); self.assertFalse(ok); self.assertNotIn('Create',log)
    def test_lost_reply_stays_marked(self):
        ok,log=self.go(fail='Publish'); self.assertFalse(ok)
        self.assertIn(p.STARTED,[x for x in log if isinstance(x,tuple)][-1][2])
    def test_silent_preview_not_posted(self):
        self.assertFalse(self.go(narrated=False)[0])

if __name__=='__main__': unittest.main()
