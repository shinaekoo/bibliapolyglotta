# -*- coding: utf-8 -*-
"""웹 첫 화면 소개 이미지(5장)를 메뉴 언어별로 만든다 — 한국어 원본(디자인)의 스타일을 따른다.

  1) python3 tools/intro/capture.py abcde de     # 그 언어로 앱을 띄워 화면 조각을 찍는다 ($INTRO_WORK/de/)
  2) python3 tools/intro/compose.py de           # 로고·손글씨 제목·본문·그림·화면·손그림 표시를 합쳐 900×1350 PNG
  3) tools/webassets/intro/{언어}/1~5.webp 로 줄여 넣는다(make_web.py 가 dist-web/intro 로 옮김)
글은 texts.py, 그림(로고·삽화)은 assets/ (한국어 원본에서 extract_art.py 로 떼어 냄).
글꼴은 google/fonts 저장소(ofl/caveatbrush, caveat, ibmplexsanskr·jp, notosanssc, yuseimagic, yomogi, mashanzheng)를
/tmp/gfonts 에 받아 쓴다. 한국어판은 디자이너가 만든 원본 그대로다.
"""
# 영어 소개 이미지 5장 — 원본(한국어) 스타일: 로고 · 손글씨 큰 제목 · 본문 · 그림 · 앱 화면 + 손그림 표시
import json, math, os, shutil, sys
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
from texts import T as TX
LANG=sys.argv[1] if len(sys.argv)>1 else 'en'
TT=TX[LANG]
SD=os.environ.get('INTRO_WORK','/tmp/intro')+'/'
A=os.path.join(os.path.dirname(os.path.abspath(__file__)),'assets')+'/'+LANG+'/'
from playwright.sync_api import sync_playwright
from PIL import Image
D=os.environ.get('INTRO_WORK','/tmp/intro')+'/'
A=os.path.join(os.path.dirname(os.path.abspath(__file__)),'assets')+'/'
MK=json.load(open(SD+'marks.json'));MK['a_gr']=['a_row',145,12,65,24,560,507]
SZ={f:Image.open(SD+f+'.png').size for f in ['a_row','a_hd','a_def','b_hd','b_cc','c_top','c_tl','d_top','d_mod','d_cc','e_top','e_fam','e_cc']}
NAVY='#30407f'
F=lambda p:'file://'+p
CSS=f'''
@font-face{{font-family:Brush;src:url({F('/tmp/gfonts/ofl/caveatbrush/CaveatBrush-Regular.ttf')})}}
@font-face{{font-family:Hand;src:url("{F('/tmp/gfonts/ofl/caveat/Caveat[wght].ttf')}")}}
@font-face{{font-family:Plex;src:url({F('/tmp/gfonts/ofl/ibmplexsanskr/IBMPlexSansKR-Light.ttf')});font-weight:300}}
@font-face{{font-family:PlexJP;src:url({F('/tmp/gfonts/ofl/ibmplexsansjp/IBMPlexSansJP-Light.ttf')});font-weight:300}}
@font-face{{font-family:PlexJPB;src:url({F('/tmp/gfonts/ofl/ibmplexsansjp/IBMPlexSansJP-SemiBold.ttf')})}}
@font-face{{font-family:NotoTC;src:url("{F('/tmp/gfonts/ofl/notosanstc/NotoSansTC[wght].ttf')}")}}
@font-face{{font-family:Yusei;src:url({F('/tmp/gfonts/ofl/yuseimagic/YuseiMagic-Regular.ttf')})}}
@font-face{{font-family:Yomogi;src:url({F('/tmp/gfonts/ofl/yomogi/Yomogi-Regular.ttf')})}}
@font-face{{font-family:WenKai;src:url({F('/tmp/gfonts/ofl/mashanzheng/MaShanZheng-Regular.ttf')})}}
@font-face{{font-family:NotoSC;src:url("{F('/tmp/gfonts/ofl/notosanssc/NotoSansSC[wght].ttf')}")}}
html[lang=ja] .h{{font-family:Yusei!important}} html[lang=zh] .h{{font-family:WenKai!important}}
html[lang=ja] .b,html[lang=ja] .news{{font-family:PlexJP!important}} html[lang=zh] .b,html[lang=zh] .news{{font-family:NotoSC!important;font-weight:300}}
html[lang=ja] .news .hl{{font-family:PlexJPB!important}} html[lang=zh] .news .hl{{font-family:NotoSC!important;font-weight:700!important}}
html[lang=ja] .note{{font-family:Yomogi!important;-webkit-text-stroke:.9px currentColor}} html[lang=zh] .note{{font-family:WenKai!important}}
html[lang=ja] .b,html[lang=zh] .b{{line-break:strict;text-align:justify}}
html,body{{margin:0;width:900px;height:1350px;overflow:hidden;background:#fbfbf9}}
.c{{position:relative;width:900px;height:1350px}}
.ab{{position:absolute}}
.h{{position:absolute;left:46px;top:88px;white-space:nowrap;font-family:Brush;color:{NAVY};font-size:90px;line-height:1;letter-spacing:0;transform:rotate(-2deg);transform-origin:left}}
.b{{position:absolute;left:48px;top:236px;width:500px;font-family:Plex;font-weight:300;font-size:27px;line-height:1.55;color:#121212}}
.shot{{position:absolute;display:block}}
.card{{position:absolute;box-sizing:border-box;background:#fff;border:2px solid #1e1e1e;border-radius:10px;overflow:hidden;box-shadow:0 2px 0 rgba(0,0,0,.05)}}
.card img{{display:block;width:100%}}
.pin::before,.pin::after{{content:"";position:absolute;top:9px;width:7px;height:7px;border-radius:50%;border:1.5px solid #333;background:#fff;z-index:2}}
.pin::before{{left:10px}}.pin::after{{right:10px}}
.note{{position:absolute;z-index:6;font-family:Hand;font-weight:700;color:{NAVY};font-size:42px;line-height:1.05;white-space:nowrap;text-shadow:0 0 4px #fbfbf9,0 0 8px #fbfbf9,0 0 12px #fbfbf9,0 0 16px #fbfbf9}}
svg.ov{{position:absolute;z-index:3;left:0;top:0;width:900px;height:1350px;pointer-events:none;overflow:visible}}
svg.ov path{{fill:none;stroke:{NAVY};stroke-width:5;stroke-linecap:round;stroke-linejoin:round}}
.news{{position:absolute;width:190px;background:#f3f0e6;border:1.5px solid #333;padding:8px 10px 10px;box-shadow:4px 5px 0 #555, 6px 7px 0 #f3f0e6, 7px 8px 0 #444;font-family:Plex}}
.news .t{{font:700 13px/1 Plex;letter-spacing:1px;text-align:center;border-bottom:3px double #333;padding-bottom:3px;margin-bottom:6px}}
.news .hl{{font:600 21px/1.15 Plex;color:#111;margin-bottom:8px}}
.news .g{{display:grid;grid-template-columns:1fr 1fr 1fr;gap:5px}}
.news .g i{{display:block;background:#8b8b8b;height:38px}}
.news .g u{{display:block;height:38px;background:repeating-linear-gradient(#555 0 2px,transparent 2px 6px)}}
'''
def shot(name,x,y,w,cls='shot',extra=''):
    W,H=SZ[name];h=H*w/W
    return f'<img class="{cls}" src="{F(SD+name+".png")}" style="left:{x}px;top:{y}px;width:{w}px;{extra}">',(x,y,w/(W/2))
