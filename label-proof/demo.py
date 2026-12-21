"""Synthetic unit checks only; no image model or external data required."""
from PIL import Image,ImageDraw
from pathlib import Path
from tempfile import TemporaryDirectory
import json, sys
from proof import run

def test(font):
    with TemporaryDirectory() as d:
        root=Path(d)
        a,b,c=[root/f for f in ("old.png","clean.png","input.json")]
        im=Image.new("RGB",(640,240),"white")
        draw=ImageDraw.Draw(im)
        draw.line((320,108,320,215),fill="blue",width=5)
        draw.polygon([(310,200),(330,200),(320,220)],fill="blue")
        draw.text((12,12),"KEEP",fill="green")
        draw.text((250,40),"Temprature",fill="black")
        im.save(a)
        Image.new("RGB",im.size,"white").save(b)
        row=dict(id="A",erase=[244,36,350,65],box=[85,8,555,100],color="#15253B")
        p=dict(original=str(a),plate=str(b),font=font,min_px=18,max_px=36,
               protect=[[304,106,336,224],[0,0,75,50]],labels=[row])
        for k,lines in enumerate([["温度 (°C)"],["Temperature (°C)"],["氧气浓度","O₂ concentration (µmol L⁻¹)"],["Normalized fluorescence","intensity at 25 °C"]]):
            row["lines"]=lines
            c.write_text(json.dumps(p),"utf8")
            dest=root/(str(k)+".png")
            r=run(c,dest)
            assert r["draw_input"]["A"]==lines
            edited=Image.open(dest).convert("RGB")
            assert edited.crop(row["box"]).tobytes()!=im.crop(row["box"]).tobytes()
            im2=edited.copy()
            im2.paste(im.crop(row["box"]),row["box"])
            assert im2.tobytes()==im.tobytes()
            print(k,r["px"],"outside exact")
        for key,val,msg in [("lines",["W"*200],"no fit"),("box",[0,0,640,220],"collision"),("erase",[-1,0,1,1],"bounds"),("id","A","IDs")]:
            p["labels"]=[dict(row,**{key:val})]
            if key=="id":p["labels"].append(row)
            c.write_text(json.dumps(p),"utf8")
            try:run(c,root/"fail.png")
            except ValueError as e:assert msg in str(e)
            else:raise AssertionError(msg)
            assert not (root/"fail.png").exists()
            print("blocked",msg)
if __name__=="__main__":
    test(sys.argv[1])

