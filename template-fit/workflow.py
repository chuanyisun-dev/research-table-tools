"""Build or resume an offline template migration. Retain evidence for each page."""
from pathlib import Path
import sys
from fit import adapt,audit,Presentation
from inspect_render import verify
from evidence import get,put,sha,norm,validate,pdf


def finish(paper,template,folder,export=None):
    d=Path(folder);deck=d/'talk.pptx';plan=d/'plan.json'
    binding=get(d/'binding.json')
    for name,path in [('paper',paper),('template',template),('plan',plan),('deck',deck)]:
        if binding[name]!=sha(path):raise ValueError('changed input: '+name)
    cfg=get(plan)
    if cfg.get('starting_sha256') and cfg['starting_sha256']!=get(d/'starting.json')['source']:
        raise ValueError('starting inventory mismatch')
    with pdf.open(paper) as doc:proof=validate(doc,cfg)
    audit(template,d)
    flagged=verify(d,export)
    link=get(d/'inheritance.json');render=get(d/'render.json')
    prs=Presentation(deck)
    pages=[]
    for i,p in enumerate(cfg['slides']):
        slide=prs.slides[i];exported=render['pages'][i]
        issues=[]
        notes=norm(slide.notes_slide.notes_text_frame.text)
        for line in [p['limit'],*proof[i]['locations'],str(p['seconds'])+' s']:
            if norm(line) not in notes:issues.append('missing note: '+line)
        if exported['page'] in flagged:issues.append('inspect render.json')
        if 'table' in p:
            table=next(z.table for z in slide.shapes if z.has_table)
            if [[c.text for c in r.cells] for r in table.rows]!=[[str(c) for c in r] for r in p['table']]:
                issues.append('edited table')
        pages.append(dict(page=i+1,title=p['title'],role=p.get('role'),from_pages=p.get('from_pages'),
            change=p.get('change'),sources=proof[i]['locations'],seconds=p['seconds'],limit=p['limit'],
            master=p.get('master',0),layout_index=p['layout'],layout=link[i]['layout'],
            inheritance=link[i]['layout_master_theme'],fonts=exported['fonts'],min_pt=exported['min_pt'],
            issues=issues,regions=exported['regions'],png_sha256=sha(d/f'page-{i+1:02}.png')))
    review=[p['page'] for p in pages if p['issues']]
    put(d/'handoff.json',dict(version='2.0',review=review,visual_review='pending',
        inputs={k:binding[k] for k in ('paper','template','plan','deck')},pdf=render['pdf'],
        start=cfg.get('starting_sha256'),pages=pages))
    print('Automated flags:',review,'Visual inspection required for all pages')
    return review

def run(paper,template,start,plan,out):
    adapt(paper,template,start,plan,out)
    return finish(paper,template,out)
if __name__=='__main__':
    flags={'run':run,'finish':finish}[sys.argv[1]](*sys.argv[2:])
    if flags:sys.exit(2)
