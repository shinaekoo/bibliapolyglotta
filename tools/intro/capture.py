# 소개 이미지용 화면 조각 찍기 — 사용법은 compose.py 머리말
import sys,json,shutil;import os;_R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));sys.path.insert(0,_R)
import build_guide as bg
from playwright.sync_api import sync_playwright
srv,port=bg.serve(os.path.join(os.path.dirname(_R),'web'))
SHOW={"he":True,"gr":True,"la":True,"en":True,"es":False,"it":False,"de":False,"fr":False,"ko":False,"zh":False,"ru":False,"ja":False,"pt":False}
_L=sys.argv[2] if len(sys.argv)>2 else 'en'
_extra=[_L] if _L in SHOW and _L not in ('en',) else []
for k in (list(dict.fromkeys(_extra+['es','it']))[:2] if _extra else ['es','it']): SHOW[k]=True
LANG=sys.argv[2] if len(sys.argv)>2 else 'en'
O=os.environ.get('INTRO_WORK','/tmp/intro')+'/'+LANG+'/'
import os;os.makedirs(O,exist_ok=True)
CLIP={};MK={}
def mk(pg,name,key,js):
    r=pg.evaluate('(()=>{const e=('+js+');if(!e)return null;const r=e.getBoundingClientRect();return [r.left,r.top,r.width,r.height]})()')
    c=CLIP[name]
    MK[key]=None if r is None else [name,r[0]-c['x'],r[1]-c['y'],r[2],r[3],c['width'],c['height']];print(key,MK[key])
T=lambda sel,rx: "[...document.querySelectorAll('%s')].find(e=>/%s/.test(e.textContent))"%(sel,rx)
def union(pg,sels):
    return pg.evaluate("""(ss)=>{let x0=1e9,y0=1e9,x1=-1e9,y1=-1e9;for(const s of ss){const e=document.querySelector(s);if(!e)continue;const r=e.getBoundingClientRect();
      x0=Math.min(x0,r.left);y0=Math.min(y0,r.top);x1=Math.max(x1,r.right);y1=Math.max(y1,r.bottom);}
      const L=document.getElementById('lxp').getBoundingClientRect();return {x:L.left,y:y0-2,width:L.width,height:y1-y0+6}}""",sels)
