#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""사용법 안내(guide/index.html)를 실제 화면으로 만든다.

  python3 tools/build_guide.py            # 화면을 새로 찍고(오래 걸림) 안내 HTML 을 만든다
  python3 tools/build_guide.py --only app # 한 판만 다시 찍기 (app·tablet·web·mweb)
  python3 tools/build_guide.py --html     # 찍어 둔 그림으로 HTML 만 다시

처음 안을 Connect Bible 사용자 안내 v2(ChatGPT 로 만든 독립 HTML)에서 받아, 모양(tools/guide/guide.css)과
움직임(tools/guide/guide.js)은 그대로 쓰고 다음을 바꿨다.
  - 그림은 이 도구가 지금 앱을 띄워 찍는다. 반짝이는 표시(누를 곳)의 좌표도 손으로 적지 않고
    그 순간 요소의 실제 자리에서 잰다 → 화면이 바뀌면 이 도구만 다시 돌리면 맞는다.
  - 모바일 웹(800px 이하)은 앱 화면을 빌려 쓰지 않고 웹페이지판을 휴대폰 크기로 찍는다.
  - 모든 '결과' 단계 앞에 '누를 곳' 단계를 둔다(책 정보·구약 인용·설정도).
결과
  앱판  web/guide/            (휴대폰 app-*, 태블릿 tablet-*) — 앱에 들어간다
  웹판  tools/webassets/guide/ (데스크톱 web-*, 모바일 웹 mweb-*) — make_web.py 가 guide/ 로 옮긴다
  찍은 원본은 tools/guide/shots/ (저장소에는 안 올린다)
