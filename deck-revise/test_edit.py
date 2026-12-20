import unittest,tempfile,sys
from pathlib import Path
from revise import index,patch,get,put,sha
from test_stage import fixture,build

def example(d):
    d=Path(d)
    deck=build(*fixture(d))
    def plan(deck,items):
        inv=index(deck)
        def change(kind,n,new,why):
            r=next(x for x in inv['pages'][1]['runs'] if x['part']==kind and x['run']==n)
            return dict(r,page=2,new=new,reason=why,source=dict(file='paper.pdf',page=1,
                quote='Table 1. Before 42 ms and after 36 ms. No replication.'))
        return dict(deck=inv['deck'],edits=[change(*item) for item in items])
    put(d/'v1.json',plan(deck,[('slide',1,'Latency fell from 42 ms to 36 ms','Quantify the observation'),
        ('notes',1,'Read Table 1 and explain why two runs cannot establish a trend.','Clarify inference')]))
    patch(deck,d/'v1.json',d/'v1')
    mid=d/'v1/talk.pptx'
    put(d/'v2.json',plan(mid,[('slide',5,'Time','Shorten header, retain cell units')]))
    patch(mid,d/'v2.json',d/'v2')
    return deck

class Edits(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.d=Path(t.name)/'case';self.deck=example(self.d)
        self.cfg=get(self.d/'v1.json');self.e=self.cfg['edits'][0]
    def reject(self,reason):
        put(self.d/'bad.json',self.cfg)
        with self.assertRaisesRegex(ValueError,reason):patch(self.deck,self.d/'bad.json',self.d/'bad')
        self.assertFalse((self.d/'bad/talk.pptx').exists())
    def test_preserve(self):
        a,b=[get(self.d/v/'diff.json') for v in ['v1','v2']]
        self.assertEqual(a['untouched_slides'],[1,3])
        self.assertEqual(len(a['changed_parts']),2)
        self.assertEqual(b['changed_parts'],['ppt/slides/slide2.xml'])
        self.assertEqual(a['after'],b['before'])
        self.assertEqual(a['before'],sha(self.deck))
    def test_stale(self):
        self.cfg['deck']='old';self.reject('stale deck')
    def test_run(self):
        self.e['old']='other';self.reject('stale run')
    def test_number(self):
        self.e['new']='After 37 ms';self.reject('number')
    def test_source(self):
        self.e['source']['quote']='different paper';self.reject('quote')
    def test_duplicate(self):
        self.cfg['edits'].append(self.e);self.reject('duplicate')
    def test_swap(self):
        self.e['source']['bindings']={'Before':'42 ms','After':'36 ms'}
        self.e['new']='Before 36 ms, After 42 ms';self.reject('label/value')
    def test_bind(self):
        self.e['source']['bindings']={'Before':'42 ms','After':'36 ms'}
        self.e['new']='Before 42 ms, After 36 ms'
        put(self.d/'bind.json',self.cfg)
        patch(self.deck,self.d/'bind.json',self.d/'bind')
    def test_text(self):
        (self.d/'data.txt').write_text('After 36 ms',encoding='utf8')
        self.e.update(new='Observed 36 ms',source=dict(file='data.txt',lines=[1,1],quote='After 36 ms'))
        put(self.d/'ok.json',self.cfg)
        patch(self.deck,self.d/'ok.json',self.d/'ok')
if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='demo':example(sys.argv[2])
    else:unittest.main()

