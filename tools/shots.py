# -*- coding: utf-8 -*-
"""사용법 안내에 쓸 주요 화면을 메뉴 언어·화면비별로 뽑는다.

  python3 tools/shots.py [내보낼 폴더]

메뉴 언어 ko·en·de·fr, 모바일(390×844)과 태블릿(820×1180) 두 비율,
주요 화면 여섯 가지를 찍는다. 파일 이름은 <언어>_<비율>_<화면>.png 다.

주의: 이 환경은 구글 글꼴을 받아 올 수 없어 대체 글꼴로 그려진다. 짜임새와
차례를 보여 주기에는 쓸 만하지만, 글꼴까지 실제와 같아야 하는 안내서라면
기기에서 직접 찍은 것을 써야 한다.
"""
import io, os, sys, json, shutil, subprocess, threading, http.server, socketserver

HERE = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.normpath(os.path.join(HERE, '..', 'web'))
OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('--') else os.path.join(HERE, '..', '..', 'shots')
LANGS = ['ko', 'en', 'de', 'fr']
if '--lang' in sys.argv:            # 한 언어만 다시 뽑을 때
    LANGS = sys.argv[sys.argv.index('--lang') + 1].split(',')
SIZES = {'mobile': (390, 844), 'tablet': (820, 1180)}
if '--size' in sys.argv:            # 한 비율만 뽑을 때
    SIZES = {k: v for k, v in SIZES.items()
             if k in sys.argv[sys.argv.index('--size') + 1].split(',')}

# 보여 줄 번역 — 원어·라틴·영어에 메뉴 언어를 더한다
def show(l):
    d = {'he': True, 'gr': True, 'la': True, 'en': True}
    d[l] = True
    return d

W = 'const W=m=>new Promise(r=>setTimeout(r,m));'
# 화면마다: (파일 이름, 열 자리(책·장), 할 일)
SCENES = [
 ('1-read',   (0, 1),  ''),
 # 낱말 대응 — 창 1:1 의 God. 네 칸이 모두 짝을 가지는 낱말이라
 # 누르면 אֱלֹהִים · Deus · 하나님이 가 함께 켜진다.
 # 전에는 창 1:1 에 없는 light 를 찾게 해 아무것도 안 눌렸다.
 ('2-align',  (0, 1),  'let w=null;'
               'for(let i=0;i<10&&!w;i++){'
               ' w=[...document.querySelectorAll(\'.w[data-l="en"]\')]'
               '  .find(e=>e.textContent==="God");'
               ' if(!w)await W(250);}'
               'if(w)w.click();await W(1100);'),
 ('3-lexicon',(2, 27), 'const S=String.fromCharCode(49464,44180);'
               'let d=null;'
               'for(let i=0;i<8&&!d;i++){'
               ' d=[...document.querySelectorAll(".w.tm")]'
               '  .find(e=>e.dataset.l==="ko"&&e.textContent.indexOf(S)===0);'
               ' if(!d)await W(250);}'
               'if(d){d.click();await W(600);d.click();await W(1200);'
               ' window.scrollTo(0,0);await W(600);}'),
 ('5-book',   (0, 1),  'document.getElementById("bkb").click();await W(1400);'),
 ('6-settings',(0, 1), 'document.querySelector(\'[data-tab="set"]\').click();await W(1100);'),
 # 지도 — 지명 낱말(.pl)을 두 번 눌러 팝업을 연다. 지도는 그 안에 그려진다.

 # ── 소개문 기능 1~13 에 쓸 장면들 ──
 # 본문 여러 칸 (기능 1). 보여 줄 번역은 아래 show() 가 언어별로 정한다.
 ('8-origlex',(0, 1),  'const w=document.querySelector(\'.w[data-l="or"]\');'
               'if(w){w.click();await W(600);w.click();await W(1800);}'),
 ('9-person', (0, 5),  'const g=[...document.querySelectorAll(".w.pn")];'
               'const w=g[0];if(w){w.click();await W(600);w.click();await W(1800);}'),
 # 인용 연결. 스크롤하면 이 환경에서 빈 화면이 나와서, 세로가 넉넉한
 # 태블릿으로 스크롤 없이 잡는다.
 ('10-xref',  (57,4),  'const b=document.querySelector(".xr-btn");'
               'if(b){b.click();await W(1800);}'),
 ('11-memo',  (0, 1),  'const m=document.querySelector("#table .num .memo-btn");'
               'if(m){m.click();await W(1500);}'),
 ('12-highlight',(0,1),'const ws=[...document.querySelectorAll(\'.w[data-l="ko"]\')].slice(0,4);'
               'if(ws.length){const r=document.createRange();'
               'r.setStartBefore(ws[0]);r.setEndAfter(ws[ws.length-1]);'
               'const s=getSelection();s.removeAllRanges();s.addRange(r);'
               'document.dispatchEvent(new Event("selectionchange"));await W(1500);}'),
 ('13-many', (0, 1),  ''),     # 번역 여러 칸 — show() 가 전부 켠다
 ('14-search',(0, 1), 'const q=document.getElementById("q");q.value="유월절";'
               'const sl=document.getElementById("sl");if(sl)sl.value="ko";'
               'document.getElementById("sform").dispatchEvent(new Event("submit",{cancelable:true}));'
               'await W(6000);'),
 ('7-map',    (0, 2),  'const w=document.querySelector(".w.pl");'
               'if(w){w.click();await W(600);w.click();await W(2000);}'),
]


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


