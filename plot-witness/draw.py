"""python draw.py SOURCE PLAN.json NEW_DIR"""
import json,sys,warnings,platform
from pathlib import Path
from datetime import date
import numpy as np
import matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as plt, font_manager
from matplotlib.ticker import FuncFormatter,MaxNLocator
from source import sha,read,prepare
from verify import check

COLORS=['#106DA4','#B3450D','#007761','#823E88','#745014','#313643']
SHAPES=['o','^','s','D','P','X']
def save(p,v):p.write_text(json.dumps(v,indent=2,ensure_ascii=False,allow_nan=False),'utf8')

def draw(path,plan,out):
    c=json.loads(Path(plan).read_text('utf-8-sig'))
    data,info=read(path,c)
    ledger,good,levels=prepare(data,info,c)
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    save(out/'plan.json',c);save(out/'rows.json',ledger)
    w,h=c.get('mm',[155,105]);dpi=c.get('dpi',360);size=c.get('pt',9)
    if min(w,h)<=0 or dpi<300 or size<7:raise ValueError('check format requirements')
    kind=c['kind'];dist=kind=='distribution';time=kind=='time'
    if (dist or time) and c.get('xlog'):raise ValueError('non-numerical x')
    font=c.get('font','DejaVu Sans')
    font_manager.findfont(font_manager.FontProperties(family=[font]),fallback_to_default=False)
    style={'font.family':font,'font.size':size,'axes.labelsize':size,'axes.titlesize':size+2,
        'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#647585',
        'axes.linewidth':.75,'text.color':'#192E42','axes.labelcolor':'#192E42',
        'xtick.color':'#30465B','ytick.color':'#30465B','axes.unicode_minus':True,
        'pdf.fonttype':42,'svg.fonttype':'path','svg.hashsalt':'pw','text.parse_math':False}
    with mpl.rc_context(style),warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        fig,ax=plt.subplots(figsize=(w/25.4,h/25.4),dpi=100,layout='constrained')
        try:
            ax.set_axisbelow(True);ax.grid(axis='y',color='#D8E1EA',linewidth=.65)
            ax.tick_params(length=3)
            ax.set_title(c['title'],loc='left',weight='bold',pad=12)
            ax.set_ylabel(c['ylabel'],labelpad=6);ax.set_xlabel(c['xlabel'],labelpad=6)
            if c.get('xlog'):ax.set_xscale('log')
            if c.get('ylog'):ax.set_yscale('log')
            groups=[];ticks=[];rng=np.random.default_rng(c.get('seed',19))
            for i,g in enumerate(levels):
                rows=[r for r in good if r['group']==g]
                if time:rows.sort(key=lambda r:r['x'])
                y=np.array([r['y'] for r in rows])
                x=i+rng.uniform(-.15,.15,len(rows)) if dist else np.array([r['x'] for r in rows])
                color=COLORS[i];marker=SHAPES[i]
                label=f'{g} (n={len(rows)})'
                if time:
                    full=sorted([r for r in ledger if r['group']==g and 'x' in r],key=lambda r:r['x'])
                    ax.plot([r['x'] for r in full],[np.nan if r['issues'] else r['y'] for r in full],color=color,lw=1.1)
                points=ax.scatter(x,y,s=c.get('area',20),color=color,marker=marker,edgecolors='white',
                                  linewidths=.35,alpha=.78,zorder=3,label=label)
                points.set_gid('observations_'+str(i))
                entry=dict(group=g,n=len(rows),color=color,marker=marker,rows=[r['row'] for r in rows])
                if dist:
                    ticks.append(g+'\nn='+str(len(rows)))
                    lo,mid,hi=np.quantile(y,[.25,.5,.75])
                    entry.update(q1=lo,median=mid,q3=hi)
                    if len(y)>1:ax.vlines(i+.25,lo,hi,color='#203649',lw=2.4,zorder=4)
                    ax.scatter(i+.25,mid,marker='D',s=26,color='white',edgecolor='#203649',lw=1.3,zorder=5)
                entry['x']=x.tolist();entry['y']=y.tolist()
                groups.append(entry)
            if dist:
                ax.set_xticks(range(len(ticks)),ticks);ax.set_xlim(-.48,len(ticks)-.48)
            elif c.get('group'):
                ax.legend(loc='upper center',bbox_to_anchor=(.5,-.24),ncol=min(3,len(levels)),frameon=False,handletextpad=.2,columnspacing=.8)
            if time:
                ax.xaxis.set_major_locator(MaxNLocator(nbins=3,integer=True))
                ax.xaxis.set_major_formatter(FuncFormatter(lambda x,_:date.fromordinal(int(x)).isoformat() if 1<=x<=3652059 else ''))
            ax.margins(y=.10,x=.07)
            fig.canvas.draw()
            fig.set_layout_engine('none')
            info.update(mm=[w,h],dpi=dpi,groups=groups,kind=kind,axes=list(ax.get_position().bounds),
                        xlim=list(ax.get_xlim()),ylim=list(ax.get_ylim()),font=font,
                        software=[platform.python_version(),mpl.__version__,np.__version__])
            for ext in ['svg','pdf','png']:fig.savefig(out/('figure.'+ext),dpi=dpi,facecolor='white')
            info['warnings']=sorted(set(str(m.message) for m in caught))
        finally:plt.close(fig)
    note={'distribution':'Horizontal jitter separates observations. Open diamonds mark medians. Dark segments span Q1 to Q3 (linear quantiles), not confidence intervals.',
          'scatter':'One marker per complete observation. Coincident points may overlap. No fitted model.',
          'time':'Lines follow ISO dates within series. Recorded missing outcomes break lines. Unrecorded dates are not observations.'}[kind]
    cap=[c['title'],c['purpose'],c['xlabel']+' / '+c['ylabel'],note,
         'Included '+str(info['used'])+' of '+str(len(data))+'. Exclusion flags (may overlap): '+str(info['issues']),
         'Identical rows flagged and retained if otherwise eligible: '+str(info['duplicates_flagged']),
         'Source: '+info['source']+' · '+c['basis']]
    for dim in 'xy':
        if c.get(dim+'log'):cap.append(dim+' axis: log10')
    for i,g in enumerate(groups):
        cap.append(f"{g['group']} · n={g['n']} · {g['color']} · marker {g['marker']}")
    (out/'caption.txt').write_text('\n'.join(cap)+'\n','utf8')
    save(out/'mapping.json',info)
    report=check(path,out)
    save(out/'audit.json',report)
    if report['issues']:raise ValueError(str(report['issues']))
    return report
if __name__=='__main__':print(draw(*sys.argv[1:]))
