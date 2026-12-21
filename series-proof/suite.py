"""Build a branch, feedback and a second state; test source lock and replacements."""
import copy,json,sys
from pathlib import Path
from graph import build
from guard import check
from series import need,sha,read
from preview import preview
from demo import demo

def run(path,channel=None):
    d=Path(path);demo(d)
    p=read(d/'initial.json')
    def node(i,x,y,key='probe'):
        return dict(id=i,asset=key,role='sensor' if key=='probe' else 'compute',center=[x,y],label=[x,y+73],lines=[i])
    def edge(i,a,b,k='arrow',**kw):return dict(id=i,**{'from':a,'to':b},kind=k,**kw)
    f=dict(id='Branch',direction='LR',spine=['Input','Filter','Output'],size=[860,480],count=4,
        nodes=[node('Input',110,213),node('Filter',420,110,'chip'),node('Control',420,327,'chip'),node('Output',740,213)],
        edges=[edge('a','Input','Filter'),edge('b','Input','Control','plain'),edge('c','Filter','Output'),
        edge('d','Control','Output','inhibit'),edge('e','Output','Input',via=[[740,38],[110,38]],dashed=True,lines=['Feedback'],label=[420,28])])
    g=dict(id='Vertical',direction='TB',spine=['Read','Write'],size=[420,420],count=2,
        nodes=[node('Read',110,100),node('Write',110,303,'chip')],edges=[edge('sync','Read','Write','both')])
    for n in g['nodes']:n['label']=[267,n['center'][1]+7]
    p['figures']=[f,g]
    def make(name,q):
        src=d/(name+'.json');src.write_text(json.dumps(q,indent=2),'utf8')
        build(src,d/name)
        need(not preview(d/name,channel),'visual collision')
        check(src,d/name)
    make('base',p)
    q=copy.deepcopy(p);q['figures'][0]['nodes'][1]['lines']=['Phase II']
    make('next',q)
    for ext in ('svg','png'):
        for i in ('Branch','Vertical'):
            same=(d/'base'/(i+'.'+ext)).read_bytes()==(d/'next'/(i+'.'+ext)).read_bytes()
            need(same==(i=='Vertical'),'replacement spill')
    try:check(d/'base.json',d/'next')
    except ValueError:print('source drift blocked')
    else:raise AssertionError()
    for k in ('spine','role','route'):
        q=copy.deepcopy(p);branch=q['figures'][0]
        if k=='spine':branch['direction']='RL'
        if k=='role':branch['nodes'][0]['asset']='chip'
        if k=='route':branch['edges'][4]['via']=[[420,110]]
        src=d/(k+'.json');src.write_text(json.dumps(q),'utf8')
        try:build(src,d/k)
        except ValueError as e:print(k,'blocked',e)
        else:raise AssertionError(k)
    svg=d/'base/Branch.svg';raw=svg.read_bytes()
    for a,b in [(b'data-from="Output"',b'data-from="Input"'),(b'>Filter<',b'><'),(b'font-size="22"',b'font-size="12"'),(b'data-asset="probe"',b'data-asset="chip"')]:
        need(a in raw,'fixture')
        try:
            svg.write_bytes(raw.replace(a,b,1));check(d/'base.json',d/'base')
        except ValueError as e:print('tamper blocked',e)
        else:raise AssertionError(a)
        finally:svg.write_bytes(raw)
    print('replacement isolation PASS')
if __name__=='__main__':run(*sys.argv[1:])