def at(key,place,fx=0,fy=0):
    n,mx,my,mw,mh,cw,ch=MK[key];x,y,s=place
    return x+(mx+mw*fx)*s,y+(my+mh*fy)*s,mw*s,mh*s
def ell(cx,cy,rx,ry,rot=-6):
    # 손으로 두 번 그은 듯한 동그라미
    pts=[];import random;random.seed(int(cx+cy))
    for k in range(0,410,10):
        t=math.radians(k);rr=1+0.04*math.sin(t*3)+ (0.06 if k>360 else 0)
        pts.append((rx*rr*math.cos(t),ry*rr*math.sin(t)))
    d='M'+' L'.join(f'{px:.1f},{py:.1f}' for px,py in pts)
    return f'<path d="{d}" transform="translate({cx},{cy}) rotate({rot})"/>'
def circ(cx,cy,rx,ry,rot=-6):
    # 동그라미 + 그 오른쪽 위에서 뻗는 강조선
    return ell(cx,cy,rx,ry,rot)
def spark(x,y,s=1,rot=0):
    ls=[(4,-30),(20,-24),(30,-8)]
    out=''.join(f'<path d="M{x+dx*s*0.6:.1f},{y+dy*s*0.6:.1f} L{x+dx*s:.1f},{y+dy*s:.1f}"/>' for dx,dy in ls)
    return f'<g transform="rotate({rot} {x} {y})">{out}</g>'
def arrow(d,end,ang,size=20):
    ex,ey=end;a=math.radians(ang)
    l=(ex-size*math.cos(a-0.5),ey-size*math.sin(a-0.5));r=(ex-size*math.cos(a+0.5),ey-size*math.sin(a+0.5))
    return f'<path d="{d}"/><path d="M{l[0]:.1f},{l[1]:.1f} L{ex},{ey} L{r[0]:.1f},{r[1]:.1f}"/>'
