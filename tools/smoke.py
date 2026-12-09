#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""앱을 진짜로 띄워 보고 터지는 데가 있는지 본다.

`node --check` 는 문법만 본다. 선언하기도 전에 쓴 변수처럼 돌려 봐야만
드러나는 것은 못 잡는다. 실제로 그런 일로 책 정보 팝업이 통째로 열리지
않은 적이 있다 — 그때 이 도구를 만들었다.

  python3 tools/smoke.py
"""
import http.server, socketserver, threading, subprocess, tempfile, os, io, re, sys, json

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'web')
ROOT = os.path.normpath(ROOT)

# 눌러 볼 데. (이름, 그 자리에서 돌릴 JS)
STEPS = [
    ("첫 화면", "true"),
    ("책 정보 전구", "document.getElementById('bkb').click()"),
    ("기록 연대 단추", "document.querySelector('.bc-md[data-md=\"cp\"]').click()"),
    ("배경 연대 단추", "document.querySelector('.bc-md[data-md=\"sg\"]').click()"),
    ("팝업 닫기", "document.getElementById('lxx').click()"),
    ("낱말 누르기", "document.querySelector('.w').click()"),
    # 베타 배포 때 켠 설정의 신고·후원·제작사 칸 — 탭을 열고 단추가 그려졌는지, 후원 단추가 터지지 않는지
    ("설정 탭", "document.querySelector('#tabs button[data-tab=\"set\"]').click()"),
    # 후원 단추는 웹페이지판에만 있다 — 앱판(여기서 띄우는 것)에서는 없어야 맞다
    ("신고·후원 단추", "['stBug','stIdea','stMaker','stRpGh'].forEach(i=>{if(!document.getElementById(i))throw Error(i+' 없음')});"
                    "if(document.getElementById('stGive'))throw Error('앱판에 후원 단추가 보임');"
                    "window.open=()=>null;document.getElementById('stMaker').click()"),
]

PROBE = """
<script>
window.__e=[];
addEventListener("error",e=>__e.push("ERR "+e.message));
addEventListener("unhandledrejection",e=>__e.push("REJ "+(e.reason&&e.reason.message||e.reason)));
(async()=>{const W=m=>new Promise(r=>setTimeout(r,m));const L=[];
 await W(1800);
 for(const [nm,code] of __STEPS__){
   try{ (0,eval)(code); }catch(e){ __e.push("STEP "+nm+": "+e.message); }
   await W(900);
   if(__e.length){L.push(nm+" ✗");break;}
   L.push(nm+" ✓");
 }
 document.title="SMOKE "+L.join(" · ")+(__e.length?"  ||  "+__e.join(" ;; "):"");})();
</script>"""


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass      # 요청 줄로 화면을 덮지 않는다


class Srv(socketserver.TCPServer):
    allow_reuse_address = True           # 바로 다시 돌려도 자리가 잡히게


def serve():
    os.chdir(ROOT)
    srv = Srv(("127.0.0.1", 0), Quiet)   # 빈 포트를 알아서 고른다
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, srv.server_address[1]


def main():
    src = io.open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    probe = PROBE.replace('__STEPS__', json.dumps(STEPS, ensure_ascii=False))
    tmp = os.path.join(ROOT, '_smoke.html')
    io.open(tmp, 'w', encoding='utf-8').write(src.replace('</body>', probe + '</body>'))
    srv, port = serve()
    try:
        out = subprocess.run(
            ['google-chrome', '--headless', '--disable-gpu', '--no-sandbox',
             '--window-size=420,900', '--virtual-time-budget=20000', '--dump-dom',
             'http://127.0.0.1:%d/_smoke.html' % port],
            capture_output=True, timeout=120).stdout.decode('utf-8', 'replace')
    finally:
        srv.shutdown()
        os.remove(tmp)
    m = re.search(r'<title>SMOKE ([^<]*)</title>', out)
    if not m:
        print('앱이 아예 뜨지 않았습니다.'); return 1
    msg = m.group(1)
    print(msg)
    if '✗' in msg or 'ERR' in msg or 'REJ' in msg:
        print('\n터지는 데가 있습니다.'); return 1
    print('\n이상 없습니다.'); return 0


if __name__ == '__main__':
    sys.exit(main())
