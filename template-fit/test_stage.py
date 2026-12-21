from pathlib import Path
import tempfile,unittest,sys
from stage import build,scan,Presentation
from evidence import pdf,put,get,validate,crop,page_index
from PIL import Image
import io

def fixture(path):
    d=Path(path);d.mkdir(exist_ok=False)
    paper=d/'paper.pdf';template=d/'base.pptx';plan=d/'plan.json'
    Presentation().save(template)
    with pdf.open() as doc:
        page=doc.new_page(width=420,height=400)
        page.insert_text((25,30),'Synthetic pilot on response time. Two independent runs.')
        page.insert_text((25,60),'Table 1. Before 42 ms and after 36 ms. No replication.')
        for j,(label,n) in enumerate([('Before',42),('After',36)]):
            y=105+j*50
            page.insert_text((22,y+16),label,fontsize=16)
            page.draw_rect((80,y,80+n*5,y+18),fill=(.08,.37,.51),color=None)
            page.insert_text((88+n*5,y+13),str(n)+' ms',fontsize=16)
        page.insert_text((25,224),'Figure 1. Latency by run. Single observations only.')
        doc.save(paper)
    p=dict(layout=0,title_idx=0,body_idx=1,title='A pilot compares two runs',
        body=['Synthetic response time study'],seconds=15,notes='What changed between runs?',
        limit='Scope is restricted to this pilot.',sources=[dict(page=1,where='Opening',quote='Synthetic pilot on response time.')])
    q=dict(layout=3,title_idx=0,body_idx=1,media_idx=2,title='The second run was faster',
        body=['Before 42 ms','After 36 ms'],seconds=35,notes='Compare the same measurement across runs.',
        limit='No replication.',sources=[dict(page=1,where='Table 1',quote='Table 1. Before 42 ms and after 36 ms.')],
        table=[['Run','Latency'],['Before','42 ms'],['After','36 ms']],table_pt=17,caption='Table 1. Response time')
    z=dict(layout=3,title_idx=0,body_idx=1,media_idx=2,title='Replication remains necessary',
        body=['Single observations','No causal inference'],seconds=25,notes='Repeat under matched conditions.',
        limit='Variability is unknown.',sources=[dict(page=1,where='Figure 1',quote='Figure 1. Latency by run.')],
        crop=dict(page=1,box=[20,90,350,194]),caption='Figure 1. Latency by run')
    put(plan,dict(audience='Lab meeting',count=3,seconds=80,slides=[p,q,z]))
    return paper,template,plan,d/'result'

class Tests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.args=fixture(Path(t.name)/'sample');self.plan=get(self.args[2])
    def blocked(self,match):
        put(self.args[2],self.plan)
        with self.assertRaisesRegex(ValueError,match):build(*self.args)
    def test_editable(self):
        p=Presentation(build(*self.args))
        self.assertEqual(len(p.slides),3)
        self.assertTrue(any(x.has_table for x in p.slides[1].shapes))
        self.assertEqual(p.slides[2].slide_layout.name,p.slide_layouts[3].name)
    def test_unit(self):
        self.plan['slides'][1]['body'][0]='Before 42 s';self.blocked('numeric')
    def test_reference(self):
        self.plan['slides'][2]['caption']='Figure 9';self.blocked('numeric')
    def test_equal_number_wrong_kind(self):
        self.plan['slides'][1]['caption']='Figure 1'
        self.blocked('wrong figure')
    def test_value(self):
        self.plan['slides'][1]['table'][1][1]='43 ms'
        self.blocked('numeric')
    def test_time(self):
        self.plan['seconds']=30;self.blocked('time budget')
    def test_quote(self):
        self.plan['slides'][0]['sources'][0]['quote']='Fabricated sentence';self.blocked('quote')
    def test_slot(self):
        self.plan['slides'][1]['media_idx']=1;self.blocked('collision')
    def test_rotation(self):
        with pdf.open(self.args[0]) as doc:
            p=doc[0];p.set_rotation(90)
            with Image.open(io.BytesIO(crop(p,[20,90,350,194]))) as im:
                self.assertEqual(im.size,(312,990))
                self.assertLess(im.convert('L').getextrema()[0],200)
    def test_protect(self):
        p=Presentation(self.args[1]);p.slides.add_slide(p.slide_layouts[0]);p.save(self.args[1])
        self.blocked('inspect existing')
if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='demo':
        args=fixture(sys.argv[2]);scan(args[0],args[1],args[-1].parent/'index');print(build(*args))
    else:unittest.main()
