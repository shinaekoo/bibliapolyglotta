# 소개문용 스크린샷 — 기능마다 서너 장씩 뽑는다.
#
# tools/shots.py 는 기능마다 한 장씩만 뽑는다. 소개문에 기능 하나를
# 서너 장으로 보여 주려고 따로 만들었다. 장면 이름은 f<기능번호><가나다>.
# 쓰기:  python3 tools/shots_intro.py <나갈 폴더> [--scene f01a,f02b]
import http.server, io, json, os, socketserver, subprocess, sys, threading

HERE = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(os.path.dirname(HERE), 'web')
OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('--') \
      else '/home/claude/shots-intro'
LANG = 'ko'
SIZE = (390, 844)
TABLET = (820, 1180)
BIG = {'f09a', 'f09b', 'f09c'}   # 태블릿 크기로 뽑을 장면
ALL13 = ['he','gr','la','en','de','fr','ko','zh','es','it','ru','ja','pt']

W = 'const W=m=>new Promise(r=>setTimeout(r,m));'

# 자주 쓰는 조각들
def tap_en(word):                       # 영어 낱말을 눌러 대응을 켠다
    return ("let w=null;for(let i=0;i<10&&!w;i++){"
            "w=[...document.querySelectorAll('.w[data-l=\"en\"]')]"
            ".find(e=>e.textContent===%s);if(!w)await W(250);}"
            "if(w)w.click();await W(1100);" % json.dumps(word))

def tap_lang(lang, word):               # 다른 언어 낱말을 눌러 대응을 켠다
    return ("let w=null;for(let i=0;i<10&&!w;i++){"
            "w=[...document.querySelectorAll('.w[data-l=\"%s\"]')]"
            ".find(e=>e.textContent===%s);if(!w)await W(250);}"
            "if(w)w.click();await W(1100);" % (lang, json.dumps(word)))

def dbl(sel, wait=1800):                # 두 번 눌러 팝업을 연다
    return ("const w=document.querySelector(%s);"
            "if(w){w.click();await W(600);w.click();await W(%d);"
            "window.scrollTo(0,0);await W(400);}" % (json.dumps(sel), wait))

def dbl_tm(ko_word):                    # 도감 — 한국어 표제어로 찾는다
    return ("const S=%s;let d=null;for(let i=0;i<10&&!d;i++){"
            "d=[...document.querySelectorAll('.w.tm')]"
            ".find(e=>e.dataset.l==='ko'&&e.textContent.indexOf(S)===0);"
            "if(!d)await W(250);}"
            "if(d){d.click();await W(600);d.click();await W(1300);"
            "window.scrollTo(0,0);await W(500);}" % json.dumps(ko_word))

def search(q, lang='ko'):
    return ("const q=document.getElementById('q');q.value=%s;"
            "const sl=document.getElementById('sl');if(sl)sl.value='%s';"
            "document.getElementById('sform')"
            ".dispatchEvent(new Event('submit',{cancelable:true}));"
            "await W(6000);" % (json.dumps(q), lang))

