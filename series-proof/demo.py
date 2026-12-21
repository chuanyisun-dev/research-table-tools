"""Synthetic example only. No model invocation."""
import sys,json,copy
from pathlib import Path
from series import compile_plan,sha,read,need

def demo(root):
    d=Path(root);d.mkdir()
    p=dict(style=dict(font="Arial",font_px=22,stroke_px=3,icon_px=86,ink="#153A4D",background="#FFFFFF"),
           roles=dict(sensor="probe",compute="chip"),assets={},figures=[])
    for key,svg in [('probe','<circle cx="50" cy="50" r="43" fill="#007F75"/><circle cx="50" cy="50" r="19" fill="white"/>'),
                    ('chip','<rect x="9" y="9" width="82" height="82" rx="12" fill="#314CA3"/><path d="M24 50 H76 M50 24 V76" stroke="white" stroke-width="8"/>')]:
        f=d/(key+'.svg')
        f.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'+svg+'</svg>','utf8')
        p['assets'][key]=dict(file=f.name,sha256=sha(f.read_bytes()))
    for direction in ['LR','RL','TB','BT']:
        p['figures'].append(dict(id='Fig'+direction,direction=direction,count=2,
            size=[600,240] if direction in ('LR','RL') else [420,340],
            nodes=[dict(id="first",role="sensor",asset="probe",lines=["Sensor A"]),
                   dict(id="last",role="compute",asset="chip",lines=["Process"])],edges=[['first','last']]))
    def make(q,name):
        f=d/(name+'.json')
        f.write_text(json.dumps(q,indent=2),'utf8')
        compile_plan(f,d/name)
    make(p,'initial')
    q=copy.deepcopy(p)
    q['figures'][0]['nodes'][0]['lines']=['Sensor B']
    make(q,'update')
    diff=[f.name for f in (d/'initial').glob('*.svg') if f.read_bytes()!=(d/'update'/f.name).read_bytes()]
    need(diff==['FigLR.svg'],'unintended changes')
    print('changed:',diff)
    for f in read(d/'initial/mapping.json')['figures']:
        a,b=[v['center'] for v in f['stages']]
        vec=[(x>y)-(x<y) for x,y in zip(b,a)]
        need(vec=={'LR':[1,0],'RL':[-1,0],'TB':[0,1],'BT':[0,-1]}[f['direction']],'orientation')
    print('all four orientations verified')
    for k in ['count','asset','edge','hash','size','duplicate']:
        q=copy.deepcopy(p);f=q['figures'][0]
        if k=='count':f['count']=3
        if k=='asset':f['nodes'][0]['asset']='chip'
        if k=='edge':f['edges'][0].reverse()
        if k=='hash':q['assets']['chip']['sha256']='0'*64
        if k=='size':f['size']=[80,240]
        if k=='duplicate':q['figures'][1]['id']=f['id']
        try:make(q,k)
        except ValueError as e:print(k,'blocked',e)
        else:raise AssertionError(k)
    p['figures'][0]['nodes'][0]['lines']=['Unbreakable'*6]
    make(p,'overflow')
if __name__=='__main__':demo(sys.argv[1])

