#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""web/ → 웹페이지판 폴더. 호스팅에 이 폴더를 통째로 올린다.

앱과 같은 index.html 을 쓰되 <html data-ed="web"> 으로 바꿔
  - 묵상·백업·하이라이트·본문 언어 순서 조정을 숨기고(모바일 앱 안내로 대신),
  - 아래 탭 대신 오른쪽 위 설정 단추,
  - 설정 화면 맨 아래에 광고 한 칸을 둔다(광고를 주었을 때만).

usage:
  python3 tools/make_web.py [출력폴더] [--ad-client ca-pub-… --ad-slot 1234567890]
  python3 tools/make_web.py [출력폴더] [--ad-file 광고.html]   # 카카오 애드핏 등 다른 광고의 붙여넣기 코드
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
a = ap.parse_args()
OUT = os.path.abspath(a.out)

if os.path.exists(OUT): shutil.rmtree(OUT)
# 시험용으로 만든 web/_*.html 은 싣지 않는다
shutil.copytree(W, OUT, ignore=shutil.ignore_patterns('_*'))

p = os.path.join(OUT, 'index.html')
s = open(p, encoding='utf-8').read()
old = '<html lang="ko" data-ed="app">'
assert s.count(old) == 1, '판 표시(data-ed)를 찾지 못했다'
s = s.replace(old, '<html lang="ko" data-ed="web">')

if a.ad_client and a.ad_slot:
    assert re.fullmatch(r'ca-pub-\d+', a.ad_client) and re.fullmatch(r'\d+', a.ad_slot), '애드센스 번호 꼴이 아니다'
    c, sl = html.escape(a.ad_client), html.escape(a.ad_slot)
    ad = (f'<div id="adbar"><ins class="adsbygoogle" style="display:inline-block;width:320px;height:50px" '
          f'data-ad-client="{c}" data-ad-slot="{sl}"></ins>'
          f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={c}" crossorigin="anonymous"></script>'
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

open(p, 'w', encoding='utf-8').write(s)
n = sum(len(f) for _, _, f in os.walk(OUT))
mb = sum(os.path.getsize(os.path.join(d, x)) for d, _, f in os.walk(OUT) for x in f) / 1e6
print(f'{OUT}: 파일 {n}개, {mb:.0f}MB')
