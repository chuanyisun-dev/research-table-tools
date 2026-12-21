"""Compare graph output to a separately reviewed source lock. No file writes."""
from series import X,read,need,sha
from pathlib import Path
from collections import Counter
import struct,sys

def check(plan,folder,png=True):
    d=Path(folder);lock=read(plan);m=read(d/'mapping.json')
    for k in ('roles','style','assets'):need(m[k]==lock[k],k+' drift')
    need(len(lock['figures'])==len(m['figures']),'missing figure')
    for orig,f in zip(lock['figures'],m['figures']):
        fid=f['id'];path=d/(fid+'.svg')
        need(path.resolve().parent==d.resolve(),'path')
        need({k:v for k,v in f.items() if k!='sha256'}=={k:v for k,v in orig.items() if k!='sha256'},fid+' source drift')
        root=X.fromstring(path.read_bytes())
        need([int(root.get(k)) for k in ('width','height')]==f['size'],'dimensions')
        for e in root.iter():e.tag=e.tag.split('}')[-1]
        ids=[e.get('id') for e in root.iter() if e.get('id')]
        need(len(ids)==len(set(ids)),'id collision')
        stages=[e for e in root if e.get('data-role') is not None]
        need(len(stages)==f['count'],'stage count')
        for n,g in zip(f['nodes'],stages):
            need([g.get(k) for k in ('id','data-asset','data-role')]==['stage-'+n['id'],n['asset'],n['role']],'binding')
            need(g[0].tag in ('svg','image'),'editable stage')
            need([t.text for t in g.findall('text')]==n['lines'],'text mismatch')
        edges=[e for e in root if e.get('data-from')]
        need(len(edges)==len(f['edges']),'edge count')
        for e,g in zip(f['edges'],edges):
            need([g.get(k) for k in ('id','data-from','data-to','data-kind')]==['edge-'+e['id'],e['from'],e['to'],e['kind']],'direction')
            need(len(g.findall('polygon'))=={'arrow':1,'both':2}.get(e['kind'],0) and len(g.findall('line'))==int(e['kind']=='inhibit'),'head')
        for t in root.iter('text'):
            need([t.get(k) for k in ('font-family','font-size','fill')]==[str(m['style'][k]) for k in ('font','font_px','ink')],'type drift')
        need(sha(path.read_bytes())==f['sha256'],'changed SVG')
        if png:
            b=path.with_suffix('.png').read_bytes()
            need(b.startswith(b'\x89PNG\r\n\x1a\n') and list(struct.unpack('>II',b[16:24]))==f['size'] and b[-8:-4]==b'IEND','PNG dimensions or truncation')
        print(fid,dict(Counter(n['asset'] for n in f['nodes'])),len(edges),'edges')

if __name__=='__main__':check(*sys.argv[1:])
