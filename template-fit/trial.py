"""python trial.py NEW_DIR"""
import sys
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches
from test_stage import fixture
from evidence import get,put
from fit import adapt,audit
from stage import build

def trial(root):
    root=Path(root)
    paper,base,plan,folder=fixture(root)
    start=build(paper,base,plan,folder)
    wide=root/'wide.pptx'
    prs=Presentation(base)
    prs.slide_width=Inches(13+1/3)
    for layout in prs.slide_layouts:
        layout.name='Wide '+layout.name
        for ph in layout.placeholders:
            if all(v is not None for v in (ph.left,ph.top,ph.width,ph.height)):
                ph.left,ph.top,ph.width,ph.height=ph.left+Inches(1.6),ph.top,ph.width,ph.height
    prs.slides.add_slide(prs.slide_layouts[0]).shapes.title.text='Sample only'
    prs.save(wide)
    cfg=get(plan)
    for i,p in enumerate(cfg['slides'],1):
        p.update(from_pages=[i],change='Map original content into target placeholders',
                 role=['cover','data','limit'][i-1])
        for k in ('layout','title_idx','body_idx','media_idx'):p.pop(k,None)
    cfg['replace_examples']=True
    def reject(fn,msg):
        try:fn()
        except ValueError as e:
            if msg not in str(e):raise
            print('detected',e)
        else:raise AssertionError(msg)
    f=root/'migration.json'
    cfg['slides'][-1]['from_pages']=[];put(f,cfg)
    reject(lambda:adapt(paper,wide,start,f,root/'bad'),'coverage')
    cfg['slides'][-1]['from_pages']=[3];put(f,cfg)
    for name,t in [('standard',base),('adapted',wide)]:
        print(name,adapt(paper,t,start,f,root/name))
    reject(lambda:audit(base,root/'adapted'),'size/count')
    tmp=root/'perturbed';tmp.mkdir()
    d=Presentation(root/'adapted/talk.pptx')
    d.slides[-1].shapes.title.left+=Inches(.15)
    d.save(tmp/'talk.pptx')
    put(tmp/'plan.json',get(root/'adapted/plan.json'))
    reject(lambda:audit(wide,tmp),'geometry drift on 3')
if __name__=='__main__':trial(sys.argv[1])

