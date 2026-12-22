"""python inspect_render.py BUILD_DIR [EXPORTED_PDF]"""
import sys,shutil,subprocess,tempfile,re
from pathlib import Path
from evidence import pdf,sha,put,get,norm

def metrics(page,i,missing):
    raw=page.get_text()
    spans=[s for b in page.get_text('dict',flags=0)['blocks'] for line in b.get('lines',[]) for s in line['spans'] if s['text'].strip()]
    boxes=[pdf.Rect(s['bbox']) for s in spans]
    outside=[s['text'] for s,b in zip(spans,boxes) if not (page.rect+(-2,-2,2,2)).contains(b)]
    collisions=[]
    for j,b in enumerate(boxes):
        for k,a in enumerate(boxes[:j]):
            if (a&b).get_area()>.28*max(.1,min(a.get_area(),b.get_area())):
                collisions.append([spans[k]['text'],spans[j]['text']])
    return dict(page=i+1,missing=missing,edge=outside,overlap=collisions,
                       min_pt=min([s['size'] for s in spans] or [0]),replacement='\ufffd' in raw,
                       fonts=sorted({s['font'] for s in spans}))

def verify(folder,exported=None):
    d=Path(folder).resolve();deck=d/'talk.pptx';cfg=get(d/'plan.json')
    if get(d/'binding.json')['deck']!=sha(deck):raise ValueError('rebuild or re-audit edited deck')
    if exported is None:
        tool=shutil.which('libreoffice') or shutil.which('soffice')
        if not tool:raise RuntimeError('export with PowerPoint and provide PDF path')
        with tempfile.TemporaryDirectory() as t:
            subprocess.run([tool,'-env:UserInstallation='+Path(t).resolve().as_uri(),'--headless','--convert-to','pdf','--outdir',t,str(deck)],timeout=120,check=True)
            exported=d/'talk.pdf';shutil.copyfile(Path(t)/'talk.pdf',exported)
    from regions import local_checks,Presentation
    prs=Presentation(deck)
    if len(prs.slides)!=len(cfg['slides']) or cfg['count']!=len(prs.slides):raise ValueError('plan count')
    checks=[]
    with pdf.open(exported) as doc:
        if len(doc)!=cfg['count']:raise ValueError('page count')
        for i,page in enumerate(doc):
            p=cfg['slides'][i];raw=page.get_text();visible=norm(raw)
            want=[p['title'],*p['body'],p.get('caption','')]+[str(v) for row in p.get('table',[]) for v in row]
            missing=[v for v in want if norm(v) not in visible]
            page.get_pixmap(matrix=pdf.Matrix(1.35,1.35)).save(d/f'page-{i+1:02}.png')
            row=metrics(page,i,missing)
            row['no_raster_for_crop']='crop' in p and not page.get_image_info()
            row['font_review']=[f for f in row['fonts'] if cfg.get('allowed_fonts') and f not in cfg['allowed_fonts']]
            row['regions']=local_checks(page,prs,prs.slides[i],p)
            row['source']=[(x['page'],x['where']) for x in p['sources']]
            checks.append(row)
    report=dict(deck=sha(deck),plan=sha(d/'plan.json'),pdf=sha(exported),pages=checks,review=[r['page'] for r in checks if r['regions'] or r['no_raster_for_crop'] or r['font_review'] or r['missing'] or r['edge'] or r['overlap'] or r['replacement'] or r['min_pt']<cfg.get('min_pt',11)])
    put(d/'render.json',report)
    return report['review']
if __name__=='__main__':print('Review pages',verify(*sys.argv[1:]))
