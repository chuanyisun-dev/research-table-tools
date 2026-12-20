"""Run-level PowerPoint edits. All slide and run numbers are one-based."""
from pathlib import Path
import sys, zipfile, hashlib, tempfile, re, copy
from lxml import etree as E
from pptx import Presentation
from evidence import pdf, sha, put, get, norm, tokens, refs, TOKEN

NS={'a':'http://schemas.openxmlformats.org/drawingml/2006/main',
    'p':'http://schemas.openxmlformats.org/presentationml/2006/main'}

def index(deck):
    prs=Presentation(deck)
    pages=[]
    for i,s in enumerate(prs.slides,1):
        page=dict(page=i,id=s.slide_id,layout=s.slide_layout.name,
                  layout_part=str(s.slide_layout.part.partname),runs=[],objects=[])
        pages.append(page)
        for obj in s.shapes:
            page['objects'].append(dict(id=obj.shape_id,name=obj.name,type=str(obj.shape_type),
                rect_pt=[round(x/12700,2) if x is not None else None for x in (obj.left,obj.top,obj.width,obj.height)]))
        for label,part in [('slide',s.part),('notes',s.notes_slide.part if s.has_notes_slide else None)]:
            if part is None:continue
            name=str(part.partname).lstrip('/')
            page[label]=name
            root=E.fromstring(part.blob)
            for n,x in enumerate(root.xpath('.//a:r/a:t',namespaces=NS),1):
                owners=x.xpath('ancestor::p:sp[1]/p:nvSpPr/p:cNvPr | ancestor::p:graphicFrame[1]/p:nvGraphicFramePr/p:cNvPr',namespaces=NS)
                page['runs'].append(dict(part=label,run=n,shape=owners[-1].get('id') if owners else None,old=x.text or ''))
    return dict(deck=sha(deck),pages=pages)

def parts(path):
    with zipfile.ZipFile(path) as z:
        if z.testzip() or len(z.namelist())!=len(set(z.namelist())):raise ValueError('invalid ZIP')
        return {n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()}

def proof(base,r,new):
    src=Path(base)/r['file']
    if src.suffix.lower()=='.pdf':
        with pdf.open(src) as doc:
            if not 1<=r['page']<=len(doc):raise ValueError('bad page')
            raw=doc[r['page']-1].get_text()
    else:
        lines=src.read_text('utf-8-sig').splitlines()
        a,b=r['lines']
        if not 1<=a<=b<=len(lines):raise ValueError('bad lines')
        raw='\n'.join(lines[a-1:b])
    q=r['quote']
    if len(norm(q))<4 or norm(q) not in norm(raw):raise ValueError('unverified quote')
    if tokens(new)-tokens(q) or refs(new)-refs(q):raise ValueError('number, unit or reference mismatch')
    for key,target in r.get('bindings',{}).items():
        if not key.strip() or not tokens(target):raise ValueError('bad binding')
        pattern=r'(?<![a-z])'+re.escape(key)+r'(?![a-z])\s*(?:[:：=,]|was|is)?\s*'
        def values(t):
            ans=[]
            for m in re.finditer(pattern,t,flags=re.I):
                v=TOKEN.match(t,m.end())
                if v:ans.append(norm(v.group()))
            return ans
        if values(q)!=[norm(target)] or values(new)!=[norm(target)]:
            raise ValueError('label/value conflict: '+key)
    return sha(src)

def patch(deck,plan,out):
    cfg=get(plan); inv=index(deck)
    if cfg['deck']!=inv['deck']:raise ValueError('stale deck')
    if not cfg['edits']:raise ValueError('no edits')
    old=parts(deck); trees={}; touched=set(); log=[]
    with zipfile.ZipFile(deck) as src:
        for e in cfg['edits']:
            i,n=e['page'],e['run'];label=e['part'];new=e['new']
            if label not in ('slide','notes') or min(i,n)<1 or i>len(inv['pages']):raise ValueError('address')
            part=inv['pages'][i-1][label]
            if (part,n) in touched:raise ValueError('duplicate target')
            touched.add((part,n))
            if part not in trees:trees[part]=E.fromstring(src.read(part))
            node=trees[part].xpath('.//a:r/a:t',namespaces=NS)[n-1]
            if (node.text or '')!=e['old']:raise ValueError('stale run')
            if new==e['old'] or not e['reason'].strip() or re.search(r'[\r\n\t]',new):raise ValueError('invalid replacement')
            if node.xpath('ancestor::p:sp/p:nvSpPr/p:nvPr/p:ph[@type="sldNum" or @type="dt" or @type="ftr"]',namespaces=NS):raise ValueError('protected')
            digest=proof(Path(plan).parent,e['source'],new)
            log.append(dict(e,source_sha256=digest,xml=part))
            node.text=new
        d=Path(out); d.mkdir(parents=True,exist_ok=False)
        with tempfile.TemporaryDirectory(dir=d) as tmp:
            p=Path(tmp)/'talk.pptx'
            with zipfile.ZipFile(p,'w') as dst:
                for item in src.infolist():
                    key=item.filename
                    data=E.tostring(trees[key],encoding='UTF-8',xml_declaration=True,standalone=True) if key in trees else src.read(key)
                    dst.writestr(copy.copy(item),data)
            after=parts(p)
            changed=sorted(k for k in old if old[k]!=after.get(k))
            if old.keys()!=after.keys() or changed!=sorted(trees):raise ValueError('unexpected parts')
            expected=copy.deepcopy(inv['pages'])
            for e in log:
                runs=[z for z in expected[e['page']-1]['runs'] if z['part']==e['part']]
                runs[e['run']-1]['old']=e['new']
            if expected!=index(p)['pages']:raise ValueError('unexpected slide change')
            put(d/'diff.json',dict(before=inv['deck'],after=sha(p),changes=log,changed_parts=changed,
                unchanged_parts=len(old)-len(changed),untouched_slides=[x['page'] for x in expected
                if x['page'] not in {e['page'] for e in log}],rollback='retain input with before digest'))
            p.replace(d/'talk.pptx')
    return changed

if __name__=='__main__':
    op,*args=sys.argv[1:]
    if op=='index':put(args[1],index(args[0]))
    elif op=='patch':print(patch(*args))
    else:raise SystemExit('index DECK JSON | patch DECK PLAN NEW_DIR')