def under(x0,x1,y):
    d=f'M{x0},{y} C{x0+(x1-x0)*.3},{y+6} {x0+(x1-x0)*.7},{y-5} {x1},{y+2}'
    return f'<path d="{d}"/>'
def page(n,head,body,inner,svg=''):
    return f'''<!doctype html><html lang="{LANG}"><head><meta charset="utf-8"><style>{CSS}</style></head><body><div class="c">
<img class="ab" src="{F(A+'logo.png')}" style="left:30px;top:0;width:430px">
<img class="ab" src="{F(A+f'illu{n}.png')}" style="left:470px;top:30px;width:430px">
<div class="h">{head}</div><div class="b">{body}</div>
{inner}<svg class="ov" viewBox="0 0 900 1350">{svg}</svg></div>
<script>
document.fonts.ready.then(()=>{{
  const h=document.querySelector('.h');let f=90;h.style.fontSize=f+'px';
  while(h.scrollWidth>520&&f>70){{f-=2;h.style.fontSize=f+'px';}}
  if(h.scrollWidth>520){{h.style.whiteSpace='normal';h.style.width='520px';h.style.lineHeight='0.98';h.style.top='70px';f=74;h.style.fontSize=f+'px';
    while((h.scrollHeight>150||h.scrollWidth>520)&&f>40){{f-=2;h.style.fontSize=f+'px';}}}}
  const b=document.querySelector('.b');let g=27;
  while(b.scrollHeight>182&&g>18){{g-=1;b.style.fontSize=g+'px';}}
  document.querySelectorAll('.note').forEach(n=>{{let s=parseFloat(getComputedStyle(n).fontSize);
    while(n.getBoundingClientRect().right>888&&s>22){{s-=1;n.style.fontSize=s+'px';}}}});
  const svg=document.querySelector('svg.ov');
  document.querySelectorAll('.note[data-tx]').forEach(n=>{{
    const tx=+n.dataset.tx,ty=+n.dataset.ty;let r=n.getBoundingClientRect();
    // 오른쪽에 자리가 있으면 대상 오른쪽 아래, 없으면 대상 아래쪽에
    if(n.dataset.cx&&(+n.dataset.cx+50+r.width)<=885){{n.style.left=(+n.dataset.cx+50)+'px';n.style.top=(+n.dataset.cy+30)+'px';}}
    else{{let L=Math.min(Math.max(tx-60,40),885-r.width);n.style.left=L+'px';n.style.top=(+n.dataset.below)+'px';}}
    r=n.getBoundingClientRect();
    let ax,ay,c1x,c1y;
    if(r.left-30>tx){{ax=r.left-16;ay=r.top+Math.min(r.height/2,26);c1x=ax-60;c1y=ay;}}       // 메모 왼쪽에서 출발
    else{{ax=Math.min(Math.max(tx+90,r.left+30),r.right-24);ay=r.top+Math.min(r.height/2,24);ax=r.left-16;if(ax<tx+40){{ax=Math.min(Math.max(tx+90,r.left+30),r.right-24);ay=r.top-14;}}c1x=ax-(ax>tx?40:0);c1y=ay-10;}}   // 메모 위쪽에서 출발
    const c2x=tx+(ax-tx)*0.15,c2y=ty+40;
    const p=document.createElementNS('http://www.w3.org/2000/svg','path');
    p.setAttribute('d',`M${{ax}},${{ay}} C${{c1x}},${{c1y}} ${{c2x}},${{c2y}} ${{tx}},${{ty}}`);svg.appendChild(p);
    const a=Math.atan2(ty-c2y,tx-c2x),sz=20;
    const h=document.createElementNS('http://www.w3.org/2000/svg','path');
    h.setAttribute('d',`M${{tx-sz*Math.cos(a-0.5)}},${{ty-sz*Math.sin(a-0.5)}} L${{tx}},${{ty}} L${{tx-sz*Math.cos(a+0.5)}},${{ty-sz*Math.sin(a+0.5)}}`);svg.appendChild(h);}});
  document.body.dataset.done=1;}});
</script></body></html>'''
cards=[]
# 1 언어를 넘어
img,P=shot('a_row',57,430,786,'shot','background:#e9edf6')
x,y,w,h=at('a_gr',P);gx,gy=x+w/2,y+h
hd='<div class="card pin" style="left:440px;top:640px;width:440px;padding-top:20px"><img src="%s"></div>'%F(SD+'a_hd.png')
df='<div class="card pin" style="left:57px;top:1150px;width:786px;height:186px;padding-top:22px"><img src="%s"></div>'%F(SD+'a_def.png')
svg=arrow(f'M{gx+30},{gy+12} C{gx+90},{gy+20} {gx+150},{gy+40} {gx+150},{gy+75} C{gx+150},{gy+110} {gx+90},{gy+110} {gx+100},{gy+80} C{gx+110},{gy+50} {gx+200},{gy+60} {gx+215},{gy+150}',(gx+215,gy+150),80)
svg+=arrow('M858,826 C900,900 880,1000 830,1060 C805,1090 790,1110 780,1138',(780,1138),110)
cards.append(page(1,TT['h'][0],TT['b'][0],img+hd+df,svg))
# 2 단어를 넘어
i1,P1=shot('b_hd',30,445,840);i2,P2=shot('b_cc',30,670,840)
x,y,w,h=at('b_word',P1);s=circ(x+w/2+4,y+h*0.42,w*0.95+18,h*0.42+6)
x,y,w,h=at('b_title',P2);tw=420;s+=under(x-6,x+tw,y+h+5)
x,y,w,h=at('b_ezr',P2);s+=ell(x+w/2,y+h/2,w/2+10,h/2+7,-3)
cards.append(page(2,TT['h'][1],TT['b'][1],i1+i2,s))
# 3 시간을 넘어
i1,P1=shot('c_top',40,445,820);i2,P2=shot('c_tl',90,560,720)
x,y,w,h=at('c_title',P1);s=circ(x+w/2+2,y+h/2-1,w/2+28,h/2+3,-3)

