import json, os, sys, tempfile, unittest
from pathlib import Path
from unittest import mock
import yaml
sys.path.insert(0,'ammamma')
import publish as p

class Stories(unittest.TestCase):
    def test_every_story_has_a_valid_caption(self):
        for f in Path('ammamma/stories').glob('*.yaml'):
            s=yaml.safe_load(f.read_text())
            self.assertEqual((len(s['shots']),len(s['english'])),(10,10),f.name)
            self.assertLessEqual(len(p.caption(dict(title=s['title'],script=[x[0] for x in s['shots']],english=s['english']))),2200)
    def test_release_names(self):
        self.assertEqual(p.story_of('ammamma-betaal-01-delicate-queens-123'),'betaal-01-delicate-queens')
        self.assertFalse(p.story_of('other-1'))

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
