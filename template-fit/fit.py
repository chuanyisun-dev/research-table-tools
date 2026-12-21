"""Inspect a starting deck, map content to target slots, verify inheritance."""
import sys, hashlib
from pathlib import Path
from pptx import Presentation
from pptx.enum.shapes import PP_PLACEHOLDER as PH
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from lxml import etree as ET
from evidence import get,put,sha,norm
from stage import slots,build

def digest(part):
    return hashlib.sha256(ET.tostring(ET.fromstring(part.blob),method="c14n")).hexdigest()

def chain(layout):
    m=layout.slide_master
    return [digest(x) for x in (layout.part,m.part,m.part.part_related_by(RT.THEME))]

def shapes(group):
    for s in group:
        if hasattr(s,'shapes'):
            yield from shapes(s.shapes)
            continue
        yield dict(id=s.shape_id,name=s.name,kind=str(s.shape_type),
            text=s.text if s.has_text_frame else "",
            grid=[[c.text for c in r.cells] for r in s.table.rows] if s.has_table else None)

def inventory(start,dest):
    prs=Presentation(start)
    put(dest,dict(source=sha(start),slides=[dict(page=i,layout=s.slide_layout.name,
        notes=s.notes_slide.notes_text_frame.text if s.has_notes_slide and s.notes_slide.notes_text_frame is not None else "",
        items=list(shapes(s.shapes))) for i,s in enumerate(prs.slides,1)]))

def candidates(prs,p):
    media='crop' in p or 'table' in p
    options=[]
    for m,master in enumerate(prs.slide_masters):
        for j,l in enumerate(master.slide_layouts):
            ph=[s for s in l.placeholders if all(v is not None for v in (s.left,s.top,s.width,s.height))]
            ph=[s for s in ph if not s._element.xpath('./p:spPr/a:xfrm[not(a:off) or not(a:ext)]')]
            titles=[s for s in ph if s.placeholder_format.type in (PH.TITLE,PH.CENTER_TITLE)]
            bodies=[s for s in ph if s.placeholder_format.type in (PH.BODY,PH.OBJECT,PH.SUBTITLE)]
            for t in titles:
                for b in bodies:
                    for a in ph if media else [None]:
                        if media and (a is b or a.placeholder_format.type not in (PH.OBJECT,PH.PICTURE,PH.BODY) or a.height<12700*90):continue
                        score=b.width*b.height + t.width*prs.slide_height*.72
                        if media:score+=a.width*a.height*1.25
                        if (p.get('role')=='cover')==(t.placeholder_format.type==PH.CENTER_TITLE):score+=prs.slide_height*prs.slide_width
                        if not media and len(bodies)==1:score+=prs.slide_height*prs.slide_width
                        r=dict(master=m,layout=j,title_idx=t.placeholder_format.idx,body_idx=b.placeholder_format.idx)
                        if media:r['media_idx']=a.placeholder_format.idx
                        if all(k not in p or p[k]==v for k,v in r.items()):options.append((score,r))
    if not options:raise ValueError('No matching template slots for '+p['title'])
    return max(options,key=lambda x:x[0])[1]

def audit(template,folder):
    d=Path(folder)
    src=Presentation(template)
    deck=Presentation(d/'talk.pptx')
    cfg=get(d/'plan.json')
    if (deck.slide_width,deck.slide_height)!=(src.slide_width,src.slide_height) or len(deck.slides)!=cfg['count']:raise ValueError('size/count')
    report=[]
    for i,(s,p) in enumerate(zip(deck.slides,cfg['slides']),1):
        l=src.slide_masters[p.get('master',0)].slide_layouts[p['layout']]
        actual=chain(s.slide_layout)
        if actual!=chain(l):raise ValueError(f'layout/master/theme drift on {i}')
        for key in ('title_idx','body_idx'):
            z=s.placeholders[p[key]]
            orig=next(v for v in l.placeholders if v.placeholder_format.idx==p[key])
            if any(getattr(z,k)!=getattr(orig,k) for k in ('left','top','width','height')):raise ValueError(f'geometry drift on {i}')
        if not norm(p['notes']) in norm(s.notes_slide.notes_text_frame.text):raise ValueError(f'notes drift on {i}')
        if 'crop' in p:
            pic=next(v for v in s.shapes if v.shape_type==13)
            w,h=pic.image.size
            if abs(pic.width*h/(pic.height*w)-1)>.002:raise ValueError('aspect drift')
        report.append(dict(page=i,start=p.get('from_pages'),reason=p.get('change'),layout=l.name,
            layout_master_theme=actual,slots=slots(l),role=p.get('role')))
    put(d/'inheritance.json',report)
    return len(report)

def adapt(paper,template,start,plan,out):
    cfg=get(plan)
    if start!='-':
        n=len(Presentation(start).slides)
        seen=set()
        for p in cfg['slides']:
            if not p.get('change','').strip():raise ValueError('document changes')
            seen.update(p['from_pages'])
        dropped=cfg.get('omitted',{})
        if not all(str(x).strip() for x in dropped.values()):raise ValueError('omission reason')
        omitted=set(map(int,dropped))
        if seen & omitted or seen|omitted!=set(range(1,n+1)):raise ValueError('starting slide coverage')
        cfg['starting_sha256']=sha(start)
    prs=Presentation(template)
    for p in cfg['slides']:
        p.update(candidates(prs,p))
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        f=Path(tmp)/'resolved.json';put(f,cfg)
        build(paper,template,f,out)
    if start!='-':inventory(start,Path(out)/'starting.json')
    return audit(template,out)

if __name__=='__main__':
    print(dict(inventory=inventory,adapt=adapt,audit=audit)[sys.argv[1]](*sys.argv[2:]))