cards.append(page(3,TT['h'][2],TT['b'][2],i1+i2,s))
# 4 공간을 넘어
i1,P1=shot('d_top',40,440,820);i2,P2=shot('d_mod',40,815,820);i3,P3=shot('d_cc',40,1185,820)
x,y,w,h=at('d_name',P1);s=circ(x+w/2+4,y+17,w/2+22,17)
def news(x,y,rot,hl,z):
    return f'<div class="news" style="left:{x}px;top:{y}px;transform:rotate({rot}deg);z-index:{z}"><div class="t">NEWS</div><div class="hl">{hl}</div><div class="g"><i></i><u></u><i></i><u></u><i></i><u></u></div></div>'
nw=news(445,650,-4,TT['news'][0],3)+news(575,748,2,TT['news'][1],5)+news(700,615,5,TT['news'][2],4)

cards.append(page(4,TT['h'][3],TT['b'][3],i1+i2+i3+nw,s))
# 5 인물을 넘어
i1,P1=shot('e_top',50,432,800);i2,P2=shot('e_fam',50,575,800);i3,P3=shot('e_cc',50,1048,800)
x,y,w,h=at('e_name',P1);s=circ(x+w/2+2,y+17,w/2+22,17)
bx,by,bw,bh=at('e_boaz',P2)
note1=f'<div class="note" style="left:500px;top:452px">'+TT['n'][0]+'</div>'
s+=ell(bx+bw/2,by+bh/2,bw/2+8,bh/2+6,-2)
s+=arrow(f'M585,560 C420,566 120,566 40,567 C24,567 18,578 18,600 L18,{by+bh+6} C18,{by+bh+26} 60,{by+bh+30} 100,{by+bh+22} C116,{by+bh+18} {bx-2},{by+bh+12} {bx+6},{by+bh+8}',(bx+6,by+bh+8),-25)
jx,jy,jw,jh=at('e_jesus',P2);s+=ell(jx+jw/2,jy+jh/2,jw/2+10,jh/2+8,-3)
note2=f'<div class="note" data-tx="{jx+jw/2:.0f}" data-ty="{jy+jh+18:.0f}" data-cx="{jx+jw+12:.0f}" data-cy="{jy+jh/2:.0f}" data-below="{jy+jh+62:.0f}" style="font-size:40px">'+TT['n'][1]+'</div>'
mx,my,mw,mh=at('e_mt',P3)
note3=f'<div class="note" data-tx="{mx+mw/2:.0f}" data-ty="{my+mh+12:.0f}" data-below="{P3[1]+SZ["e_cc"][1]/2*P3[2]+46:.0f}" style="font-size:40px">'+TT['n'][2]+'</div>'
cards.append(page(5,TT['h'][4],TT['b'][4],i1+i2+i3+note1+note2+note3,s))
OUTD=D+'out/'+LANG+'/';os.makedirs(OUTD,exist_ok=True)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=shutil.which('google-chrome'),args=['--no-sandbox','--allow-file-access-from-files'])
    pg=b.new_page(viewport={'width':900,'height':1350},device_scale_factor=2)
    for k,h in enumerate(cards,1):
        open(OUTD+f'{k}.html','w').write(h);pg.goto(F(OUTD+f'{k}.html'));pg.wait_for_selector('body[data-done]');pg.wait_for_timeout(300)
        pg.screenshot(path=OUTD+f'{k}@2x.png')
        Image.open(OUTD+f'{k}@2x.png').convert('RGB').resize((900,1350),Image.LANCZOS).save(OUTD+f'{k}.png')
    b.close()
print('ok')
