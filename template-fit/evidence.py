"""Source index. Page numbers are one-based physical PDF pages."""
import hashlib,json,re,unicodedata
from pathlib import Path
import pymupdf as pdf

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def put(p,v):Path(p).write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False),'utf8')
def get(p):return json.loads(Path(p).read_text('utf-8-sig'))
def norm(s):return re.sub(r'\s+','',unicodedata.normalize('NFKC',s).replace('−','-').replace('\u00ad',''))

def page_index(doc):
    result=[]
    for i,page in enumerate(doc,1):
        blocks=[];captions=[]
        for x,y,r,b,text,index,typ in page.get_text('blocks',sort=True):
            if typ or not text.strip():continue
            block=dict(id=index,box=[x,y,r,b],text=text.strip())
            blocks.append(block)
            if re.match(r'(?i)^\s*(?:fig(?:ure)?\.?|table|图|表)\s*(?:S)?\d+',text):
                captions.append(block)
        candidates=[]
        for im in page.get_image_info():
            l,t,r,b=im['bbox']
            matches=[z for z in captions if min(z['box'][2],r)-max(z['box'][0],l)>.4*min(r-l,z['box'][2]-z['box'][0]) and -3<=z['box'][1]-b<=120]
            candidates.append(dict(box=[l,t,r,b],below=[z['id'] for z in sorted(matches,key=lambda z:z['box'][1])]))
        result.append(dict(page=i,rotation=page.rotation,canvas=list(page.rect),blocks=blocks,images=candidates,
                           needs_visual_read=not blocks))
    return result

def crop(page,box):
    # text and image boxes are in unrotated page coordinates
    area=pdf.Rect(box)*page.rotation_matrix
    if area.is_empty or not page.rect.contains(area):raise ValueError('crop outside page')
    return page.get_pixmap(clip=area,matrix=pdf.Matrix(3,3),alpha=False).tobytes('png')

TOKEN=re.compile(r'(?<![A-Za-z0-9])(?:[<>≤≥]=?)?[+\-−]?\d+(?:\.\d+)?(?:[eE][+\-]?\d+)?\s*(?:%|‰|°C|mmHg|mg/L|mg|kg|km|cm|mm|μm|mL|MPa|kPa|Hz|ms|s\b)?')
def tokens(text):
    return {norm(t) for t in TOKEN.findall(text) if t.strip()}

def refs(text):
    groups=re.findall(r'(?i)(figure|fig\.?|table|图|表)\s*(S?\d+[a-z]?)(?![A-Za-z0-9])',text)
    return {('T' if k.lower() in ('table','表') else 'F')+v.upper() for k,v in groups}

def verify_pairs(p,page):
    """Only bind row keys with explicit, unambiguous numeric evidence."""
    quotes=[v['quote'] for v in p['sources']]
    def linked(label,quote):
        expr=r'(?<![A-Za-z0-9])'+re.escape(label.strip())+r'(?![A-Za-z])\s*(?:[:：=,，]|was|为|是)?\s*'
        for m in re.finditer(expr,quote,re.I):
            a=TOKEN.match(quote,m.end())
            if a:yield norm(a.group())
    # Multi-column tables require explicit cell bindings.
    for i,row in enumerate(p.get('table',[])[1:],2):
        if len(row)!=2 or len(str(row[0]).strip())<2:continue
        label=str(row[0]);val=str(row[1]).strip()
        if not TOKEN.fullmatch(val):continue
        found={v for q in quotes for v in linked(label,q)}
        if len(found)==1 and norm(val) not in found:
            raise ValueError(f'condition/value conflict slide {page} row {i}: {label} vs {sorted(found)}')
    for entry in p.get('bindings',[]):
        i,j=entry['cell'];q=quotes[entry['source']-1]
        if min(i,j,entry['source'])<1:raise ValueError('one-based binding')
        row=p['table'][i-1];snippet=norm(entry['excerpt'])
        if not (snippet and snippet in norm(q) and norm(str(row[0])) in snippet and
                norm(str(row[j-1])) in snippet and tokens(str(row[j-1]))<=tokens(entry['excerpt'])):
            raise ValueError(f'cell evidence mismatch slide {page} {i},{j}')


def validate(doc,plan):
    pages=plan['slides']
    if not pages or len(pages)!=plan['count'] or not plan['audience'].strip():raise ValueError('count or audience')
    if sum(p['seconds'] for p in pages)>plan['seconds']:raise ValueError('time budget')
    proof=[]
    for i,p in enumerate(pages,1):
        if not p['title'].strip() or not p['body'] or p['seconds']<=0 or not p['notes'].strip() or not p['limit'].strip():raise ValueError(f'content {i}')
        if norm(p['notes']) in norm(p['title']+''.join(p['body'])):raise ValueError('notes repeat slide')
        if not p['sources']:raise ValueError('missing evidence')
        if not p.get('sources'):raise ValueError(f'missing sources slide {i}')
        observed=set();loc=[];labels=set()
        for ref in p['sources']:
            n=ref['page'];q=ref['quote']
            if not 1<=n<=len(doc) or len(norm(q))<4 or norm(q) not in norm(doc[n-1].get_text()):
                raise ValueError(f'quote mismatch slide {i}, page {n}')
            labels.update(refs(q));observed.update(tokens(q));loc.append(f"p.{n} {ref['where']}")
        if 'crop' in p and p['crop']['page'] not in [v['page'] for v in p['sources']]:raise ValueError('unlinked crop')
        strings=[p['title'],*p['body'],p['notes'],p['limit'],p.get('caption','')]
        strings+=[str(v) for row in p.get('table',[]) for v in row]
        missing=set().union(*(tokens(s) for s in strings))-observed
        if missing:raise ValueError(f'unverified numeric tokens slide {i}: {sorted(missing)}')
        cited=set().union(*(refs(s) for s in strings+[v['where'] for v in p['sources']]))
        if cited-labels:raise ValueError(f'wrong figure/table reference on {i}: {cited-labels}')
        verify_pairs(p,i)
        proof.append(dict(slide=i,title=p['title'],locations=loc,quotes=p['sources'],seconds=p['seconds'],
                          limit=p['limit'],numbers=sorted(observed)))
    return proof
