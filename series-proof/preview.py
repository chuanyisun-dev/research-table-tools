"""Render only local SVG produced by series.py. Requires Playwright and Chromium."""
import json,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
from series import sha,read,need

def preview(folder,channel=None):
    d=Path(folder).resolve()
    log=read(d/'mapping.json')
    checks=[]
    with sync_playwright() as pw:
        b=pw.chromium.launch(channel=channel,headless=True)
        page=b.new_page(device_scale_factor=1)
        page.route('**/*',lambda r:r.continue_() if r.request.url.startswith('file:') else r.abort())
        for f in log['figures']:
            path=d/(f['id']+'.svg')
            need(path.parent.resolve()==d and sha(path.read_bytes())==f['sha256'],'SVG mismatch')
            page.goto(path.as_uri())
            page.evaluate('document.fonts.ready')
            result=page.evaluate("""() => {
              const root=document.documentElement, W=root.viewBox.baseVal.width,H=root.viewBox.baseVal.height;
              const boxes=[...document.querySelectorAll('text, g[data-role]>svg,g[data-role]>image')].map(e=>{
                const r=e.getBoundingClientRect();
                return [r.left,r.top,r.right,r.bottom,e.parentNode.id,e.textContent]});
              const issues=[];
              boxes.forEach(([l,t,r,b,k],i)=>{
                if(l<0||t<0||r>W||b>H||l>=r||t>=b)issues.push(['bounds',k]);
                boxes.slice(0,i).forEach(([x,y,u,v,a])=>{
                  if(Math.min(u,r)>Math.max(x,l)&&Math.min(b,v)>Math.max(y,t))issues.push(['overlap',a,k])
                })
              });
              return {boxes,issues,width:W,height:H}
            }""")
            page.locator(':root').screenshot(path=str(path.with_suffix('.png')),timeout=10000)
            checks.append(dict(id=f['id'],**result))
        b.close()
    (d/'review.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2),'utf8')
    return [c['id'] for c in checks if c['issues']]
if __name__=='__main__':print('Review flags:',preview(*sys.argv[1:]))

