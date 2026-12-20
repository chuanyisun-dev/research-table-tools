from pathlib import Path
import json,sys,math
from xml.etree import ElementTree as ET
from PIL import Image,ImageOps
from source import read,prepare,sha

def check(path,out):
    out=Path(out)
    load=lambda f:json.loads((out/f).read_text('utf8'))
    c=load('plan.json');m=load('mapping.json')
    rows,meta=read(path,c)
    ledger,good,levels=prepare(rows,meta,c)
    if meta['sha256']!=m['sha256'] or ledger!=load('rows.json'):raise ValueError('changed input or ledger')
    index={r['row']:r for r in good}
    root=ET.parse(out/'figure.svg').getroot()
    _,_,w,h=map(float,root.attrib['viewBox'].split())
    issues=[];notes=[];seen=[];errors=[]
    left,bottom,width,height=m['axes']
    def fraction(v,dim):
        a,b=m[dim+'lim']
        if c.get(dim+'log'):a,b,v=map(math.log10,(a,b,v))
        return (v-a)/(b-a)
    for i,g in enumerate(m['groups']):
        block=root.find(".//*[@id='observations_"+str(i)+"']")
        if block is None:raise ValueError('missing series')
        pts=block.findall('.//{*}use')
        if len(pts)!=len(g['rows']) or len(pts)!=g['n']:raise ValueError('wrong count')
        for j,(point,num) in enumerate(zip(pts,g['rows'])):
            r=index[num];seen.append(num)
            if r['group']!=g['group'] or levels[i]!=r['group']:raise ValueError('group mismatch')
            x=r.get('x',g['x'][j])
            if c['kind']=='distribution' and abs(x-i)>.151:raise ValueError('outside category')
            if g['y'][j]!=r['y'] or g['x'][j]!=x:raise ValueError('mapping mismatch')
            px=(left+width*fraction(x,'x'))*w
            py=(1-bottom-height*fraction(r['y'],'y'))*h
            errors.extend([abs(float(point.get('x'))-px),abs(float(point.get('y'))-py)])
            if g['color'].lower() not in point.get('style','').lower():issues.append('color mismatch')
    if sorted(seen)!=sorted(index):issues.append('row coverage')
    if max(errors)>.02:issues.append('coordinate mismatch')
    mm=m['mm']
    if any(abs(u*25.4/72-v)>.05 for u,v in zip((w,h),mm)):issues.append('SVG size')
    with Image.open(out/'figure.png') as im:
        im.load()
        if any(abs(x-m['dpi'])>.1 for x in im.info.get('dpi',(0,0))):issues.append('density')
        if any(abs(px-u*m['dpi']/25.4)>1.01 for px,u in zip(im.size,mm)):issues.append('pixels')
        gray=ImageOps.grayscale(im)
        bbox=gray.point(lambda p:255 if p<225 else 0).getbbox()
        if not bbox or min(bbox[0],bbox[1],im.width-bbox[2],im.height-bbox[3])<2:issues.append('blank or edge ink')
        gray.thumbnail((1000,850));gray.save(out/'gray.png')
    try:import pymupdf as pdf
    except ImportError:notes.append('PDF not independently checked: PyMuPDF unavailable')
    else:
        with pdf.open(out/'figure.pdf') as doc:
            page=doc[0];page.get_pixmap()
            if len(doc)!=1 or abs(page.rect.width-w)>.05 or abs(page.rect.height-h)>.05:issues.append('PDF size')
            fonts=page.get_fonts()
            if not fonts or any(f[2]=='Type3' or not doc.extract_font(f[0])[3] for f in fonts):issues.append('font embedding')
            if '\ufffd' in page.get_text():issues.append('replacement glyph')
    for msg in m['warnings']:
        if 'glyph' in msg.lower() or 'layout' in msg.lower():issues.append(msg)
        else:notes.append(msg)
    return dict(checked=len(seen),max_error_pt=max(errors),issues=sorted(set(issues)),notes=notes,
                hashes={p.name:sha(p) for p in sorted(out.iterdir()) if p.is_file() and p.name!='audit.json'})
if __name__=='__main__':print(check(*sys.argv[1:]))