# (이름, (책, 장), 할 일, 보여 줄 칸 — None 이면 기본 넷)
SCENES = [
 # 1. 여러 본문 나란히
 ('f01a', (0, 1),  '',            None),
 ('f01b', (0, 1),  '',            ALL13),
 ('f01c', (18, 23), '',           None),      # 시편 23
 ('f01d', (42, 1),  '',           None),      # 요한복음 1 — 그리스어

 # 2. 낱말 대 낱말 대응
 ('f02a', (0, 1),  tap_en('God'),              None),
 ('f02b', (0, 1),  tap_lang('ko', '천지를'),    None),
 ('f02c', (0, 1),  dbl('.w[data-l="or"]', 300), None),
 ('f02d', (18, 23), tap_en('shepherd'),         None),

 # 3. 원어 풀이
 ('f03a', (0, 1),  dbl('.w[data-l="or"]'),  None),
 ('f03b', (42, 1), dbl('.w[data-l="or"]'),  None),
 ('f03c', (39, 5), dbl('.w[data-l="or"]'),  None),

 # 4. 인물
 ('f04a', (0, 5),  '',                None),
 ('f04b', (0, 5),  dbl('.w.pn'),      None),
 ('f04c', (39, 1), dbl('.w.pn'),      None),

 # 5. 지명과 지도
 ('f05a', (0, 2),  dbl('.w.pl', 2200), None),
 ('f05b', (5, 6),  dbl('.w.pl', 2200), None),
 ('f05c', (43, 16), dbl('.w.pl', 2200), None),

 # 6. 도감
 ('f06a', (2, 27), dbl_tm('세겔'),     None),
 ('f06b', (39, 20), dbl_tm('데나리온'), None),
 ('f06c', (2, 19), dbl_tm('에바'),     None),

 # 7. 책 정보
 ('f07a', (0, 1),  'document.getElementById("bkb").click();await W(1500);', None),
 ('f07b', (44, 1), 'document.getElementById("bkb").click();await W(1500);', None),
 ('f07c', (40, 1), 'document.getElementById("bkb").click();await W(1500);', None),

 # 8. 그 시대의 세계사 — 책 정보 안 '기록' 칸
 ('f08a', (0, 1),  'document.getElementById("bkb").click();await W(1500);'
                   'const t=[...document.querySelectorAll(".bc-tabs button")];'
                   'if(t[1]){t[1].click();await W(1200);}', None),
 ('f08b', (26, 1), 'document.getElementById("bkb").click();await W(1500);'
                   'const t=[...document.querySelectorAll(".bc-tabs button")];'
                   'if(t[1]){t[1].click();await W(1200);}', None),

 ('f08c', (1, 1),  'document.getElementById("bkb").click();await W(1500);'
                   'const t=[...document.querySelectorAll(".bc-tabs button")];'
                   'if(t[1]){t[1].click();await W(1200);}', None),

 # 9. 신약이 인용한 구약
 ('f09a', (57, 4), 'const b=document.querySelector(".xr-btn");'
                   'if(b){b.click();await W(1900);}', None),
  ('f09b', (57, 5), 'const b=document.querySelector(".xr-btn");'
                   'if(b){const row=b.closest(".row");'
                   ' const t=document.getElementById("table");'
                   ' let n=row.previousElementSibling;'
                   ' while(n&&!n.classList.contains("hd")){'
                   '  const p=n.previousElementSibling;n.remove();n=p;}'
                   ' await W(300);b.click();await W(1900);}', None),
  ('f09c', (57, 10), 'const b=document.querySelector(".xr-btn");'
                   'if(b){const row=b.closest(".row");'
                   ' const t=document.getElementById("table");'
                   ' let n=row.previousElementSibling;'
                   ' while(n&&!n.classList.contains("hd")){'
                   '  const p=n.previousElementSibling;n.remove();n=p;}'
                   ' await W(300);b.click();await W(1900);}', None),

 # 10. 묵상 메모
 ('f10a', (0, 1),  'const m=document.querySelector("#table .num .memo-btn");'
                   'if(m){m.click();await W(1600);}', None),
 ('f10b', (0, 1),  'const m=document.querySelector("#table .num .memo-btn");'
                   'if(m){m.click();await W(1300);'
                   ' const ta=document.getElementById("mmTa");'
                   ' if(ta){ta.value="태초에 — 시간이 시작되기 전에 이미 계신 분. "'
                   '  +"창조는 그분이 하신 첫 일이 아니라, 그분이 누구신지가 먼저다.";'
                   '  ta.dispatchEvent(new Event("input",{bubbles:true}));await W(400);'
                   '  const sv=document.getElementById("mmSave");'
                   '  if(sv){sv.click();await W(1000);}}}'
                   'document.querySelector(\'[data-tab="memo"]\').click();'
                   'await W(1500);', None),

 ('f10c', (0, 1),  'const m=document.querySelector("#table .num .memo-btn");'
                   'if(m){m.click();await W(1300);'
                   ' const ta=document.getElementById("mmTa");'
                   ' if(ta){ta.value="빛이 먼저 있고 해와 달은 넷째 날에 온다. "'
                   '  +"빛은 해에서 나오는 것이 아니라는 뜻으로 읽힌다.";'
                   '  ta.dispatchEvent(new Event("input",{bubbles:true}));await W(400);'
                   '  const sv=document.getElementById("mmSave");'
                   '  if(sv){sv.click();await W(900);}}}'
                   'document.querySelector(\'[data-tab="memo"]\').click();await W(1300);'
                   'const t=[...document.querySelectorAll("button")]'
                   ' .find(e=>e.textContent.trim()==="본문순");'
                   'if(t){t.click();await W(1200);}', None),

 # 11. 하이라이트
 ('f11a', (0, 1),  'const ws=[...document.querySelectorAll(\'.w[data-l="ko"]\')]'
                   '.slice(0,4);if(ws.length){const r=document.createRange();'
                   'r.setStartBefore(ws[0]);r.setEndAfter(ws[ws.length-1]);'
                   'const s=getSelection();s.removeAllRanges();s.addRange(r);'
                   'document.dispatchEvent(new Event("selectionchange"));'
                   'await W(1600);}', None),
 ('f11b', (18, 23), 'const ws=[...document.querySelectorAll(\'.w[data-l="ko"]\')]'
                   '.slice(0,3);if(ws.length){const r=document.createRange();'
                   'r.setStartBefore(ws[0]);r.setEndAfter(ws[ws.length-1]);'
                   'const s=getSelection();s.removeAllRanges();s.addRange(r);'
                   'document.dispatchEvent(new Event("selectionchange"));'
                   'await W(1600);}', None),

 ('f11c', (42, 3),  'const ws=[...document.querySelectorAll(\'.w[data-l="en"]\')]'
                   '.slice(0,9);if(ws.length){const r=document.createRange();'
                   'r.setStartBefore(ws[0]);r.setEndAfter(ws[ws.length-1]);'
                   'const s=getSelection();s.removeAllRanges();s.addRange(r);'
                   'document.dispatchEvent(new Event("selectionchange"));'
                   'await W(1600);}', None),

 # 12. 검색
 ('f12a', (0, 1), search('유월절', 'ko'), None),
 ('f12b', (0, 1), search('shepherd', 'en'), None),
 ('f12c', (0, 1), search('사랑', 'ko'), None),

 # 13. 읽기 환경과 메뉴 언어
 ('f13a', (0, 1), 'document.querySelector(\'[data-tab="set"]\').click();'
                  'await W(1300);', None),
 ('f13b', (0, 1), 'document.querySelector(\'[data-tab="set"]\').click();'
                  'await W(1200);'
                  'const s=document.getElementById("stLang");'
                  'if(s){s.focus();await W(600);}', None),
]


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


