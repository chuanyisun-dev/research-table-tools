"""Check each exported region against the editable object at that position."""
from evidence import pdf,norm,sha,get,put
from pptx import Presentation
from pathlib import Path
import io
from PIL import Image,ImageChops,ImageStat

def rect(obj):
    return pdf.Rect(obj.left/12700,obj.top/12700,(obj.left+obj.width)/12700,(obj.top+obj.height)/12700)

def thumb(data):
    with Image.open(io.BytesIO(data)) as im:
        rgba=im.convert('RGBA')
        canvas=Image.new('RGB',im.size,'white')
        canvas.paste(rgba,mask=rgba.getchannel('A'))
        return canvas.resize((96,96))

def local_checks(page,prs,slide,p):
    flags=[]
    def issue(name,expected,actual):
        flags.append(dict(field=name,expected=expected,actual=actual))
    W,H=prs.slide_width/12700,prs.slide_height/12700
    if max(abs(W-page.rect.width),abs(H-page.rect.height))>1:
        issue('canvas',[W,H],list(page.rect)[2:])
    words=page.get_text('words')
    def inside(box):
        return norm(' '.join(z[4] for z in words if pdf.Point((z[0]+z[2])/2,(z[1]+z[3])/2) in box))
    for k,lines in [('title',[p['title']]),('body',p['body'])]:
        ph=slide.placeholders[p[k+'_idx']]
        got=inside(rect(ph))
        pos=0
        for v in lines:
            i=got.find(norm(v),pos)
            if i<0:issue(k,v,got[:240])
            else:pos=i+len(norm(v))
    if 'table' in p:
        sh=next(s for s in slide.shapes if s.has_table)
        table=sh.table
        y=sh.top
        for i,row in enumerate(table.rows):
            x=sh.left
            for j,col in enumerate(table.columns):
                box=pdf.Rect(x/12700,y/12700,(x+col.width)/12700,(y+row.height)/12700)
                expected=str(p['table'][i][j])
                got=inside(box)
                if got!=norm(expected):issue(f'table[{i+1},{j+1}]',expected,got)
                x+=col.width
            y+=row.height
    if 'crop' in p:
        pic=next(s for s in slide.shapes if s.shape_type==13)
        area=rect(pic)
        imgs=[v for v in page.get_image_info() if max(abs(a-b) for a,b in zip(v['bbox'],area))<=2]
        if not imgs:issue('figure.position',list(area),'no image within 2pt')
        else:
            pix=page.get_pixmap(clip=area,matrix=pdf.Matrix(2,2),alpha=False)
            delta=ImageChops.difference(thumb(pic.image.blob),thumb(pix.tobytes('png')))
            mae=sum(ImageStat.Stat(delta).mean)/3
            if mae>12:issue('figure.appearance','mean RGB difference <=12',round(mae,2))
    if p.get('caption'):
        shape=next((s for s in slide.shapes if s.has_text_frame and s.text==p['caption']),None)
        if shape is None or norm(p['caption']) not in inside(rect(shape)):
            issue('caption',p['caption'],'not in caption box')
    return flags
