import sys, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
R=sys.argv[1]; O=sys.argv[2]
LORA=os.path.join(R,'game/assets/Lora.ttf'); NUN=os.path.join(R,'game/assets/Nunito.ttf')
SAGE=(92,112,86); DEEP=(52,66,50); CREAM=(246,241,230); INK=(48,52,44); MUTED=(110,112,100); LEAF=(150,176,128)
def f(p,s,w=None):
    ft=ImageFont.truetype(p,s)
    if w:
        try: ft.set_variation_by_axes([w])
        except Exception: pass
    return ft
def mark(d,cx,cy,s,egg=CREAM,line=DEEP,leaf=LEAF):
    # egg outline
    w,h=0.62*s,0.80*s
    box=[cx-w/2,cy-h/2+0.08*s,cx+w/2,cy+h/2+0.08*s]
    d.ellipse(box,fill=egg)
    # crack line across top third
    y=cy-0.06*s; pts=[]; n=7
    for i in range(n+1):
        x=cx-w/2*0.86+i*(w*0.86/n); pts.append((x,y+(0.022*s if i%2 else -0.022*s)))
    d.line(pts,fill=line,width=max(3,int(s*0.016)),joint='curve')
    # sprout stem
    d.line([(cx,y-0.01*s),(cx,cy-0.40*s)],fill=line,width=max(3,int(s*0.026)))
    # two leaves
    for sgn in (-1,1):
        lx=cx+sgn*0.13*s; ly=cy-0.43*s
        L=Image.new('L',(int(0.30*s),int(0.14*s)),0); ld=ImageDraw.Draw(L); ld.ellipse([0,0,L.width-1,L.height-1],fill=255)
        L=L.rotate(sgn*-28,expand=True,resample=Image.BICUBIC)
        col=Image.new('RGB',L.size,leaf)
        d._image.paste(col,(int(lx-L.width/2),int(ly-L.height/2)),L)
# icon
S=512*4
ic=Image.new('RGB',(S,S),SAGE); d=ImageDraw.Draw(ic)
mark(d,S/2,S/2+110,S*0.62)
ic=ic.resize((512,512),Image.LANCZOS); ic.save(os.path.join(O,'icon-512.png'))
# feature graphic
fg=Image.new('RGB',(1024,500),CREAM); d=ImageDraw.Draw(fg)
d.rectangle([640,0,1024,500],fill=SAGE)
mk=Image.new('RGB',(1200,1200),SAGE); md=ImageDraw.Draw(mk); mark(md,600,640,840)
mk=mk.resize((300,300),Image.LANCZOS); fg.paste(mk,(682,100))
d.text((70,150),'Pocket Kin',font=f(LORA,92,600),fill=INK)
d.text((74,268),'A calm companion for everyday life',font=f(NUN,32,600),fill=MUTED)
d.text((74,320),'Care, play, explore and walk together',font=f(NUN,28,500),fill=MUTED)
fg.save(os.path.join(O,'feature-graphic-1024x500.png'))
# phone screenshots 1080x2160 (2:1)
shots=[('phone_sanctuary.png','Care for a companion at your own pace'),
       ('phone_walk.png','Make your daily walk a little more fun'),
       ('phone_picnic.png','Quiet mini-games, no pressure')]
for i,(fn,cap) in enumerate(shots,1):
    c=Image.new('RGB',(1080,2160),CREAM); d=ImageDraw.Draw(c)
    ft=f(LORA,56,600)
    tw=d.textlength(cap,font=ft)
    if tw>960:
        words=cap.split(); mid=len(words)//2; lines=[' '.join(words[:mid]),' '.join(words[mid:])]
    else: lines=[cap]
    y=90
    for ln in lines:
        d.text(((1080-d.textlength(ln,font=ft))/2,y),ln,font=ft,fill=INK); y+=74
    sc=Image.open(os.path.join(R,'screenshots',fn)).convert('RGB')
    top=y+50; hgt=2160-top-70; wid=int(sc.width*hgt/sc.height)
    sc=sc.resize((wid,hgt),Image.LANCZOS)
    m=Image.new('L',sc.size,0); ImageDraw.Draw(m).rounded_rectangle([0,0,wid-1,hgt-1],36,fill=255)
    sh=Image.new('L',(wid+60,hgt+60),0); ImageDraw.Draw(sh).rounded_rectangle([30,30,wid+29,hgt+29],36,fill=70); sh=sh.filter(ImageFilter.GaussianBlur(18))
    x=(1080-wid)//2
    c.paste(Image.new('RGB',sh.size,(120,115,100)),(x-30,top-22),sh)
    c.paste(sc,(x,top),m)
    c.save(os.path.join(O,f'phone-{i}.png'))
print('ok')
