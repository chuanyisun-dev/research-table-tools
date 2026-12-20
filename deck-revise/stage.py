"""python stage.py scan PAPER TEMPLATE DIR | build PAPER TEMPLATE PLAN DIR"""
import sys,io,zipfile
from pathlib import Path
from pptx import Presentation
from pptx.util import Pt
from pptx.enum.shapes import PP_PLACEHOLDER as PH
from pptx.enum.text import MSO_AUTO_SIZE
from PIL import Image
from evidence import pdf,get,put,sha,page_index,crop,validate,norm

def slots(layout):
    return [dict(idx=s.placeholder_format.idx,kind=str(s.placeholder_format.type),name=s.name,
                 rect=[round(v/12700,1) if v is not None else None for v in [s.left,s.top,s.width,s.height]]) for s in layout.placeholders]

def scan(paper,template,out):
    d=Path(out);d.mkdir(parents=True,exist_ok=False)
    with pdf.open(paper) as doc:
        put(d/'paper.json',page_index(doc))
    prs=Presentation(template)
    put(d/'layouts.json',dict(width=prs.slide_width/12700,height=prs.slide_height/12700,
        existing=len(prs.slides),layouts=[dict(master=m,layout=j,name=l.name,slots=slots(l))
        for m,master in enumerate(prs.slide_masters) for j,l in enumerate(master.slide_layouts)]))

def text(shape,lines,size):
    tf=shape.text_frame;tf.clear();tf.word_wrap=True;tf.auto_size=MSO_AUTO_SIZE.NONE
    for i,line in enumerate(lines):
        p=tf.paragraphs[0] if not i else tf.add_paragraph()
        p.text=str(line);p.level=0
        if size:p.font.size=Pt(size)

def add_media(slide,slot,p,doc):
    x,y,w,h=slot.left,slot.top,slot.width,slot.height
    if 'table' in p and 'crop' in p:raise ValueError('one medium per slot')
    if not p.get('caption'):raise ValueError('caption required')
    if h<Pt(90):raise ValueError('media slot too short')
    slot._element.getparent().remove(slot._element)
    h-=Pt(40)
    if 'table' in p:
        grid=p['table']
        if not grid or not grid[0] or any(len(r)!=len(grid[0]) for r in grid):raise ValueError('ragged table')
        compact=min(h,Pt(p.get('row_pt',44))*len(grid))
        y+=(h-compact)//2;h=compact
        tab=slide.shapes.add_table(len(grid),len(grid[0]),x,y,w,h).table
        for i,row in enumerate(grid):
            for j,v in enumerate(row):text(tab.cell(i,j),[v],p.get('table_pt',15))
    else:
        ref=p['crop'];img=crop(doc[ref['page']-1],ref['box'])
        with Image.open(io.BytesIO(img)) as im:iw,ih=im.size
        scale=min(w/iw,h/ih);a,b=int(iw*scale),int(ih*scale)
        slide.shapes.add_picture(io.BytesIO(img),x+(w-a)//2,y+(h-b)//2,a,b)
    text(slide.shapes.add_textbox(x,y+h,w,Pt(40)),[p['caption']],p.get('caption_pt',12))

def build(paper,template,plan,out):
    cfg=get(plan);prs=Presentation(template)
    if len(prs.slides) and not cfg.get('replace_examples'):raise ValueError('inspect existing slides before opting into replacement')
    with pdf.open(paper) as doc:
        proof=validate(doc,cfg)
        out=Path(out);out.mkdir(parents=True,exist_ok=False)
        put(out/'sources.json',proof);put(out/'plan.json',cfg)
        old=list(prs.slides._sldIdLst)
        for i,p in enumerate(cfg['slides']):
            layout=prs.slide_masters[p.get('master',0)].slide_layouts[p['layout']]
            slide=prs.slides.add_slide(layout)
            ids=[p['title_idx'],p['body_idx']]
            if 'table' in p or 'crop' in p:ids.append(p['media_idx'])
            if len(set(ids))!=len(ids) or min(ids)<0:raise ValueError('placeholder collision')
            title,body=[slide.placeholders[j] for j in ids[:2]]
            if title.placeholder_format.type not in (PH.TITLE,PH.CENTER_TITLE):raise ValueError('title placeholder required')
            text(title,[p['title']],p.get('title_pt'))
            text(body,p['body'],p.get('body_pt'))
            if len(ids)>2:add_media(slide,slide.placeholders[ids[2]],p,doc)
            notes=slide.notes_slide.notes_text_frame
            if notes is None:raise ValueError('missing notes placeholder')
            notes.text='\n'.join([p['notes'],p['limit'],' · '.join(proof[i]['locations']),str(p['seconds'])+' s'])
            proof[i].update(layout=layout.name,master=p.get('master',0))
        for e in old:
            prs.part.drop_rel(e.rId);prs.slides._sldIdLst.remove(e)
        target=out/'talk.pptx';prs.save(target)
    with zipfile.ZipFile(target) as z:
        if z.testzip():raise ValueError('corrupt archive')
    new=Presentation(target)
    if len(new.slides)!=cfg['count']:raise ValueError('slide count')
    for i,s in enumerate(new.slides):
        p=cfg['slides'][i]
        if s.slide_layout.name!=proof[i]['layout'] or s.shapes.title.text!=p['title']:raise ValueError('layout/title')
        if norm(s.placeholders[p['body_idx']].text)!=norm(''.join(p['body'])):raise ValueError('body')
        if norm(p['notes']) not in norm(s.notes_slide.notes_text_frame.text):raise ValueError('notes')
        if 'table' in p:
            table=next(z.table for z in s.shapes if z.has_table)
            if [[v.text for v in row.cells] for row in table.rows]!=[[str(v) for v in row] for row in p['table']]:raise ValueError('table mismatch')
        if 'crop' in p and not any(z.shape_type==13 for z in s.shapes):raise ValueError('figure missing')
        for z in s.shapes:
            if z.has_text_frame and not z.text.strip():continue
            if min(z.left,z.top,prs.slide_width-z.left-z.width,prs.slide_height-z.top-z.height)<-Pt(1):
                raise ValueError(f'off slide {i+1}: {z.name}')
    put(out/'binding.json',dict(slides=proof,paper=sha(paper),template=sha(template),deck=sha(target),plan=sha(plan)))
    return target
if __name__=='__main__':print({'scan':scan,'build':build}[sys.argv[1]](*sys.argv[2:]))