def shot(pg,name,sels,scroll=None):
    if scroll: pg.evaluate("(s)=>{const e=document.querySelector(s);const l=document.getElementById('lxp');l.scrollTop=0;const sc=e.closest('.lxp-body')||l;e.scrollIntoView({block:'start'});}",scroll);pg.wait_for_timeout(500)
    c=union(pg,sels);pg.screenshot(path=O+name+'.png',clip=c);print(name,c);CLIP[name]=c;return c
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=shutil.which('google-chrome'),args=['--no-sandbox','--hide-scrollbars'])
    def page(W=780):
        ctx=b.new_context(viewport={'width':W,'height':2400},device_scale_factor=2,is_mobile=True,has_touch=True)
        ctx.add_init_script("localStorage.setItem('tribiblia',JSON.stringify({sv:2,show:%s}));localStorage.setItem('bp_lang','%s');"%(json.dumps(SHOW),LANG))
        pg=ctx.new_page();pg.goto(f'http://127.0.0.1:{port}/index.html?lang={LANG}&ob=0');pg.wait_for_timeout(3500)
        pg.add_style_tag(content='#rpChip{display:none!important} .lxp-x,#lxp .lxp-hd button{visibility:hidden!important} #tabs{display:none!important} #lxp{max-height:none!important;top:0!important;bottom:auto!important;overflow:visible!important}')
        return ctx,pg
    for which in sys.argv[1]:
        ctx,pg=page(560 if which=='a' else 780)
        if which=='a':
            bg.nav(pg,42,3,16);bg.to_verse(pg,16)
            sel,w=bg.mark(pg,16,bg.wc(LANG,bg.W04));bg.tap(pg,sel,1)
            c=pg.evaluate("(()=>{const r=document.querySelector('.row[data-a=\"v16\"]').getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height}})()");pg.screenshot(path=O+'a_row.png',clip=c);CLIP['a_row']=c
            
            sel,w=bg.mark(pg,16,[('or','ἠγάπησεν',None)]);bg.tap(pg,sel,2)
            shot(pg,'a_hd',['#lxp .lxp-hd','#lxp .lxp-sec'])
            shot(pg,'a_def',['#lxp .orp-def'],'#lxp .orp-def')
        if which=='b':
            bg.nav(pg,18,57,7);bg.to_verse(pg,7)
            sel,w=bg.mark(pg,7,[('or','נָכוֹן',None)]);bg.tap(pg,sel,2)
            shot(pg,'b_hd',['#lxp .lxp-hd','#lxp .lxp-sec']);mk(pg,'b_hd','b_word',"document.querySelector('#lxp .lxp-hd').firstElementChild")
            ok=pg.evaluate("""()=>{const bs=[...document.querySelectorAll('#lxp .lxp-cc button')];const t=bs.find(b=>/\\s7[:.,]10\\s*$/.test(b.textContent))||bs.find(b=>/\\d+:\\d+/.test(b.textContent));if(t){t.click();return t.textContent}return null}""");print('chip',ok);pg.wait_for_timeout(2000)
            shot(pg,'b_cc',['#lxp .lxp-cc'],'#lxp .lxp-cc');mk(pg,'b_cc','b_title',"document.querySelector('#lxp .lxp-cc').firstElementChild");mk(pg,'b_cc','b_ps',T('#lxp .lxp-cc button','Psalms'));mk(pg,'b_cc','b_ezr',"[...document.querySelectorAll('#lxp .lxp-cc button')].find(e=>/7[:.,]10/.test(e.textContent))")
        if which=='c':
            bg.nav(pg,8,7,5);bg.tap(pg,'#bkb')
            pg.evaluate("document.querySelectorAll('#lxp dl.lxp-al').forEach((e,i)=>e.setAttribute('data-q','al'+i))");shot(pg,'c_top',['#lxp .lxp-hd','#lxp [data-q=al0]','#lxp [data-q=al1]','#lxp [data-q=al2]']);mk(pg,'c_top','c_title',"document.querySelector('#lxp .lxp-hd').firstElementChild")
            shot(pg,'c_tl',['#lxp .lxp-sec'],'#lxp .lxp-sec');mk(pg,'c_tl','c_bar',"document.querySelector('#lxp .lxp-sec text.bc-nm')")
        if which=='d':
            bg.nav(pg,8,7,5);bg.to_verse(pg,5)
            sel,w=bg.mark(pg,5,[('en','Mizpeh',None)]);bg.tap(pg,sel,2);pg.wait_for_timeout(2500)
            shot(pg,'d_top',['#lxp .lxp-hd','#lxp .lxp-mean','#lxp .lxp-cc']);mk(pg,'d_top','d_name',"document.querySelector('#lxp .lxp-hd').firstElementChild")
            shot(pg,'d_mod',['#lxp .plp-mod'],'#lxp .plp-mod')
            pg.evaluate("document.querySelectorAll('#lxp .lxp-cc').forEach((e,i)=>e.setAttribute('data-q','cc'+i))");shot(pg,'d_cc',['#lxp [data-q=cc1]'],'#lxp [data-q=cc1]')
        if which=='e':
            bg.nav(pg,8,16,13);bg.to_verse(pg,13)
            sel,w=bg.mark(pg,13,[('en','David',None)]);bg.tap(pg,sel,2)
            shot(pg,'e_top',['#lxp .lxp-hd','#lxp .lxp-mean']);mk(pg,'e_top','e_name',"document.querySelector('#lxp .lxp-hd').firstElementChild")
            shot(pg,'e_fam',['#lxp .pn-fam'],'#lxp .pn-fam');mk(pg,'e_fam','e_boaz',"(()=>{const d=[...document.querySelectorAll('#lxp .pn-fam dt')][5];return d&&d.nextElementSibling.querySelector('button')})()");mk(pg,'e_fam','e_jesus',"(()=>{const d=[...document.querySelectorAll('#lxp .pn-fam dt')][6];return d&&[...d.nextElementSibling.querySelectorAll('button')].find(b=>/31/.test(b.textContent))})()")
            shot(pg,'e_cc',['#lxp .lxp-cc'],'#lxp .lxp-cc');mk(pg,'e_cc','e_mt',"document.querySelector('#lxp .lxp-cc button[data-bk=\\'39\\']')")
        ctx.close()
    b.close()
    old={}
    try: old=json.load(open(O+'marks.json'))
    except Exception: pass
    old.update(MK);json.dump(old,open(O+'marks.json','w'),ensure_ascii=False)
