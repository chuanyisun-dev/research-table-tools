"""Compile approved linear figure plans. Python 3.10+, no external packages."""
import base64, hashlib, json, re, sys
from pathlib import Path
import xml.etree.ElementTree as X

def need(ok,why):
    if not ok: raise ValueError(why)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def read(p):
    return json.loads(Path(p).read_text('utf-8-sig'))

def emit(parent,tag,**attrs):
    return X.SubElement(parent,tag,{k.replace('_','-'):str(v) for k,v in attrs.items()})

def identifier(x):
    need(re.fullmatch('[A-Za-z][A-Za-z0-9_-]*',x),'invalid ID')
    return x

def color(s):
    need(re.fullmatch('#[0-9A-Fa-f]{6}',s),'color')
    return s

def load_asset(path,expected):
    raw=path.read_bytes()
    need(sha(raw)==expected,'asset hash '+path.name)
    if raw.startswith(b'\x89PNG\r\n\x1a\n'):
        return ('png','data:image/png;base64,'+base64.b64encode(raw).decode())
    # Import simple local vector primitives only. No external resources or executable elements.
    root=X.fromstring(raw)
    tags='svg g path rect circle ellipse line polygon polyline'.split()
    attrs='viewBox x y width height cx cy r rx ry x1 y1 x2 y2 points d transform fill stroke stroke-width stroke-linecap stroke-linejoin opacity fill-rule'.split()
    for node in root.iter():
        node.tag=node.tag.split('}')[-1]
        need(node.tag in tags and not (node.text or '').strip(),'unsupported asset element')
        node.attrib.pop('id',None)
        for k,v in node.attrib.items():
            need(k in attrs and not re.search(r'url|[\\;{}]',v,re.I),'unsafe or unsupported attribute')
    need(root.tag=='svg' and len(root.get('viewBox','').split())==4,'asset viewBox')
    return ('svg',root)

def compile_plan(plan,dest):
    p=read(plan)
    base=Path(plan).resolve().parent
    s=p['style']
    font=s['font']
    need(font.strip() and not re.search(r'[<>{};]',font),'font')
    ink=color(s['ink'])
    bg=color(s['background'])
    size=s['font_px'];stroke=s['stroke_px']
    need(ink!=bg and 0<stroke<size,'style')
    assets={}
    for key,a in p['assets'].items():
        identifier(key)
        assets[key]=load_asset(base/a['file'],a['sha256'])
    out=Path(dest); need(not out.exists(),'use new output directory')
    files={};log=[]
    for fig in p['figures']:
        fid=identifier(fig['id'])
        need(fid.lower() not in {k.lower() for k in files},'duplicate figure')
        w,h=fig['size'];nodes=fig['nodes'];n=len(nodes)
        need(n==fig['count'] and n>0 and all(type(v)==int and v>0 for v in (w,h)),'node count or size')
        axis=fig['direction']
        need(axis in ['LR','RL','TB','BT'],'direction')
        horizontal=axis in ['LR','RL']
        reverse=axis in ['RL','BT']
        ids=[identifier(a['id']) for a in nodes]
        need(len(set(ids))==n,'duplicate stage')
        need(fig['edges']==[[a,b] for a,b in zip(ids,ids[1:])],'not the declared chain')
        root=X.Element('svg',xmlns='http://www.w3.org/2000/svg',width=str(w),height=str(h),viewBox=f'0 0 {w} {h}')
        emit(root,'rect',width=w,height=h,fill=bg,id='background')
        line=emit(root,'g',id='links',fill=ink)
        step=(w if horizontal else h)/n
        side=s['icon_px']
        need(side>0 and step>side+10*stroke,'crowding')
        centers=[];records=[]
        for j,item in enumerate(nodes):
            a=item['asset'];role=item['role']
            need(p['roles'][role]==a and a in assets,'role mismatch '+item['id'])
            lines=item['lines']
            need(lines and all(x.strip() and '\n' not in x for x in lines),'label')
            u=step*((n-j if reverse else j+1)-.5)
            x,y=(u,h/2-size) if horizontal else (w*.22,u)
            need(x-side/2>=0 and y-side/2>=0 and x+side/2<=w and y+side/2<=h,'icon bounds')
            centers.append((x,y))
            g=emit(root,'g',id='stage-'+item['id'],data_asset=a,data_role=role)
            kind,data=assets[a]
            box=dict(x=x-side/2,y=y-side/2,width=side,height=side,preserveAspectRatio='xMidYMid meet')
            if kind=='png':
                emit(g,'image',href=data,**box)
            else:
                clone=X.fromstring(X.tostring(data))
                clone.attrib.update({k:str(v) for k,v in box.items()})
                g.append(clone)
            tx=x if horizontal else x+side/2+size
            ty=y+side/2+size*1.4 if horizontal else y+size*(.34-.65*(len(lines)-1))
            need(ty-size>=0 and ty+size*(1.3*(len(lines)-1)+.3)<=h,'label bounds')
            if not horizontal:need(len(lines)*size*1.3<step,'label crowding')
            for k,label in enumerate(lines):
                emit(g,'text',x=tx,y=ty+k*size*1.3,fill=ink,font_family=font,font_size=size,
                     text_anchor='middle' if horizontal else 'start').text=label
            records.append(dict(stage=item['id'],asset=a,role=role,center=[x,y],lines=lines))
        for j,((x,y),(xx,yy)) in enumerate(zip(centers,centers[1:])):
            dx,dy=(xx-x)/step,(yy-y)/step
            pad=side/2+2*stroke
            tipx,tipy=xx-dx*pad,yy-dy*pad
            bx,by=tipx-dx*4*stroke,tipy-dy*4*stroke
            emit(line,'line',id='edge-'+str(j),x1=x+dx*pad,y1=y+dy*pad,x2=bx,y2=by,stroke=ink,stroke_width=stroke)
            emit(line,'polygon',points=f'{tipx},{tipy} {bx+dy*2*stroke},{by-dx*2*stroke} {bx-dy*2*stroke},{by+dx*2*stroke}')
        raw=X.tostring(root,encoding='utf-8',xml_declaration=True)
        files[fid]=raw
        log.append(dict(id=fid,sha256=sha(raw),stages=records,direction=axis,edges=fig['edges']))
    need(log,'no figures')
    out.mkdir(parents=True)
    for k,v in files.items():(out/(k+'.svg')).write_bytes(v)
    (out/'mapping.json').write_text(json.dumps(dict(style=s,roles=p['roles'],assets=p['assets'],figures=log),ensure_ascii=False,indent=2),'utf8')

if __name__=='__main__':compile_plan(*sys.argv[1:])