필요: playwright(python), google-chrome
"""
import argparse, functools, html, http.server, json, os, shutil, socketserver, subprocess, sys, threading

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.dirname(HERE)
G = os.path.join(HERE, 'guide')
SHOTS = os.path.join(G, 'shots')
# 판: (웹 자료, 화면 크기, 배율, 모바일)
DEV = {'app': ('app', (430, 932), 2, True), 'tablet': ('app', (1024, 1366), 1.5, True),
       'web': ('web', (1440, 900), 1.5, False), 'mweb': ('web', (390, 844), 2, True)}

# ── 안내 글 ─────────────────────────────────────────────────────────────
# 단계: (이름, 설명, 그림 열쇠, 누를 곳 이름 또는 None). 설명의 {누름} 은 앱 '누르세요', 웹 '클릭하세요'
def topics(ed):
    web = ed == 'web'
    P = '클릭하세요' if web else '누르세요'
    p = '클릭' if web else '누르'
    set_open = '오른쪽 위 톱니 단추를 ' + P + '.' if web else '아래쪽 ‘설정’ 탭을 ' + P + '.'
    T = [
     ('01', '시작하기', '말씀을 펼치다', '성경의 책·장·절을 골라 원하는 본문으로 갑니다.', [
        ('본문 읽기', f'위쪽에서 책·장·절을 고른 뒤 ‘이동’을 {P}.', '01', 'go'),
        ('다른 장으로', '책 이름 줄의 ‹ › 단추로 앞뒤 장을 넘깁니다.', '01', 'next')]),
     ('02', '본문 언어', '읽고 싶은 언어를 더하다', '원어와 여러 번역본을 한 화면에서 읽어 보세요.', [
        ('언어 설정 열기', ('오른쪽 위 톱니 단추로 설정을 여세요.' if web else f'언어 단추 옆의 +를 {P}. 본문 언어 설정이 열립니다.'), '01', 'langs'),
        ('언어 선택', '독일어처럼 읽고 싶은 언어에 체크하세요.', '02a', 'de'),
        ('추가된 본문', '고른 언어가 본문에 더해집니다.', '02b', None)]),
     ('03', '다국어 비교', '하나의 말씀, 여러 언어', '같은 절을 여러 언어로 읽고 번역의 표현을 견주어 보세요.', [
        ('병렬 본문', '요한복음 1장을 8개 언어로 함께 읽는 예입니다. ' + ('넓은 화면에서는 언어가 나란히 칸을 이룹니다.' if web else '휴대폰에서는 절마다 언어가 위아래로, 태블릿에서는 나란히 놓입니다.'), '03', None)]),
     ('04', '동어대응', '한 단어로 연결되는 말씀', '낱말을 고르면 다른 언어에서 그 낱말에 맞는 말이 함께 강조됩니다.', [
        ('낱말 선택', f'요한복음 3:16에서 ‘사랑하사’를 한 번 {P}.', '04a', '사랑하사'),
        ('대응 낱말 확인', '맞는 낱말이 모든 언어에서 강조됩니다. 예: loved · dilexit · ἠγάπησεν. 자동으로 맞춘 것이라 틀리거나 빠진 곳이 있을 수 있습니다.', '04b', None)]),
     ('05', '원어 사전', '말씀의 뿌리를 발견하다', '히브리어·헬라어 낱말의 뜻과 문법, 실제 쓰임을 살펴보세요.', [
        ('원어 선택', f'요한복음 1:1의 헬라어 λόγος를 한 번 {p}면 강조되고, 같은 낱말을 한 번 더 {P}.', '05a', 'λόγος'),
        ('사전 펼치기', '사전형, 뜻, 문법, 번역에서 옮긴 말, 쓰인 곳이 열립니다.', '05b', None)]),
     ('06', '라틴어 사전', '라틴어 본문을 깊이 읽다', '불가타 낱말의 뜻과 짜임, 대응 표현을 살펴보세요.', [
        ('라틴어 선택', f'창세기 1:1에서 점선 밑줄이 있는 creavit를 한 번 {p}면 강조되고, 한 번 더 {P}.', '06a', 'creavit'),
        ('사전 펼치기', '구성 풀이, 이 절에서 대응하는 말, 쓰인 곳이 열립니다.', '06b', None)]),
     ('07', '성경 지리', '말씀이 기록된 그곳으로', '성경 속 지명의 위치와 관련 본문을 함께 살펴보세요.', [
        ('지명 선택', f'마태복음 2:1에서 밑줄 친 ‘베들레헴’을 한 번 {p}면 강조되고, 한 번 더 {P}.', '07a', '베들레헴'),
        ('지도 열기', '지명 풀이와 오늘날 위치, 지도가 열립니다.', '07b', None)]),
     ('08', '성경 인물', '말씀 속 사람들을 만나다', '인물 설명과 가족 관계, 나오는 곳을 확인하세요.', [
        ('인물 선택', f'마태복음 2:1에서 점 밑줄이 있는 ‘헤롯’을 한 번 {p}면 강조되고, 한 번 더 {P}.', '08a', '헤롯'),
        ('인물 정보 열기', '인물 설명, 가족 관계, 성경에 나오는 곳이 열립니다.', '08b', None)]),
     ('09', '성경 어휘 도감', '낯선 낱말을 생생하게', '성경 속 사물과 용어의 배경을 설명과 그림으로 알아보세요.', [
        ('물결 밑줄 찾기', f'출애굽기 25:10에서 물결 밑줄이 있는 ‘궤’를 두 번 {P}.', '09a', '궤'),
        ('도감 열기', '용어 풀이와 관련 구절이 열립니다.', '09b', None),
        ('그림과 출처', '아래로 내리면 그림과 소장처·라이선스가 나옵니다.', '09c', None)]),
     ('10', '더 깊이 탐색하기', '본문 너머의 연결', '책 정보와 시대 배경, 신약이 인용한 구약까지 따라가 보세요.', [
        ('책 정보 열기', f'책 이름 옆 전구를 {P}.', '01', 'bulb'),
        ('책 정보', '저자·시대와 다른 책들과 견준 연대표가 나옵니다.', '10a', None),
        ('구약 인용 단추', f'신약에 인용된 구약 구절 아래에는 따옴표 단추가 있습니다. 이사야 7:14 아래 단추를 {P}.', '10c0', 'quote'),
        ('인용된 곳', '이 구절을 인용한 신약 구절이 나란히 열립니다.', '10c', None)]),
     ('11', '설정', '내게 맞는 읽기 환경', '메뉴 언어, 글자 크기, 본문 언어 등을 바꿔 보세요.', [
        ('설정 열기', set_open, '01', 'set'),
        ('읽기 환경 조정', '메뉴 언어, 글자 크기, 본문 언어와 표시 방식을 바꿀 수 있습니다.', '10b', None)]),
    ]
    return T

# 누를 곳의 이름표
LABEL = {'go': '이동', 'next': '다음 장', 'langs': '언어 추가', 'de': '독일어', 'bulb': '책 정보', 'quote': '구약 인용',
         'set': '설정', '사랑하사': '사랑하사', 'λόγος': 'λόγος', 'creavit': 'creavit', '베들레헴': '베들레헴', '헤롯': '헤롯', '궤': '궤'}

# ── 화면 찍기 ────────────────────────────────────────────────────────────
class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


def serve(root):
    s = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(_Q, directory=root))
    s.daemon_threads = True
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s, s.server_address[1]


def nav(pg, b, c, v=1):
    pg.evaluate('''([b,c,v])=>{const B=document.getElementById("book");B.value=String(b);B.dispatchEvent(new Event("change"));
      const C=document.getElementById("chap");C.value=String(c);C.dispatchEvent(new Event("change"));
      document.getElementById("verse").value=String(v);document.getElementById("go").click();}''', [b, c, v])
    pg.wait_for_timeout(2500)


def to_verse(pg, v):
    pg.evaluate('''(v)=>{const r=document.querySelector(`.row[data-a="v${v}"]`);if(!r)return;
      const top=r.getBoundingClientRect().top+scrollY-(document.querySelector("main .head")?.getBoundingClientRect().bottom||150)-8;
      window.scrollTo(0,Math.max(0,top));window.dispatchEvent(new Event("scroll"));}''', v)
    pg.wait_for_timeout(800)


def mark_word(pg, v, lang, text):
    """v절 lang 칸에서 text 가 든 낱말에 표시(data-gt)를 단다"""
    ok = pg.evaluate('''([v,l,t])=>{document.querySelectorAll('[data-gt]').forEach(x=>x.removeAttribute('data-gt'));
      const w=[...document.querySelectorAll(`.row[data-a="v${v}"] .cell .w[data-l="${l}"]`)]
        .find(x=>x.textContent.normalize('NFC').includes(t.normalize('NFC')));if(w)w.setAttribute('data-gt','1');return !!w;}''', [v, lang, text])
    assert ok, f'낱말을 못 찾음 {v} {lang} {text}'
    return '[data-gt="1"]'


def tap(pg, sel, n=1):
    for i in range(n):
        pg.locator(sel).first.click()
        pg.wait_for_timeout(900 if i < n - 1 else 2500)


def open_set(pg, web):
    pg.locator('#webSet' if web else '.lt-add').first.click()
    pg.wait_for_timeout(1500)


def check_lang(pg, name, click=True):
    """설정 › 본문 언어에서 name 줄을 찾아(보이게 굴려) 체크 상자의 선택자를 돌려준다"""
    pg.evaluate('''([n,c])=>{document.querySelectorAll('[data-gt]').forEach(x=>x.removeAttribute('data-gt'));
      const rows=[...document.querySelectorAll("#stCols li, #stCols .st-row, #stCols label")];
      const r=rows.find(x=>x.textContent.includes(n)&&x.querySelector('input[type=checkbox]'));
      const b=r&&r.querySelector('input[type=checkbox]');if(!b)return;b.setAttribute('data-gt','1');
      b.scrollIntoView({block:"center"});if(c&&!b.checked)b.click();}''', [name, click])
    pg.wait_for_timeout(800)
    return '[data-gt="1"]'


def lx_scroll(pg, sel):
    pg.evaluate('(s)=>{const e=document.querySelector("#lxp "+s);if(e)e.scrollIntoView({block:"center"});}', sel)
    pg.wait_for_timeout(1200)


def scenes(web):
    """열쇠 → 함수(pg) — 함수는 찍기 직전 상태를 만들고, 누를 곳이 있으면 {이름: 선택자} 를 돌려준다"""
    def s01(pg):
        return {'go': '#go', 'next': '#cnext', 'bulb': '#bkb', 'langs': '#webSet' if web else '.lt-add',
                'set': '#webSet' if web else '#tabs button >> nth=2'}
    def s02a(pg):
        open_set(pg, web); return {'de': check_lang(pg, '독일어', click=False)}
    def s02b(pg):
        open_set(pg, web); check_lang(pg, '독일어'); pg.keyboard.press('Escape'); pg.wait_for_timeout(2000)
        pg.evaluate('window.scrollTo(0,0)')
    def s03(pg):
        open_set(pg, web)
        for n in ['독일어', '중국어', '일본어', '프랑스어']: check_lang(pg, n)
        pg.keyboard.press('Escape'); pg.wait_for_timeout(2000); nav(pg, 42, 1, 1)
    def s04a(pg):
        nav(pg, 42, 3, 16); to_verse(pg, 16); return {'사랑하사': mark_word(pg, 16, 'ko', '사랑하사')}
    def s04b(pg):
        nav(pg, 42, 3, 16); to_verse(pg, 16); tap(pg, mark_word(pg, 16, 'ko', '사랑하사'))
    def s05a(pg):
        nav(pg, 42, 1, 1); s = mark_word(pg, 1, 'or', 'λόγος'); tap(pg, s); return {'λόγος': s}
    def s05b(pg):
        nav(pg, 42, 1, 1); tap(pg, mark_word(pg, 1, 'or', 'λόγος'), 2)
    def s06a(pg):
        s = mark_word(pg, 1, 'la', 'creavit'); tap(pg, s); return {'creavit': s}
    def s06b(pg):
        tap(pg, mark_word(pg, 1, 'la', 'creavit'), 2)
    def s07a(pg):
        nav(pg, 39, 2, 1); s = mark_word(pg, 1, 'ko', '베들레헴'); tap(pg, s); return {'베들레헴': s}
    def s07b(pg):
        nav(pg, 39, 2, 1); tap(pg, mark_word(pg, 1, 'ko', '베들레헴'), 2); lx_scroll(pg, '.map, [class*=map]')
    def s08a(pg):
        nav(pg, 39, 2, 1); s = mark_word(pg, 1, 'ko', '헤롯'); tap(pg, s); return {'헤롯': s}
    def s08b(pg):
        nav(pg, 39, 2, 1); tap(pg, mark_word(pg, 1, 'ko', '헤롯'), 2)
    def s09a(pg):
        nav(pg, 1, 25, 10); to_verse(pg, 10); return {'궤': mark_word(pg, 10, 'ko', '궤를')}
    def s09b(pg):
        nav(pg, 1, 25, 10); to_verse(pg, 10); tap(pg, mark_word(pg, 10, 'ko', '궤를'), 2)
    def s09c(pg):
        s09b(pg); lx_scroll(pg, 'figure.axp')
    def s10a(pg):
        tap(pg, '#bkb')
    def s10b(pg):
        if web: pg.locator('#webSet').click()
        else: pg.locator('#tabs button').nth(2).click()
        pg.wait_for_timeout(1500)
    def s10c0(pg):
        nav(pg, 22, 7, 14); to_verse(pg, 14); return {'quote': '.row[data-a="v14"] .xr-btn'}
    def s10c(pg):
        s10c0(pg); tap(pg, '.row[data-a="v14"] .xr-btn')
    return {k[1:]: f for k, f in locals().items() if k.startswith('s') and k[1:2].isdigit()}


def rect(pg, sel, vp):
    """선택자의 자리를 화면에 대한 % 로: [가운데 x, 가운데 y, 너비, 높이]"""
    b = pg.locator(sel).first.bounding_box()
    assert b, f'자리를 못 잼: {sel}'
    W, H = vp
    pad = 6
    return [round((b['x'] + b['width'] / 2) / W * 100, 1), round((b['y'] + b['height'] / 2) / H * 100, 1),
            round((b['width'] + pad * 2) / W * 100, 1), round((b['height'] + pad * 2) / H * 100, 1)]


def capture(devs):
    from playwright.sync_api import sync_playwright
    from PIL import Image
    tmp = '/tmp/_guide_web'
    subprocess.run([sys.executable, os.path.join(HERE, 'make_web.py'), tmp], check=True, stdout=subprocess.DEVNULL)
    roots = {'app': os.path.join(R, 'web'), 'web': tmp}
    os.makedirs(SHOTS, exist_ok=True)
    tj = os.path.join(SHOTS, 'targets.json')
    T = json.load(open(tj)) if os.path.exists(tj) else {}
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=shutil.which('google-chrome') or None, args=['--no-sandbox', '--hide-scrollbars'])
        for d in devs:
            ed, vp, dsf, mob = DEV[d]
            srv, port = serve(roots[ed])
            T[d] = {}
            for key, f in scenes(ed == 'web').items():
                ctx = b.new_context(viewport={'width': vp[0], 'height': vp[1]}, device_scale_factor=dsf, is_mobile=mob,
                                    has_touch=mob, locale='ko-KR')
                pg = ctx.new_page()
                pg.goto(f'http://127.0.0.1:{port}/index.html?lang=ko&ob=0')
                pg.wait_for_timeout(4500)
                tg = f(pg) or {}
                pg.wait_for_timeout(600)
                for name, sel in tg.items():
                    T[d][f'{key}|{name}'] = rect(pg, sel, vp)
                png = os.path.join(SHOTS, f'{d}-{key}.png')
                pg.screenshot(path=png)
                ctx.close()
                print(d, key, list(tg))
            srv.shutdown()
        b.close()
    json.dump(T, open(tj, 'w'), ensure_ascii=False, indent=1)


# ── HTML 만들기 ──────────────────────────────────────────────────────────
def build(ed):
    from PIL import Image
    web = ed == 'web'
    devs = ['web', 'mweb'] if web else ['app', 'tablet']
    out = os.path.join(R, 'tools', 'webassets', 'guide') if web else os.path.join(R, 'web', 'guide')
    if os.path.isdir(out):
        shutil.rmtree(out)
    os.makedirs(os.path.join(out, 'img'))
    TG = json.load(open(os.path.join(SHOTS, 'targets.json')))
    tops = topics(ed)
    keys = sorted({s[2] for t in tops for s in t[4]} | {'03', '04b', '07b'})
    images, targets = {}, {}
    for d in devs:
        # 안내 JS 는 판 이름을 web(넓은 화면)·app(좁은 화면)·tablet 으로 부른다
        jd = {'mweb': 'app'}.get(d, d)
        images[jd] = {}
        for k in keys:
            src = os.path.join(SHOTS, f'{d}-{k}.png')
            im = Image.open(src).convert('RGB')
            w = {'app': 860, 'mweb': 780, 'tablet': 1280, 'web': 1800}[d]
            if im.width > w:
                im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
            rel = f'img/{d}-{k}.webp'
            im.save(os.path.join(out, rel), 'WEBP', quality=78, method=6)
            images[jd][k] = rel
        targets[jd] = {}
        for t in tops:
            for n, s in enumerate(t[4]):
                if s[3]:
                    r = TG[d].get(f'{s[2]}|{s[3]}')
                    assert r, f'좌표 없음 {d} {s[2]} {s[3]}'
                    targets[jd][f'{t[0]}:{n}'] = r + ['설정' if web and s[3] == 'langs' else LABEL[s[3]]]
    shutil.copy(os.path.join(R, 'web', 'wordmark.png'), os.path.join(out, 'img', 'wordmark.png'))
    TOP = [{'no': t[0], 'name': t[1], 'title': t[2], 'desc': t[3], 'steps': [[s[0], s[1], s[2]] for s in t[4]]} for t in tops]
    css = open(os.path.join(G, 'guide.css'), encoding='utf-8').read()
    js = open(os.path.join(G, 'guide.js'), encoding='utf-8').read()
    e = html.escape
    nav = ''.join(f'<a href="#t{t[0]}"><span>{t[0]}</span>{e(t[1])}</a>' for t in tops)
    secs = ''.join(
        f'<section class="topic" id="t{t[0]}" data-topic="{t[0]}"><div class="topic-head"><span class="eyebrow">{t[0]} / {e(t[1])}</span>'
        f'<h2>{e(t[2])}</h2><p>{e(t[3])}</p></div><div class="stepbar" aria-label="단계 선택"></div><div class="stage"><div class="shot">'
        f'<img data-key="{t[4][0][2]}" alt="{e(t[1])}" loading="lazy" tabindex="0" role="button" aria-label="스크린샷 크게 보기">'
        f'<button type="button" class="zoom">확대 ↗</button></div><div class="instruction" aria-live="polite"><span class="num">1</span>'
        f'<div><strong></strong><p></p></div></div></div></section>' for t in tops)
    if web:
        hero = ('<section class="hero" id="top"><div><span class="eyebrow">Connect Bible / Web User Guide</span><h1>말씀을 읽고,<br>언어를 연결하다.</h1>'
                '<p>다국어 성경 읽기부터 원어 사전, 성경 속 장소와 인물까지. 실제 화면을 보며 Connect Bible의 기능을 하나씩 익혀 보세요.</p>'
                '<a class="primary" href="#guide">사용법 살펴보기 ↓</a></div><div class="hero-visual"><img data-key="04b" alt="요한복음 3:16의 동어대응 화면"></div></section>')
        extra = ''
        foot = '웹페이지판에는 묵상·하이라이트·본문 언어 순서 바꾸기가 없습니다. 모바일 앱에서 쓸 수 있습니다.'
        body, small, title = 'desktop', 'WEB USER GUIDE / KO', '웹 사용법'
    else:
        hero = ('<section class="hero" id="top"><div><span class="eyebrow">Connect Bible / App User Guide</span><h1>말씀을 읽고,<br>언어를 연결하다.</h1>'
                '<p>처음 쓰는 분을 위한 안내입니다. 기능을 고르고 실제 화면을 따라 해 보세요.</p><a class="primary" href="#guide">사용법 살펴보기 ↓</a></div></section>')
        extra = ('<div class="device" aria-label="기기 선택"><button class="on" data-device="app" aria-pressed="true">휴대폰</button>'
                 '<button data-device="tablet" aria-pressed="false">태블릿</button></div><p class="note">기기를 고르면 아래 안내 화면도 함께 바뀝니다.</p>')
        foot = '화면은 휴대폰·태블릿 크기에 따라 조금씩 다를 수 있습니다.'
        body, small, title = 'mobile', 'APP HELP / KO', '앱 사용법'
    data = (f'const topics={json.dumps(TOP, ensure_ascii=False)},images={json.dumps(images)},'
            f'targets={json.dumps(targets, ensure_ascii=False)};\n')
    doc = (f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
           f'<title>Connect Bible | {title}</title>'
           '<script>if(/[?&]inapp=1/.test(location.search))document.documentElement.classList.add("inapp")</script>'
           f'<style>\n{css}</style></head><body class="{body}">'
           f'<header class="top"><img src="img/wordmark.png" alt="Connect Bible" style="width:156px;height:auto;display:block"><small>{small}</small></header>'
           f'{hero}{extra}<main class="layout" id="guide"><nav class="nav" aria-label="기능 목차"><p class="nav-title">GUIDE INDEX · 기능별 안내</p>{nav}</nav>'
           f'<div class="guide">{secs}</div></main><footer class="foot">CONNECT BIBLE · 사용법 안내<br>{foot}<br><a href="#top">처음으로 ↑</a></footer>'
           '<div class="lightbox" role="dialog" aria-label="화면 확대" aria-hidden="true"><button aria-label="닫기">×</button><img alt=""></div>'
           f'<script>\n{data}{js}'
           # 앱 안에서 넓은 화면(태블릿)이면 태블릿 그림부터
           'if(document.documentElement.classList.contains("inapp")&&innerWidth>=700){const b=document.querySelector(\'[data-device="tablet"]\');if(b)b.click();}\n'
           '</script></body></html>')
    open(os.path.join(out, 'index.html'), 'w', encoding='utf-8').write(doc)
    tot = sum(os.path.getsize(os.path.join(out, 'img', f)) for f in os.listdir(os.path.join(out, 'img')))
    print(f'{out}: 그림 {len(os.listdir(os.path.join(out, "img")))}장 {tot / 1e6:.1f}MB')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', default='')
    ap.add_argument('--html', action='store_true')
    a = ap.parse_args()
    if not a.html:
        capture(a.only.split(',') if a.only else list(DEV))
    if not a.only or a.html:
        build('app'); build('web')
