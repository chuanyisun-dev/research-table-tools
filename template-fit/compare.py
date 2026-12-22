"""Compare identical plans and existing PDF exports. Test files live in temp only."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys,shutil
from evidence import get,put,pdf,validate
from inspect_render import verify
def run(root):
    root=Path(root)
    for name in ['standard','adapted']:
        d=root/name
        with TemporaryDirectory() as t:
            out=Path(t)
            for k in ['binding.json','plan.json','talk.pptx']:shutil.copyfile(d/k,out/k)
            cfg=get(out/'plan.json')
            rows=cfg['slides'][1]['table']
            rows[1][1],rows[2][1]=rows[2][1],rows[1][1]
            with pdf.open(root/'paper.pdf') as doc:
                try:validate(doc,cfg)
                except ValueError as exc:print(name,'pair',str(exc))
                else:print(name,'pair MISSED')
            for kind in ('clean','missing cell','wrong canvas'):
                with pdf.open(d/'talk.pdf') as doc:
                    if kind=='missing cell':
                        page=doc[1]
                        regions=page.search_for('42 ms')
                        if len(regions)!=2:raise ValueError('expected body and table')
                        page.add_redact_annot(max(regions,key=lambda r:r.x0))
                        page.apply_redactions()
                    if kind=='wrong canvas':
                        page=doc[2];r=page.rect;r.x1-=12;page.set_cropbox(r)
                    path=out/(kind+'.pdf');doc.save(path)
                flags=verify(out,path)
                print(name,kind,flags,[v['field'] for p in get(out/'render.json')['pages'] for v in p.get('regions',[])])
if __name__=='__main__':run(sys.argv[1])
