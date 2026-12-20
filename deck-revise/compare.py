"""python compare.py BEFORE.pptx AFTER.pptx DIR [BEFORE.pdf AFTER.pdf]"""
from pathlib import Path
import sys,shutil,subprocess,tempfile
from PIL import Image,ImageChops
from evidence import pdf,put,sha,get,norm
from revise import index,parts
from inspect_render import metrics

def export(deck,target):
    tool=shutil.which('libreoffice') or shutil.which('soffice')
    if not tool:raise RuntimeError('provide real PDF exports')
    with tempfile.TemporaryDirectory() as t:
        subprocess.run([tool,'-env:UserInstallation='+Path(t).resolve().as_uri(),'--headless',
            '--convert-to','pdf','--outdir',t,str(Path(deck).resolve())],timeout=120,check=True)
        shutil.copyfile(Path(t)/(Path(deck).stem+'.pdf'),target)

def pixels(page):
    p=page.get_pixmap(matrix=pdf.Matrix(1.5,1.5),alpha=False)
    return Image.frombytes('RGB',(p.width,p.height),p.samples)

def compare(before,after,folder,*exports):
    d=Path(folder);d.mkdir(parents=True,exist_ok=False)
    a,b=index(before),index(after)
    if not exports:
        exports=[d/'before.pdf',d/'after.pdf']
        for deck,path in zip([before,after],exports):export(deck,path)
    x,y=map(parts,[before,after])
    changed=sorted(k for k in x.keys()|y.keys() if x.get(k)!=y.get(k))
    protected=[k for k in changed if k.startswith(('ppt/slideMasters/','ppt/slideLayouts/','ppt/theme/'))]
    report=dict(before=a['deck'],after=b['deck'],pdfs=list(map(sha,exports)),protected_changes=protected,
                changed_parts=changed,pages=[],review=[])
    with pdf.open(exports[0]) as src,pdf.open(exports[1]) as dst:
        if len(src)!=len(a['pages']) or len(dst)!=len(b['pages']):raise ValueError('deck/PDF length')
        ids={p['id']:p for p in a['pages']}
        report['removed_ids']=sorted(ids.keys()-{p['id'] for p in b['pages']})
        for i,page in enumerate(dst):
            p=b['pages'][i];old=ids.get(p['id']);img=pixels(page)
            img.save(d/f'page-{i+1:02}.png')
            raw=norm(page.get_text())
            missing=[r['old'] for r in p['runs'] if r['part']=='slide' and norm(r['old']) not in raw]
            row=metrics(page,i,missing)
            row.update(id=p['id'],layout=p['layout'],prior=old and old['page'],visual='added')
            if old:
                orig=pixels(src[old['page']-1])
                row['visual']='resized'
                if orig.size==img.size:
                    delta=ImageChops.difference(orig,img)
                    row['bbox_px']=delta.getbbox()
                    row['visual']='changed' if row['bbox_px'] else 'identical'
                    if row['bbox_px']:delta.save(d/f'delta-{i+1:02}.png')
                row['unexpected_pixels']=p['slide'] not in changed and row['visual']!='identical'
            if missing or row['edge'] or row['overlap'] or row['replacement'] or row['min_pt']<11 or row.get('unexpected_pixels'):
                report['review'].append(i+1)
            report['pages'].append(row)
    put(d/'compare.json',report)
    return report['review']

if __name__=='__main__':print('Review pages',compare(*sys.argv[1:]))

