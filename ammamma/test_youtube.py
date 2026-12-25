import datetime, os, sys, unittest
from unittest import mock
sys.path.insert(0,'ammamma')
import youtube as y

DAY = '2030-01-05'
def rel(i,when,extra=''): return dict(tag_name=f'ammamma-s{i}-{i}',body=f'x\n\ninstagram: posted 9 {when}{extra}')

class YouTube(unittest.TestCase):
    def setUp(self):
        self.rels=[rel(1,f'{DAY} am'),rel(2,f'{DAY} pm')]; self.sent=[]; self.told=[]; self.post=dict(status='sent',externalLink='https://youtu.be/Z',sentAt='2020-01-01T00:00:00.000Z')
        def mark(tag,line):
            r=next(r for r in self.rels if r['tag_name']==tag); r['body']=y.re.sub(r'\n*^youtube: .*$','',r['body'],flags=y.re.M)+(f'\n\n{line}' if line else '')
        self.fail_with=None
        def send(tag,at=None,draft=False):
            self.sent.append((tag,at))
            if self.fail_with: raise self.fail_with
            return 'P','T'
        for m in (mock.patch.object(y,'mark',mark),mock.patch.object(y,'send',send),mock.patch.object(y,'look',lambda p:self.post),mock.patch.object(y.ig,'releases',lambda:self.rels),
                  mock.patch.object(y.ig,'today',lambda:DAY),mock.patch.object(y.ig,'tell',lambda *a:self.told.append(a) or 5),mock.patch.object(y.ig,'gh',lambda *a:''),mock.patch.dict(os.environ,GITHUB_REPOSITORY='o/r')): m.start(); self.addCleanup(m.stop)
    def test_the_evening_story_goes_out_once(self):
        y.post(0); y.post(0); self.assertEqual(self.sent,[('ammamma-s2-2',None)]); self.assertIn('youtu.be/Z',self.told[0][1]); self.assertEqual(len(self.told),1)
    def test_the_morning_story_does_not(self):
        self.rels.pop(); y.post(0); self.assertEqual(self.sent,[])
    def test_booked_when_the_last_one_is_younger_than_a_day(self):
        t=datetime.datetime.now(datetime.timezone.utc)-datetime.timedelta(hours=23,minutes=59); self.rels.insert(0,rel(0,'2030-01-04 pm','\n\nyoutube: P0')); self.post=dict(status='sent',sentAt=t.isoformat())
        y.post(0); self.assertEqual(self.sent[0][1],t+y.GAP); self.assertIn('India time',self.told[0][1])
    def test_refused_is_tried_again_but_no_answer_is_not(self):
        self.fail_with=SystemExit('no')
        with self.assertRaises(SystemExit): y.post(0)
        self.assertTrue(y.due(self.rels,DAY)); self.fail_with=y.Unsure('timeout')
        with self.assertRaises(SystemExit): y.post(0)
        self.assertFalse(y.due(self.rels,DAY))
    def test_a_booked_one_that_failed_is_told(self):
        self.rels=[rel(0,'2030-01-04 pm','\n\nyoutube: P0')]; self.post=dict(status='error',error=dict(message='no')); y.post(0); self.assertIn('did not reach',self.told[0][0]); self.assertEqual(self.sent,[])
    def test_title_fits(self):
        t,d=y.details(dict(title='అ'*90,caption=['a','b'])); self.assertEqual(len(t),100); self.assertLess(len(d.encode()),4900)

if __name__=='__main__': unittest.main()
