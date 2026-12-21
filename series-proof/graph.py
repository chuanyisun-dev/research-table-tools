"""Explicit layouts for series-proof. Coordinates in final SVG user units."""
from series import X,need,identifier,emit,load_asset,color,read,sha
from pathlib import Path
from math import hypot,isfinite
import json,sys,copy

def build(plan,out):
    p=read(plan);root=Path(plan).resolve().parent
    s=p['style'];ink=color(s['ink']);bg=color(s['background'])
    fs,side,sw=[s[k] for k in ('font_px','icon_px','stroke_px')]
    need(0<sw<fs<side and ink.lower()!=bg.lower() and s['font'].strip(),'style')
    loaded={}
    for key,a in p['assets'].items():
        path=(root/a['file']).resolve()
        need(root in path.parents,'stage a local copy of approved assets')
        loaded[identifier(key)]=load_asset(path,a['sha256'])
    result={};manifest=copy.deepcopy(p)
    for f in manifest['figures']:
        fid=identifier(f['id']);w,h=f['size'];nodes=f['nodes']
        need(fid.lower() not in result and all(type(v)==int and 0<v<=16384 for v in [w,h]),'canvas')
        need(len(nodes)==f['count']>0,'count')
        loc={identifier(n['id']):n['center'] for n in nodes}
        need(len(loc)==len(nodes),'duplicate node')
        def point(pair,r=0):
            x,y=pair
            need(all(isfinite(u) for u in pair) and r<=x<=w-r and r<=y<=h-r,'bounds')
            return x,y
        for n in nodes:point(n['center'],side/2)
        if f['direction']!='fixed':
            axis,sign={'LR':(0,1),'RL':(0,-1),'TB':(1,1),'BT':(1,-1)}[f['direction']]
            order=f['spine']
            need(len(order)>=2 and all(sign*(loc[b][axis]-loc[a][axis])>0 for a,b in zip(order,order[1:])),'spine direction')
        svg=X.Element('svg',xmlns='http://www.w3.org/2000/svg',width=str(w),height=str(h),viewBox=f'0 0 {w} {h}')
        emit(svg,'rect',width=w,height=h,fill=bg,id='background')
        def place(g,key,box):
            x,y,bw,bh=box
            point([x,y]);point([x+bw,y+bh]);need(min(bw,bh)>0,'box')
            kind,data=loaded[key]
            attrs=dict(x=x,y=y,width=bw,height=bh,preserveAspectRatio='xMidYMid meet')
            if kind=='png':emit(g,'image',href=data,**attrs)
            else:
                el=copy.deepcopy(data);el.attrib.update({k:str(v) for k,v in attrs.items()});g.append(el)
        if f.get('underlay'):
            place(emit(svg,'g',id='underlay'),f['underlay'],[0,0,w,h])
        def title(g,anchor,lines):
            x,y=point(anchor)
            need(lines and all(t.strip() and '\n' not in t for t in lines),'labels')
            for i,t in enumerate(lines):
                emit(g,'text',x=x,y=y+i*1.28*fs,font_family=s['font'],font_size=fs,fill=ink,text_anchor='middle').text=t
        ids=set()
        for e in f['edges']:
            eid=identifier(e['id']);need(eid not in ids,'duplicate edge');ids.add(eid)
            a,b=e['from'],e['to'];kind=e['kind']
            need(kind in ['arrow','plain','inhibit','both'],'edge kind')
            pts=[loc[a]]+[point(v,3*sw) for v in e.get('via',[])]+[loc[b]]
            need(all(hypot(q[0]-r[0],q[1]-r[1])>sw for q,r in zip(pts,pts[1:])),'zero edge')
            shade=color(e.get('ink',ink))
            g=emit(svg,'g',id='edge-'+eid,data_from=a,data_to=b,data_kind=kind,fill=shade)
            for k,j,head in [(0,1,'arrow' if kind=='both' else 'plain'),(-1,-2,'arrow' if kind=='both' else kind)]:
                x,y=pts[k];dx,dy=pts[j][0]-x,pts[j][1]-y;L=hypot(dx,dy);u,v=dx/L,dy/L
                pad=side/2/max(abs(u),abs(v))+sw
                delta=4*sw if head=='arrow' else 0
                need(L>pad+delta+sw,'short route')
                x+=pad*u;y+=pad*v
                bx,by=pts[k]=(x+delta*u,y+delta*v)
                if head!='plain':
                    l,t=point((bx-2*sw*v,by+2*sw*u));r,z=point((bx+2*sw*v,by-2*sw*u))
                    if head=='arrow':emit(g,'polygon',points=f'{x},{y} {l},{t} {r},{z}')
                    else:emit(g,'line',x1=l,y1=t,x2=r,y2=z,stroke=shade,stroke_width=sw)
            for (x,y),(xx,yy) in zip(pts,pts[1:]):
                for name,(cx,cy) in loc.items():
                    dx,dy=xx-x,yy-y
                    k=max(0,min(1,((cx-x)*dx+(cy-y)*dy)/(dx*dx+dy*dy)))
                    need(hypot(x+k*dx-cx,y+k*dy-cy)>=side/2,'route crosses '+name)
            emit(g,'polyline',points=' '.join(f'{x},{y}' for x,y in pts),fill='none',stroke=shade,stroke_width=sw,stroke_linejoin='round',stroke_dasharray=f'{3*sw} {2*sw}' if e.get('dashed') else 'none')
            if 'lines' in e:title(g,e['label'],e['lines'])
        for n in nodes:
            key=n['asset'];role=n['role'];x,y=n['center']
            need(p['roles'][role]==key,'role mismatch')
            g=emit(svg,'g',id='stage-'+n['id'],data_asset=key,data_role=role)
            place(g,key,[x-side/2,y-side/2,side,side])
            title(g,n['label'],n['lines'])
        for i,n in enumerate(f.get('notes',[])):title(emit(svg,'g',id='note-'+str(i)),n['label'],n['lines'])
        raw=X.tostring(svg,encoding='utf-8',xml_declaration=True)
        f['sha256']=sha(raw);result[fid.lower()]=(fid,raw)
    need(result,'no figures')
    d=Path(out);d.mkdir(parents=True,exist_ok=False)
    for fid,raw in result.values():(d/(fid+'.svg')).write_bytes(raw)
    (d/'mapping.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),'utf8')

if __name__=='__main__':build(*sys.argv[1:])
