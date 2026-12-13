#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""web/ → 웹페이지판 폴더. 호스팅에 이 폴더를 통째로 올린다.

앱과 같은 index.html 을 쓰되 <html data-ed="web"> 으로 바꿔
  - 묵상·백업·하이라이트·본문 언어 순서 조정을 숨기고(모바일 앱 안내로 대신),
  - 아래 탭 대신 오른쪽 위 설정 단추,
  - 설정 화면 맨 아래에 광고 한 칸을 둔다(광고를 주었을 때만).

usage:
  python3 tools/make_web.py [출력폴더] --ad-client ca-pub-…                 # 애드센스 심사용(확인 코드·ads.txt만)
  python3 tools/make_web.py [출력폴더] [--ad-client ca-pub-… --ad-slot 1234567890]
  python3 tools/make_web.py [출력폴더] [--ad-file 광고.html]   # 카카오 애드핏 등 다른 광고의 붙여넣기 코드
  python3 tools/make_web.py [출력폴더] --ad-client ca-pub-… --ad-foot-slot 2345678901   # 바닥글(말씀 옆) 광고
  출력폴더를 주지 않으면 dist-web/
"""
import argparse, html, os, re, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, '..')
W = os.path.join(R, 'web')

ap = argparse.ArgumentParser()
ap.add_argument('out', nargs='?', default=os.path.join(R, 'dist-web'))
ap.add_argument('--ad-client', default='')
ap.add_argument('--ad-slot', default='')
ap.add_argument('--ad-file', default='', help='광고 회사가 준 붙여넣기 코드(html) 파일')
ap.add_argument('--ad-foot-slot', default='', help='바닥글(말씀 옆) 애드센스 광고 단위 번호 — --ad-client 와 함께')
ap.add_argument('--ad-guide-slot', default='', help='사용법 안내 페이지(직접 열었을 때만) 애드센스 광고 단위 번호 — --ad-client 와 함께')
ap.add_argument('--ver', default='', help="판 표시(BPVER). 'auto' 면 web-날짜-커밋 (예: web-2026-12-13-2258617)")
a = ap.parse_args()
GFONTS = '''<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=EB+Garamond:ital,wght@0,400;0,500;0,600;1,400&family=Noto+Serif+Hebrew:wght@400;600&family=Gentium+Book+Plus:ital,wght@0,400;0,700;1,400&family=Gowun+Batang:wght@400;700&family=IBM+Plex+Sans+KR:wght@400;500;600&family=Noto+Serif+TC:wght@400;600&family=Noto+Serif+JP:wght@400;600&family=Source+Serif+4:opsz,wght@8..60,400;8..60,600&display=swap">'''
OUT = os.path.abspath(a.out)

if os.path.exists(OUT): shutil.rmtree(OUT)
# 시험용으로 만든 web/_*.html 은 싣지 않는다
# 웹페이지판은 앱에 넣은 글꼴(web/fonts, 약 9MB) 대신 Google Fonts 를 쓴다 — 필요한 글자 조각만 받아 첫 화면이 가볍다
# 사용법 안내도 앱판(web/guide)은 빼고 웹판 안내(tools/webassets/guide)를 같은 자리(guide/)에 넣는다
shutil.copytree(W, OUT, ignore=shutil.ignore_patterns('_*', 'fonts', 'guide'))
shutil.copytree(os.path.join(HERE, 'webassets', 'guide'), os.path.join(OUT, 'guide'))
# 웹 첫 화면 소개(이미지 5장) — 처음 들어올 때·? 단추로 띄운다
shutil.copytree(os.path.join(HERE, 'webassets', 'intro'), os.path.join(OUT, 'intro'))

p = os.path.join(OUT, 'index.html')
s = open(p, encoding='utf-8').read()
old = '<html lang="ko" data-ed="app">'
assert s.count(old) == 1, '판 표시(data-ed)를 찾지 못했다'
s = s.replace(old, '<html lang="ko" data-ed="web">')

# 판 표시: 신고 폼의 앱 버전 칸과 통계에 쓰인다. 어느 배포에서 온 신고인지 알 수 있게 날짜와 커밋을 새긴다.
if a.ver:
    ver = a.ver
    if ver == 'auto':
        import datetime, subprocess
        sha = (os.environ.get('WORKERS_CI_COMMIT_SHA') or os.environ.get('CF_PAGES_COMMIT_SHA') or '').strip()
        if not sha:
            try:
                sha = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=R, capture_output=True, text=True).stdout.strip()
            except Exception:
                sha = ''
        day = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).strftime('%Y-%m-%d')   # 한국 날짜
        ver = 'web-' + day + ('-' + sha[:7] if sha else '')
    if '__BPVER__' in s:
        s = s.replace('__BPVER__', ver)
    print('판 표시:', ver)
FONT_LOCAL = '<link rel="stylesheet" href="fonts/fonts.css">'
assert s.count(FONT_LOCAL) == 1, '글꼴 링크를 찾지 못했다'
s = s.replace(FONT_LOCAL, GFONTS)

# 애드센스 심사: 게시자 번호만 있으면 <head> 에 확인 코드를 넣고 ads.txt 를 만든다(광고 칸은 아직 없음).
if a.ad_client:
    assert re.fullmatch(r'ca-pub-\d+', a.ad_client), '게시자 번호는 ca-pub-숫자 꼴'
    pub = a.ad_client[3:]
    open(os.path.join(OUT, 'ads.txt'), 'w').write(f'google.com, {pub}, DIRECT, f08c47fec0942fa0\n')
    head = (f'<meta name="google-adsense-account" content="{a.ad_client}">'
            f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={a.ad_client}" crossorigin="anonymous"></script>')
    assert s.count('</head>') == 1
    s = s.replace('</head>', head + '</head>', 1)
    print('애드센스 확인 코드와 ads.txt:', a.ad_client)
if a.ad_client and a.ad_slot:
    assert re.fullmatch(r'ca-pub-\d+', a.ad_client) and re.fullmatch(r'\d+', a.ad_slot), '애드센스 번호 꼴이 아니다'
    c, sl = html.escape(a.ad_client), html.escape(a.ad_slot)
    ad = (f'<div id="adbar"><ins class="adsbygoogle" style="display:inline-block;width:320px;height:50px" '
          f'data-ad-client="{c}" data-ad-slot="{sl}"></ins>'
          f'<script>(adsbygoogle=window.adsbygoogle||[]).push({{}});</script></div>')
    assert s.count('<div id="adbar"></div>') == 1
    s = s.replace('<div id="adbar"></div>', ad)
    print('광고:', c, sl)
elif a.ad_file:
    snip = open(a.ad_file, encoding='utf-8').read().strip()
    assert snip, '광고 파일이 비었다'
    assert s.count('<div id="adbar"></div>') == 1
    s = s.replace('<div id="adbar"></div>', f'<div id="adbar">{snip}</div>')
    print('광고: 파일', a.ad_file)
else:
    print('광고가 없어 광고 칸은 비워 둔다 (--ad-client/--ad-slot 또는 --ad-file)')
# 바닥글 광고: 말씀 옆에 작은 띠(넓은 화면 300×50, 좁은 화면에서는 말씀 아래 가운데)
if a.ad_client and a.ad_foot_slot:
    assert re.fullmatch(r'\d+', a.ad_foot_slot), '광고 단위 번호는 숫자'
    c, sl = html.escape(a.ad_client), html.escape(a.ad_foot_slot)
    ad = (f'<div id="adfoot"><ins class="adsbygoogle" style="display:inline-block;width:300px;height:50px" '
          f'data-ad-client="{c}" data-ad-slot="{sl}"></ins>'
          f'<script>(adsbygoogle=window.adsbygoogle||[]).push({{}});</script></div>')
    assert s.count('<div id="adfoot"></div>') == 1
    s = s.replace('<div id="adfoot"></div>', ad)
    print('바닥글 광고:', c, sl)

# 사용법 안내 광고: 안내 페이지 주소로 직접 들어왔을 때만 카드 아래에 한 칸.
# 사이트 안의 안내 창(?inapp=1, iframe)으로 열릴 때는 팝업 위의 광고가 되므로 띄우지 않는다(애드센스 정책).
if a.ad_client and a.ad_guide_slot:
    assert re.fullmatch(r'\d+', a.ad_guide_slot), '광고 단위 번호는 숫자'
    c, sl = html.escape(a.ad_client), html.escape(a.ad_guide_slot)
    gad = ('<div id="adguide" hidden style="flex:0 0 auto;justify-content:center;margin-top:10px;padding:12px 0 calc(6px + env(safe-area-inset-bottom,0px));border-top:1px solid rgba(0,0,0,.08)">'
           f'<ins class="adsbygoogle" style="display:inline-block;width:320px;height:50px" data-ad-client="{c}" data-ad-slot="{sl}"></ins></div>'
           '<script>(function(){if(/[?&]inapp=1/.test(location.search)||window.top!==window)return;'
           'var d=document.getElementById("adguide");d.hidden=false;d.style.display="flex";'
           f'var g=document.createElement("script");g.async=true;g.crossOrigin="anonymous";g.src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={c}";'
           'document.head.appendChild(g);(window.adsbygoogle=window.adsbygoogle||[]).push({});'
           'try{dispatchEvent(new Event("resize"));}catch(e){}})();</script>')
    n = 0
    for f in sorted(os.listdir(os.path.join(OUT, 'guide'))):
        if not f.endswith('.html') or f == 'index.html':
            continue
        gp = os.path.join(OUT, 'guide', f)
        gs = open(gp, encoding='utf-8').read()
        assert gs.count('</body>') == 1
        open(gp, 'w', encoding='utf-8').write(gs.replace('</body>', gad + '</body>'))
        n += 1
    print('사용법 안내 광고:', n, '개 언어', sl)

# 공유 미리보기·탭 아이콘 — 웹페이지판에만 넣는다(앱에는 쓸모없어 tools/webassets 에 둔다).
# 카톡 등에 링크를 보내면 Connect Bible Beta 로고가 뜬다.
for f in ('og.png', 'favicon.png', 'apple-touch-icon.png'):
    shutil.copy(os.path.join(HERE, 'webassets', f), os.path.join(OUT, f))
SITE = 'https://connectbible.app/'
DESC = '헬라어·히브리어 원어와 라틴어 성경을 함께 보는 12개 언어 성경 — 낱말 단위로 맞대어 읽기, 인물·지도·사전'
META = (f'<meta name="description" content="{html.escape(DESC)}">'
        '<meta property="og:type" content="website"><meta property="og:site_name" content="Connect Bible">'
        '<meta property="og:title" content="Connect Bible Beta">'
        f'<meta property="og:description" content="{html.escape(DESC)}">'
        f'<meta property="og:image" content="{SITE}og.png"><meta property="og:image:width" content="1200">'
        '<meta property="og:image:height" content="630">'
        f'<meta property="og:url" content="{SITE}"><meta name="twitter:card" content="summary_large_image">'
        '<link rel="icon" type="image/png" href="favicon.png"><link rel="apple-touch-icon" href="apple-touch-icon.png">')
assert s.count('</head>') == 1, '</head> 를 찾지 못했다'
s = s.replace('</head>', META + '</head>', 1)

open(p, 'w', encoding='utf-8').write(s)
n = sum(len(f) for _, _, f in os.walk(OUT))
mb = sum(os.path.getsize(os.path.join(d, x)) for d, _, f in os.walk(OUT) for x in f) / 1e6
print(f'{OUT}: 파일 {n}개, {mb:.0f}MB')
