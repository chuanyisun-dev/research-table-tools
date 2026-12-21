"""Optional post-edit typesetter. Use only with an aligned, reviewed clean plate."""
import json, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageChops

def require(test, msg):
    if not test:
        raise ValueError(msg)

def hit(a,b):
    return all(max(a[i],b[i]) < min(a[i+2],b[i+2]) for i in (0,1))

def run(plan, output):
    p=json.loads(Path(plan).read_text(encoding="utf-8-sig"))
    out=Path(output)
    require(out.suffix.lower()==".png" and not out.exists(), "new PNG required")
    original=Image.open(p["original"]).convert("RGBA")
    plate=Image.open(p["plate"]).convert("RGBA")
    w,h=original.size
    require(plate.size==(w,h),"plate size")
    img=original.copy()
    mask=Image.new("L",(w,h))
    boxes=[]
    items=p["labels"]
    require(items and len({i["id"] for i in items})==len(items),"IDs")
    def check(b):
        x,y,r,s=b
        require(all(type(n)==int for n in b) and 0<=x<r<=w and 0<=y<s<=h,"bounds")
    for b in p["protect"]:
        check(b)
    for i in items:
        for b in [i["erase"],i["box"]]:
            check(b)
            require(not any(hit(b,q) for q in boxes+p["protect"]),"collision: "+i["id"])
        boxes.extend([i["erase"],i["box"]])
        img.paste(plate.crop(i["erase"]),i["erase"])
        mask.paste(255,i["erase"])
    draw=ImageDraw.Draw(img)
    low,high=p["min_px"],p["max_px"]
    require(1<=low<=high<=2048,"size range")
    for size in range(high,low-1,-1):
        font=ImageFont.truetype(p["font"],size)
        jobs=[]
        for i in items:
            x,y,r,s=i["box"]
            lines=i["lines"]
            require(lines and all(v.strip() and "\n" not in v for v in lines),"lines")
            bb=[draw.textbbox((0,0),v,font=font) for v in lines]
            gap=max(2,round(size*.22))
            total=sum(d-b for a,b,c,d in bb)+gap*(len(lines)-1)
            if total>s-y-6 or any(c-a>r-x-6 for a,b,c,d in bb):
                break
            top=y+(s-y-total)//2
            for v,(a,b,c,d) in zip(lines,bb):
                left={"left":x+3,"center":x+(r-x-c+a)//2,"right":r-3-c+a}[i.get("align","center")]
                jobs.append(((left-a,top-b),v,i))
                top+=d-b+gap
        else:
            break
    else:
        raise ValueError("no fit; reflow or reallocate space")
    for pos,v,i in jobs:
        draw.text(pos,v,font=font,fill=i["color"])
        mask.paste(255,i["box"])
    diff=ImageChops.difference(original,img)
    diff.paste((0,0,0,0),(0,0,w,h),mask)
    require(not any(t[1] for t in diff.getextrema()),"outside changed")
    img.save(out)
    require(Image.open(out).tobytes()==img.tobytes(),"roundtrip")
    return {"px":size,"outside_changed":0,"draw_input":{i["id"]:i["lines"] for i in items}}

if __name__=="__main__":
    print(json.dumps(run(*sys.argv[1:]),ensure_ascii=False))

