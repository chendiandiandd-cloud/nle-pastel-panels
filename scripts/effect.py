"""Color-block photo cards with independent geometric clips and re-positioned stamps."""
from math import pi, sin, cos
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont, ImageStat, ImageOps

INK='#352925'
CREAM='#fffdf0'
KINDS=('pet','person','food','bike','sky')
DEFAULT=("hello, paws!","hello, you!","yum yum!","hello, you!","on wheels")
_last=None
PAPER=['#fff999', '#e7ff3d', '#69ebf8', '#ff6829', '#f694bf']
HOLES=[[[196, 845], [411, 911], [812, 1039], [263, 1296], [635, 1225], [946, 1321]], [[852, 102], [1177, 87], [1313, 387], [1018, 383], [841, 485], [1101, 555], [1315, 706], [879, 799], [1009, 925], [1332, 920]], [[185, 893], [337, 958], [530, 890], [851, 894], [836, 999], [992, 895], [446, 1305], [729, 1308]], [[237, 468], [641, 243], [882, 101], [553, 429], [678, 363], [755, 541], [942, 545]], [[81, 55], [340, 168], [585, 62], [125, 386], [488, 294], [486, 500], [312, 671], [553, 860], [201, 953], [524, 1023]]]
DOTS=[[[77, 352], [327, 631], [634, 90], [842, 521], [781, 584], [1027, 181]], [[55, 38], [135, 179], [548, 249], [490, 321], [577, 409], [178, 545], [647, 612], [616, 778], [584, 979], [88, 1029]], [[118, 365], [174, 679], [589, 713], [903, 159], [945, 139], [971, 209]], [[94, 798], [298, 1132], [575, 1312], [869, 932], [929, 982], [909, 1296]], [[750, 173], [988, 95], [1383, 84], [941, 269], [745, 655], [1357, 395], [1320, 634], [1402, 745], [1296, 843], [1377, 975]]]
PANELS=[[0, 0, 1080, 720], [0, 0, 720, 1080], [0, 0, 1080, 810], [0, 620, 1080, 820], [673, 0, 767, 1080]]
LAYOUT=[{'stamp': 'pet', 'placement': [22.21, 130, 115, '#fffdf0'], 'coords': [492, 1169, 785, 1142]}, {'stamp': 'person', 'placement': [24.57, 392, 795, '#352925'], 'coords': [1174, 780, 1080, 654]}, {'stamp': 'food', 'placement': [21.43, 598, 347, '#352925'], 'coords': [275, 1132, 824, 1210]}, {'stamp': 'person', 'placement': [19.5, 130, 971, '#fffdf0'], 'coords': [209, 210, 474, 136]}, {'stamp': 'bike', 'placement': [39.17, 803, 965, '#fffdf0'], 'coords': [240, 483, 330, 606]}]

@lru_cache(maxsize=2)
def _masters(file):
    with Image.open(file) as im:
        return im.convert('RGBA')

def _stamp(c,assets,kind,style,x,y):
    i=KINDS.index(kind) if kind in KINDS else 4
    atlas=_masters(assets/'stamps.png')
    icon=atlas.crop((i*240,style*240,i*240+240,style*240+240)).resize((178,178),Image.Resampling.LANCZOS)
    c.paste(icon,(x-89,y-89),icon)

def _shape(draw,i,x,y,j,color):
    if i in (1,4):
        r=43 if i==1 else 35
        draw.ellipse((x-r,y-r,x+r,y+r),fill=color)
    else:
        n=8 if i==0 else 5
        pts=[]
        for k in range(n*2):
            a=.17+.67*j+k*pi/n
            r=(63 if i==0 else 52)*((.255 if i==0 else .396) if k%2 else 1)
            pts.append((x+r*sin(a),y-r*cos(a)))
        draw.polygon(pts,fill=color)

def _word(c,caption,assets,x,y,size,color,border):
    if not caption.strip():
        return
    font=ImageFont.truetype(str(assets/'font.ttf'),size*2)
    pad=12 if border else 1
    l,t,r,b=font.getbbox(caption)
    im=Image.new("RGBA",(max(1,r-l)+2*pad,max(1,b-t)+2*pad))
    ImageDraw.Draw(im).text((pad-l,pad-t),caption,font=font,fill=color,stroke_width=pad if border else 0,stroke_fill=CREAM)
    im=im.resize((min(235,max(1,im.width//2)),max(1,im.height//2)),Image.Resampling.LANCZOS)
    im=im.rotate(6.8755,resample=Image.Resampling.BICUBIC,expand=True)
    c.paste(im,(x-im.width//2,y-im.height//2),im)

def render(f,images,cfg,assets):
    global _last
    i=max(0,min(4,f//90))
    im=images[i%len(images)]
    words=cfg.get('words') or []
    caption=str(words[i] if i<len(words) else DEFAULT[i])
    kinds=cfg.get("stamps") or []
    stamp=kinds[i] if i<len(kinds) and kinds[i] in KINDS else LAYOUT[i]['stamp']
    key=i,caption,stamp,assets
    if _last is not None and _last[0] is im and _last[1]==key:
        return _last[2].copy()
    W,H=(1440,1080) if i in (1,4) else (1080,1440)
    x,y,w,h=PANELS[i]
    p=PAPER[i]
    c=Image.new('RGB',(W,H),p)
    view=ImageOps.fit(im,(w,h),method=Image.Resampling.LANCZOS,centering=(.5,.45))
    tint,amount=('#fe9323',27) if i in (0,3) else ('#fdf4ec',10)
    c.paste(Image.blend(view,Image.new("RGB",view.size,tint),amount/255),(x,y))
    mask=Image.new('L',c.size)
    d=ImageDraw.Draw(mask)
    for j,(u,v) in enumerate(HOLES[i]):
        _shape(d,i,u,v,j,255)
    c.paste(ImageOps.fit(im,c.size,method=Image.Resampling.BICUBIC),(0,0),mask)
    d=ImageDraw.Draw(c)
    for j,(u,v) in enumerate(DOTS[i]):
        if x+w*.33-54<u<x+w*.67+54 and y+h*.13-54<v<y+h*.51+54:
            continue
        _shape(d,i,u,v,j,p)
    _,cx,cy,_=LAYOUT[i]['placement']
    light=ImageStat.Stat(c.crop((cx-66,cy-42,cx+66,cy+42)).convert("L")).mean[0]>154
    _stamp(c,assets,stamp,1 if light else 0,cx,cy-18)
    _word(c,caption,assets,cx,cy+53,34,INK if light else CREAM,False)
    a,b,u,v=LAYOUT[i]['coords']
    _stamp(c,assets,stamp,2,a,b)
    _word(c,caption,assets,u,v,44,INK,True)
    page=c.resize((W*3//4,H*3//4),Image.Resampling.LANCZOS)
    out=Image.new("RGB",(1080,1080),"#161617")
    out.paste(page,((1080-page.width)//2,(1080-page.height)//2))
    _last=im,key,out
    return out.copy()
