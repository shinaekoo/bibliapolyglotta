# 구글 플레이 그래픽 이미지(1024×500, 영어) — 화면 세 장과 기능 여덟 가지. 결과: store/play-feature-en.png
# 먼저 tools/build_store.py --only play-phone --lang en 으로 스크린샷을 만든다.
import sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import make_icons as mi
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BG=(0xFB,0xF7,0xEE);INK=(0x15,0x34,0x52);GOLD=(0xC9,0x8E,0x2B);SUB=(0x55,0x66,0x77)
F=R+'/web/fonts/'
def font(n,s): return ImageFont.truetype(F+n,s)
W,H=1024,500
im=Image.new('RGBA',(W,H),BG+(255,))
# 오른쪽: 화면 세 장(기기 테두리 없이 둥근 카드)
shots=['02-05b.png','04-07b.png','01-04b.png']
def card(fn,w,crop_top=0):
    s=Image.open(f'{R}/store/screenshots/play-phone/en/{fn}').convert('RGBA')
    s=s.crop((0,crop_top,1080,1920))
    h=int(w*s.size[1]/s.size[0]);s=s.resize((w,h),Image.LANCZOS)
    m=Image.new('L',s.size,0);ImageDraw.Draw(m).rounded_rectangle((0,0,w-1,h-1),radius=18,fill=255)
    out=Image.new('RGBA',s.size,(0,0,0,0));out.paste(s,(0,0),m)
    return out
def shadow(c,blur=14,alpha=70):
    sh=Image.new('RGBA',(c.size[0]+60,c.size[1]+60),(0,0,0,0))
    a=c.split()[3].point(lambda v:alpha if v else 0)
    blk=Image.new('RGBA',c.size,(20,30,45,255));blk.putalpha(a)
    sh.paste(blk,(30,36),blk);return sh.filter(ImageFilter.GaussianBlur(blur))
pos=[(572,126,0,0),(800,106,0,0),(676,66,0,0)]
cards=[card(shots[0],214,525),card(shots[1],214,525),card(shots[2],236,525)]
for (x,y,w,_),c in [(pos[0],cards[0]),(pos[1],cards[1])]:
    im.alpha_composite(shadow(c),(x-30,y-30));im.alpha_composite(c,(x,y))
c=cards[2];x,y=pos[2][0],pos[2][1]
im.alpha_composite(shadow(c,16,90),(x-30,y-30));im.alpha_composite(c,(x,y))
# 아래로 넘치는 부분은 배경으로 흐리게 끊는다
fade=Image.new('RGBA',(W,90),(0,0,0,0));fd=ImageDraw.Draw(fade)
for i in range(90): fd.line([(0,i),(W,i)],fill=BG+(int(255*(i/89)**1.4),))
im.alpha_composite(fade,(0,H-90))
# 왼쪽: 로고·제목·기능
logo=mi.trim(Image.open(R+'/web/wordmark.png').convert('RGBA'))
lg=logo.resize((int(logo.size[0]*44/logo.size[1]),44),Image.LANCZOS);im.alpha_composite(lg,(46,52))
d=ImageDraw.Draw(im)
t=font('sourceserif4.woff',33)
d.text((46,122),"The Bible in its original",font=t,fill=INK)
d.text((46,160),"languages, linked word by word",font=t,fill=INK)
d.rectangle((46,212,96,215),fill=GOLD)
feats=[("Greek & Hebrew","+ Latin Vulgate"),("12 languages","side by side"),("Tap a word","see it in every language"),
       ("Lexicon","forms, grammar, usage"),("People & places","with maps"),("Bible dictionaries","& timelines"),
       ("Search","across translations"),("Notes","& highlights")]
fb=font('plexsanskr-semibold.woff',17);fs=font('plexsanskr.woff',14)
x0,y0,cw,rh=46,236,265,58
for i,(a,b) in enumerate(feats):
    cx=x0+(i%2)*cw;cy=y0+(i//2)*rh
    d.ellipse((cx,cy+6,cx+9,cy+15),fill=GOLD)
    d.text((cx+18,cy),a,font=fb,fill=INK);d.text((cx+18,cy+23),b,font=fs,fill=SUB)
im.convert('RGB').save(R+'/store/play-feature-en.png')
print('ok')