class Srv(socketserver.TCPServer):
    allow_reuse_address = True


def main():
    only = None
    if '--scene' in sys.argv:
        only = set(sys.argv[sys.argv.index('--scene') + 1].split(','))
    os.makedirs(OUT, exist_ok=True)
    src = io.open(os.path.join(WEB, 'index.html'), encoding='utf-8').read()
    os.chdir(WEB)
    srv = Srv(('127.0.0.1', 0), Quiet)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    port = srv.server_address[1]
    made = []
    try:
        for name, (bk, ch), act, cols in SCENES:
            if only and name not in only:
                continue
            sh = {'he': True, 'gr': True, 'la': True, 'en': True, LANG: True}
            if cols:
                sh = {k: True for k in cols}
            st = {'b': bk, 'c': ch, 'fs': 17.3, 'align': True, 'sv': 2,
                  'hlf': False, 'show': sh}
            pre = ('<script>try{localStorage.setItem("tribiblia",%s);'
                   'localStorage.setItem("bp_lang","%s");}catch(e){}</script>\n'
                   % (json.dumps(json.dumps(st)), LANG))
            probe = ('<script>(async()=>{%s await W(2300);try{%s}catch(e){}'
                     'document.title="SHOT";})();</script>' % (W, act))
            tmp = os.path.join(WEB, '_shot.html')
            io.open(tmp, 'w', encoding='utf-8').write(
                pre + src.replace('</body>', probe + '</body>'))
            w, h = TABLET if name in BIG else SIZE
            f = os.path.join(OUT, '%s.png' % name)
            try:
                subprocess.run(
                    ['google-chrome', '--headless', '--disable-gpu', '--no-sandbox',
                     '--hide-scrollbars', '--window-size=%d,%d' % (w, h),
                     '--virtual-time-budget=17000', '--screenshot=' + f,
                     'http://127.0.0.1:%d/_shot.html?lang=%s' % (port, LANG)],
                    capture_output=True, timeout=150)
            except subprocess.TimeoutExpired:
                print('  (늦어서 건너뜀) %s' % name)
            if os.path.exists(f):
                made.append(f)
                print('  ' + name)
    finally:
        srv.shutdown()
        p = os.path.join(WEB, '_shot.html')
        if os.path.exists(p):
            os.remove(p)
    print('\n%d장 뽑음 → %s' % (len(made), os.path.abspath(OUT)))


main()
