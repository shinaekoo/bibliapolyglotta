#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""메뉴 언어 점검 — 메뉴 언어마다 앱을 실제로 띄워 보고, 화면에 한국어가 남은 자리를 찾는다.

  python3 tools/i18n_check.py            # 한국어를 뺀 모든 메뉴 언어
  python3 tools/i18n_check.py en ja      # 고른 언어만

메뉴 언어를 영어·일본어 등으로 바꿨는데 단추·안내·창에 한글이 보이면, 그 자리의 글이
번역되지 않은 것이다. 성경 본문(낱말 칸)과 언어 이름('한국어', '개역한글', 열 표시 '한')은
일부러 한글이므로 뺀다.

훑어보는 화면: 첫 화면 · 책 정보 · 원어 낱말 창 · 라틴어 낱말 창 · 신고 판 · 검색 결과 ·
인물 창(행 25 아그립바 — 덧붙인 설명이 있는 사람) · 지명 창 · 도감(출 25) · 히브리서 구약 인용(히 1) · 묵상 탭 · 설정 탭(접힌 칸을 모두 펼쳐서).

영어가 남은 자리도 찾는다: 영어 메뉴로 먼저 띄워 화면의 글을 모아 두고, 다른 언어에서
그와 똑같은 글(낱말 셋 이상)이 보이면 번역되지 않은 것으로 센다. 원천 자료가 영어인 사전
풀이(STEPBible 인물·지명 설명, Easton·Smith 사전, Whitaker 뜻)는 한국어 메뉴에서도 영어라 뺀다.
"""
import http.server, socketserver, threading, subprocess, os, io, re, sys, json

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'web'))
LANGS = ['en', 'de', 'fr', 'zh', 'ja', 'es', 'pt', 'it', 'id']
EN_OK = {'King James', 'Whitaker’s Words', 'Textus Receptus', 'English · 1769'}   # 고유 이름이라 영어 그대로인 것
import re as _re
EN_OK_RE = _re.compile(r'^\S.* · \d{4}$|  ↔  |^Sources: |^indeclinable')   # 프랑스어 Sources·스페인어 indeclinable 은 영어와 철자가 같을 뿐   # 번역 이름표('English · 1769'), 신고 한 줄
# 일부러 한글인 것 — 언어·번역 이름
OK = {'한국어', '개역한글', '한'}

PROBE = r"""
<script>
(async()=>{const W=m=>new Promise(r=>setTimeout(r,m));const out={};const errs=[];
addEventListener("error",e=>errs.push(e.message));
const HAN=/[가-힣]/;
const ALL=new Set();
function grab(name){
  const got=new Set();
  // 영어 비교용: 화면 글 전부 (본문 제외)
  (function(){const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let n;
    while((n=w.nextNode())){const el=n.parentElement;if(!el||el.closest('script,style,[data-l],.w,.tx,.vt,#stLang,.st-ord,.st-pv,.foot,.lxp-ko,.cc-list,.xr-tx,.sr .st,.lxp-og,.lxp-mean,.lxp-wen,.rp-line,#rpLn,.xr-it .r,.dict-sec,.dict-mean,.pn-names,.gp-names,.plp-gl,.plp-alt,.src-en,#ordef,.orp-def,.axp a,#ormean'))continue;
      const cs=getComputedStyle(el);if(cs.display==="none"||cs.visibility==="hidden"||el.closest('[hidden]'))continue;
      const t=n.textContent.trim();if(t.split(/\s+/).length>=3&&/[A-Za-z]{3}/.test(t))ALL.add(name+"\u0001"+t.slice(0,120));}})();
  const skip=el=>el.closest('[data-l],.w,.tx,.vt,.ln .tx,#stLang,.st-ord,.st-pv,.foot,.lxp-ko,.cc-list');
  const walk=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
  let n;while((n=walk.nextNode())){const el=n.parentElement;if(!el||el.closest('script,style'))continue;
    const cs=getComputedStyle(el);if(cs.display==="none"||cs.visibility==="hidden"||el.closest('[hidden]'))continue;
    const t=n.textContent.trim();if(t&&HAN.test(t)&&!skip(el))got.add(t.slice(0,80));}
  document.querySelectorAll('[title],[aria-label],[placeholder]').forEach(el=>{
    if(skip(el))return;
    for(const a of ['title','aria-label','placeholder']){const v=el.getAttribute(a);if(v&&HAN.test(v))got.add('@'+a+' '+v.slice(0,60));}});
  out[name]=[...got];
}
// 책·장 고르기 → 이동 단추 (앱 함수는 바깥에서 부를 수 없으므로 화면 조작으로)
const nav=(b,c)=>{const bk=document.getElementById('book');bk.value=b;bk.dispatchEvent(new Event('change'));
  const ch=document.getElementById('chap');ch.value=c;ch.dispatchEvent(new Event('change'));document.getElementById('go').click();};
const tryDo=async(nm,f,ms=900)=>{try{f();}catch(e){errs.push(nm+": "+e.message);}await W(ms);};
await W(2500);
grab("첫 화면");
await tryDo("책 정보",()=>document.getElementById('bkb').click());grab("책 정보");
await tryDo("닫기",()=>document.getElementById('lxx')&&document.getElementById('lxx').click(),400);
await tryDo("원어 낱말",()=>document.querySelector('.w[data-l="or"]').click());grab("원어 낱말 창");
await tryDo("닫기",()=>document.getElementById('lxx')&&document.getElementById('lxx').click(),400);
await tryDo("라틴어 낱말",()=>{const w=document.querySelector('.w[data-l="la"]');w.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true}));});grab("라틴어 낱말 창");
await tryDo("닫기",()=>document.getElementById('lxx')&&document.getElementById('lxx').click(),400);
await tryDo("영어 낱말",()=>{const w=[...document.querySelectorAll('.w[data-l="en"]')].find(e=>e.textContent==="God")||document.querySelector('.w[data-l="en"]');w.click();});grab("낱말 누른 뒤");
await tryDo("신고 깃발",()=>{const c=document.getElementById('rpChip');if(c&&!c.hidden)c.click();});grab("신고 판");
await tryDo("신고 닫기",()=>{const b=document.querySelector('#rpBox button[data-rp="x"],#rpX');b&&b.click();},300);
await tryDo("검색",()=>{document.getElementById('q').value='light';document.getElementById('sgo').click();},2500);grab("검색 결과");
await tryDo("검색 닫기",()=>{const x=document.getElementById('spx')||document.querySelector('#sp .lxp-x,#sp button');x&&x.click();},400);
// 인물·지명 창은 같은 낱말을 두 번 눌러야 열린다 (첫 번째는 짝 강조)
const twice=async w=>{w.click();await W(500);w.click();};
await tryDo("행 25",()=>nav(43,25),2500);
await tryDo("인물",()=>{const w=[...document.querySelectorAll('.w.pn')].find(e=>/Agrippa/.test(e.textContent))||document.querySelector('.w.pn');twice(w);},2500);grab("인물 창(아그립바)");
await tryDo("닫기",()=>document.getElementById('lxx')&&document.getElementById('lxx').click(),400);
await tryDo("지명",()=>{const w=document.querySelector('.w.pl:not(.pn)')||document.querySelector('.w.pl');twice(w);},2500);grab("지명 창");
await tryDo("닫기",()=>document.getElementById('lxx')&&document.getElementById('lxx').click(),400);
await tryDo("히 1",()=>nav(57,1),2500);
await tryDo("인용",()=>{const b=document.querySelector('.xr-btn');b.click();},1500);
await tryDo("인용 펼치기",()=>document.querySelectorAll('details.xr-it').forEach(d=>d.open=true),800);grab("히브리서 인용");
await tryDo("책 정보 2",()=>document.getElementById('bkb').click(),1200);grab("책 정보(히브리서)");
await tryDo("닫기",()=>document.getElementById('lxx')&&document.getElementById('lxx').click(),400);
// 도감: 출 25 의 원어 낱말을 차례로 눌러 도감 칸이 뜨는 것을 찾는다 (성소·성막)
await tryDo("출 25",()=>nav(1,25),2500);
await (async()=>{try{const ws=[...document.querySelectorAll('.w[data-l="or"]')].slice(0,160);
  for(const w of ws){w.click();await W(150);w.click();await W(300);if(document.querySelector('.axp-sec'))break;
    const x=document.getElementById('lxx');x&&x.click();}}catch(e){errs.push("도감: "+e.message);}})();