class Srv(socketserver.TCPServer):
    allow_reuse_address = True


def main():
    only = None
    if '--scene' in sys.argv:          # 한 장면만 다시 뽑을 때
        only = set(sys.argv[sys.argv.index('--scene') + 1].split(','))
    os.makedirs(OUT, exist_ok=True)
    src = io.open(os.path.join(WEB, 'index.html'), encoding='utf-8').read()
    os.chdir(WEB)
    srv = Srv(('127.0.0.1', 0), Quiet)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    port = srv.server_address[1]
    made = []
    try:
        for lang in LANGS:
            for sz, (w, h) in SIZES.items():
                for name, (bk, ch), act in SCENES:
                    if only and name not in only: continue
                    sh = show(lang)
                    if name == '13-many':
                        sh = {k: True for k in
                              ['he','gr','la','en','de','fr','ko','zh','es','it','ru','ja','pt']}
                    st = {'b': bk, 'c': ch, 'fs': 17.3, 'align': True, 'sv': 2,
                          'hlf': False, 'show': sh}
                    pre = ('<script>try{localStorage.setItem("tribiblia",%s);'
                           'localStorage.setItem("bp_lang","%s");}catch(e){}</script>\n'
                           % (json.dumps(json.dumps(st)), lang))
                    probe = ('<script>(async()=>{%s await W(2300);try{%s}catch(e){}'
                             'document.title="SHOT";})();</script>' % (W, act))
                    tmp = os.path.join(WEB, '_shot.html')
                    io.open(tmp, 'w', encoding='utf-8').write(
                        pre + src.replace('</body>', probe + '</body>'))
                    f = os.path.join(OUT, '%s_%s_%s.png' % (lang, sz, name))
                    try:
                      subprocess.run(
                        ['google-chrome', '--headless', '--disable-gpu', '--no-sandbox',
                         '--hide-scrollbars', '--window-size=%d,%d' % (w, h),
                         '--virtual-time-budget=17000', '--screenshot=' + f,
                         'http://127.0.0.1:%d/_shot.html?lang=%s' % (port, lang)],
                        capture_output=True, timeout=150)
                    except subprocess.TimeoutExpired:
                      print('  (늦어서 건너뜀) %s' % os.path.basename(f))
                    if os.path.exists(f):
                        made.append(f); print('  ' + os.path.basename(f))
    finally:
        srv.shutdown()
        p = os.path.join(WEB, '_shot.html')
        if os.path.exists(p): os.remove(p)
    print('\n%d장 뽑음 → %s' % (len(made), os.path.abspath(OUT)))


main()
