"""python matrix.py SOURCE MATRIX_PLAN NEW_DIR"""
import json,sys,warnings,math,statistics
from pathlib import Path
from xml.etree import ElementTree as ET
import matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as plt,colors,font_manager
import numpy as np
from PIL import Image,ImageOps
from source import read,sha

def save(p,v):p.write_text(json.dumps(v,indent=2,ensure_ascii=False,allow_nan=False),'utf8')
def load(p):return json.loads(Path(p).read_text('utf-8-sig'))
def ranks(a):
    order=sorted(range(len(a)),key=a.__getitem__)
    rank=[0]*len(a);i=0
    while i<len(a):
        j=i+1
        while j<len(a) and a[order[j]]==a[order[i]]:j+=1
        for pos in order[i:j]:rank[pos]=(i+j+1)/2
        i=j
    return rank

def cells(path,c):
    rows,info=read(path,c)
    cols=c['columns'];method=c['method']
    if method not in ('pearson','spearman'):raise ValueError('method')
    if not 2<=len(cols)<=8 or len(set(cols))!=len(cols) or not set(cols)<=set(info['columns']):raise ValueError('choose 2 to 8 unique columns')
    data={k:{} for k in cols};missing=[]
    for i,row in enumerate(rows,2):
        for k in cols:
            s='' if row[k] is None else str(row[k]).strip()
            if not s or s in c.get('missing',{}).get(k,[]):
                missing.append([i,k,s,'missing']);continue
            try:
                z=float(s)
                if not math.isfinite(z):raise ValueError
            except ValueError:
                missing.append([i,k,s,'invalid']);continue
            data[k][i]=z
    values=[]
    for i,k in enumerate(cols):
        for j,l in enumerate(cols[:i+1]):
            ids=sorted(data[k].keys() & data[l].keys())
            x=[data[k][p] for p in ids];y=[data[l][p] for p in ids]
            v=None;issue=None
            if len(ids)<3:issue='fewer than three pairs'
            elif len(set(x))<2 or len(set(y))<2:issue='constant'
            else:
                if method=='spearman':x,y=ranks(x),ranks(y)
                v=float(np.corrcoef(x,y)[0,1])
                if not math.isclose(v,statistics.correlation(x,y),abs_tol=1e-10):raise ValueError('coefficient disagreement')
            values.append(dict(i=i,j=j,a=k,b=l,n=len(ids),records=ids,value=v,issue=issue))
    return dict(meta=info,missing=missing,cells=values)

def label(cell):
    v=cell['value']
    return ('NA' if v is None else f'{v:+.2f}')+'\nn='+str(cell['n'])
def fill(cell):
    v=cell['value']
    return '#e8edf0' if v is None else colors.to_hex(mpl.colormaps['RdBu']((1+v)/2))
def verify(src,out):
    out=Path(out);c=load(out/'matrix_plan.json')
    r=cells(src,c)
    if json.loads(json.dumps(r))!=load(out/'pairs.json'):raise ValueError('source or pair ledger changed')
    svg=ET.parse(out/'matrix.svg').getroot()
    for z in r['cells']:
        key=str(z['i'])+'_'+str(z['j'])
        patch=svg.find(".//*[@id='cell_"+key+"']/{*}path")
        text=svg.find(".//*[@id='label_"+key+"']")
        if patch is None or fill(z) not in patch.get('style','').lower():raise ValueError('fill mismatch '+key)
        if text is None or ''.join(text.itertext()).replace(' ','').replace('\n','')!=label(z).replace('\n',''):raise ValueError('label mismatch '+key)
    with Image.open(out/'matrix.png') as im:
        im.load()
        if min(im.info.get('dpi',(0,0)))<299.9:raise ValueError('raster resolution')
        gray=ImageOps.grayscale(im)
        box=gray.point(lambda p:255 if p<220 else 0).getbbox()
        if not box or min(box[0],box[1],im.width-box[2],im.height-box[3])<2:raise ValueError('edge or empty')
    return dict(checked=len(r['cells']),omitted_cells=sum(v['value'] is None for v in r['cells']),
                hashes={f:sha(out/f) for f in ['matrix.svg','matrix.pdf','matrix.png','pairs.json']})

def main(src,plan,out):
    c=load(plan);r=cells(src,c)
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    save(out/'matrix_plan.json',c);save(out/'pairs.json',r)
    names=[c['labels'][k] for k in c['columns']]
    if len(set(names))!=len(names):raise ValueError('labels must distinguish variables')
    n=len(names);side=max(4.7,n*.82+1.5)
    font=c.get('font','DejaVu Sans')
    font_manager.findfont(font_manager.FontProperties(family=[font]),fallback_to_default=False)
    with warnings.catch_warnings(),mpl.rc_context({'svg.fonttype':'none','pdf.fonttype':42,'font.size':9,
             'font.family':font,'text.parse_math':False,'axes.unicode_minus':False}):
        warnings.filterwarnings('error',message='Glyph .*missing.*')
        fig,ax=plt.subplots(figsize=(side+.6,side),layout='constrained')
        try:
            ax.set(xlim=(0,n),ylim=(n,0),aspect='equal')
            ax.spines[:].set_visible(False)
            ax.tick_params(length=0,pad=5)
            ax.set_xticks(np.arange(n)+.5,names,rotation=35,ha='right')
            ax.set_yticks(np.arange(n)+.5,names)
            ax.set_title(c['title'],loc='left',weight='bold',pad=14)
            for z in r['cells']:
                i,j=z['i'],z['j'];key=str(i)+'_'+str(j)
                color=fill(z)
                ax.add_patch(plt.Rectangle((j,i),1,1,fc=color,ec='white',lw=1.5,gid='cell_'+key))
                lum=sum(w*(u/12.92 if u<=.04045 else ((u+.055)/1.055)**2.4) for w,u in zip([.2126,.7152,.0722],colors.to_rgb(color)))
                ax.text(j+.5,i+.5,label(z),ha='center',va='center',color='white' if lum<.179 else 'black',gid='label_'+key)
            bar=fig.colorbar(mpl.cm.ScalarMappable(norm=colors.Normalize(-1,1),cmap='RdBu'),ax=ax,shrink=.68,ticks=[-1,-.5,0,.5,1])
            bar.set_label('Pearson r' if c['method']=='pearson' else 'Spearman rho')
            for ext in ['png','svg','pdf']:fig.savefig(out/('matrix.'+ext),dpi=360)
        finally:plt.close(fig)
    with Image.open(out/'matrix.png') as im:
        g=ImageOps.grayscale(im);g.thumbnail((800,700));g.save(out/'gray.png')
    note=c['title']+'\n'+c['basis']+'\n'+c['method']+' correlations, pairwise complete observations. Labels give coefficient and pair count. Gray NA means fewer than three pairs or constant input. No significance tests. Source: '+Path(src).name
    (out/'caption.txt').write_text(note+'\n','utf8')
    audit=verify(src,out);save(out/'audit.json',audit);return audit
if __name__=='__main__':print(main(*sys.argv[1:]))