grab("도감");
if(!document.querySelector('.axp-sec'))errs.push("도감 칸을 찾지 못함");
await tryDo("닫기",()=>document.getElementById('lxx')&&document.getElementById('lxx').click(),400);
await tryDo("묵상 탭",()=>document.querySelector('#tabs button[data-tab="memo"]').click());grab("묵상 탭");
await tryDo("설정 탭",()=>{document.querySelector('#tabs button[data-tab="set"]').click();});
await tryDo("펼치기",()=>document.querySelectorAll('#stBody details').forEach(d=>d.open=true),500);grab("설정 탭");
document.title="I18N "+JSON.stringify({out,errs,all:[...ALL]});
})();
</script>"""


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


class Srv(socketserver.TCPServer):
    allow_reuse_address = True


def main(argv):
    langs = argv or LANGS
    src = io.open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    tmp = os.path.join(ROOT, '_i18n.html')
    io.open(tmp, 'w', encoding='utf-8').write(src.replace('</body>', PROBE + '</body>'))
    os.chdir(ROOT)
    srv = Srv(("127.0.0.1", 0), Quiet)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    bad = 0
    en_seen = set()
    try:
        for L in langs:
            dom = subprocess.run(
                ['google-chrome', '--headless', '--disable-gpu', '--no-sandbox', '--window-size=1200,900',
                 '--virtual-time-budget=120000', '--dump-dom',
                 'http://127.0.0.1:%d/_i18n.html?lang=%s' % (srv.server_address[1], L)],
                capture_output=True, timeout=400).stdout.decode('utf-8', 'replace')
            m = re.search(r'<title>I18N (.*?)</title>', dom, re.S)
            if not m:
                print(f'[{L}] 앱이 뜨지 않았습니다'); bad += 1; continue
            import html as H
            r = json.loads(H.unescape(m.group(1)))
            # 같은 글이 여러 화면에 걸리면 처음 나온 화면에만 적는다
            seen, left = set(), {}
            for k, v in r['out'].items():
                left[k] = [x for x in v if x not in OK and x not in seen]
                seen.update(v)
            n = sum(len(v) for v in left.values())
            print(f'[{L}] 한글이 남은 자리 {n}' + (f' · 오류 {len(r["errs"])}' if r['errs'] else ''))
            for k, v in left.items():
                for x in v: print(f'    {k}: {x}')
            for e in r['errs']: print('    오류:', e)
            bad += n + len(r['errs'])
            # 영어가 그대로 남은 글
            texts = [x.split('\u0001', 1) for x in r.get('all', [])]
            if L == 'en':
                en_seen = {t for _k, t in texts}
            elif en_seen:
                left_en = sorted({(k, t) for k, t in texts if t in en_seen and t not in EN_OK and not EN_OK_RE.search(t)})
                if left_en:
                    print(f'    영어가 남은 자리 {len(left_en)}')
                    for k, t in left_en[:40]: print(f'      {k}: {t}')
                bad += len(left_en)
    finally:
        srv.shutdown()
        os.remove(tmp)
    print('\n이상 없습니다.' if not bad else f'\n고칠 자리 {bad}곳')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
