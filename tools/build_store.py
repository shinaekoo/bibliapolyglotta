#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""구글 플레이·앱스토어에 올릴 그림을 만든다 → store/

  python3 tools/build_store.py            # 아이콘·대표 그래픽·스크린샷(오래 걸림)
  python3 tools/build_store.py --art      # 아이콘·대표 그래픽만
  python3 tools/build_store.py --only play-phone --lang ko

스크린샷 크기(스토어가 받는 크기에 맞춘다)
  play-phone   1080×1920   구글 플레이 휴대폰 (가로세로 비 2:1 이하여야 한다)
  play-tablet  1200×1920   구글 플레이 7·10인치 태블릿
  ios-phone    1290×2796   App Store 6.9/6.7인치 iPhone
  ios-ipad     2048×2732   App Store 13/12.9인치 iPad
  fold-1x1     1840×1840   구글 플레이 폴더블 — 펼친 화면 1:1
  fold-4x3     1920×1440   구글 플레이 폴더블 — 펼친 화면 4:3(가로)
  fold-cover   1080×1728   구글 플레이 폴더블 — 접은 바깥 화면 10:16(세로)
장면은 tools/build_guide.py 의 것을 그대로 쓴다(누를 곳 표시는 그리지 않는다).
"""
import argparse, os, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.dirname(HERE)
OUT = os.path.join(R, 'store')
sys.path.insert(0, HERE)

SIZES = {'play-phone': ((360, 640), 3), 'play-tablet': ((800, 1280), 1.5),
         'ios-phone': ((430, 932), 3), 'ios-ipad': ((1024, 1366), 2),
         # 구글 플레이 폴더블: 펼친 화면 1:1, 펼친 화면 4:3(가로), 접은 바깥 화면 10:16(세로) — 하나씩 골라 올린다
         'fold-1x1': ((920, 920), 2), 'fold-4x3': ((960, 720), 2), 'fold-cover': ((360, 576), 3)}
# 폴더블 한 장씩: (장면, 파일 이름) — 펼친 1:1 은 여덟 언어, 펼친 4:3 은 창세기 네 언어, 접은 화면은 요 3:16 낱말 잇기
FOLD = {'fold-1x1': ('03', '1-unfolded-1x1.png'), 'fold-4x3': ('01', '2-unfolded-4x3.png'),
        'fold-cover': ('04b', '3-cover-10x16.png')}
# 스토어에 보일 순서
SCENES = ['04b', '05b', '03', '07b', '08b', '09b', '10a', '01']
LANGS = ['ko', 'en']
ICON_BG = (0xFB, 0xF7, 0xEE)
INK = (0x15, 0x34, 0x52)


def art():
    from PIL import Image, ImageDraw, ImageFont
    import make_icons as mi
    logo = mi.trim(Image.open(os.path.join(R, 'web', 'logo.png')).convert('RGBA'))
    text, book = mi.split_logo(logo)
    os.makedirs(OUT, exist_ok=True)
    # 아이콘: 앱 아이콘과 같은 꼴(글자만) — 플레이 512, 애플 1024(투명 없이)
    for size, name in ((512, 'play-icon-512.png'), (1024, 'ios-icon-1024.png')):
        bg = Image.new('RGBA', (size, size), ICON_BG + (255,))
        bg.alpha_composite(mi.fit(text, size, 0.74))
        bg.convert('RGB').save(os.path.join(OUT, name))
    shutil.copy(os.path.join(OUT, 'ios-icon-1024.png'),
                os.path.join(R, 'ios', 'ConnectBible', 'Assets.xcassets', 'AppIcon.appiconset', 'icon-1024.png'))
    # 대표 그래픽 1024×500: 왼쪽 로고, 오른쪽 한 줄 소개
    lines = {'ko': ['원어와 11개 번역을', '낱말 단위로 잇다'], 'en': ['Original languages', 'and 11 translations,', 'linked word by word']}
    fdir = os.path.join(R, 'web', 'fonts')
    for lang, ls in lines.items():
        im = Image.new('RGBA', (1024, 500), ICON_BG + (255,))
        im.alpha_composite(mi.fit(logo, (420, 500), 0.78), (40, 0))
        d = ImageDraw.Draw(im)
        f = ImageFont.truetype(os.path.join(fdir, 'plexsanskr-semibold.woff'), 44 if lang == 'ko' else 38)
        lh = 64 if lang == 'ko' else 56
        y = 250 - lh * len(ls) // 2 + 10
        d.rectangle((500, y - 24, 560, y - 20), fill=(0xC9, 0x8E, 0x2B))
        for k, t in enumerate(ls):
            d.text((500, y + k * lh), t, font=f, fill=INK)
        im.convert('RGB').save(os.path.join(OUT, f'play-feature-{lang}.png'))
    print('아이콘·대표 그래픽 →', OUT)


def shots(only, langs):
    from playwright.sync_api import sync_playwright
    import build_guide as bg
    srv, port = bg.serve(os.path.join(R, 'web'))
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=shutil.which('google-chrome') or None, args=['--no-sandbox', '--hide-scrollbars'])
        for kind in only:
            (w, h), dsf = SIZES[kind]
            for lang in langs:
                fold = FOLD.get(kind)          # 폴더블은 크기마다 한 장만, play-foldable/ 에 모은다
                d = os.path.join(OUT, 'screenshots', 'play-foldable' if fold else kind, lang)
                os.makedirs(d, exist_ok=True)
                sc = bg.scenes(False, lang)
                for n, key in enumerate([fold[0]] if fold else SCENES, 1):
                    ctx = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=dsf, is_mobile=True, has_touch=True)
                    pg = ctx.new_page()
                    pg.goto(f'http://127.0.0.1:{port}/index.html?lang={lang}&ob=0')
                    pg.wait_for_timeout(3500)
                    sc[key](pg)
                    pg.add_style_tag(content='#rpChip{display:none!important}')   # 신고 단추는 가린다
                    pg.wait_for_timeout(700)
                    pg.screenshot(path=os.path.join(d, fold[1] if fold else f'{n:02d}-{key}.png'))
                    ctx.close()
                print(kind, lang, '끝', flush=True)
        b.close()
    srv.shutdown()


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--art', action='store_true')
    ap.add_argument('--only', default='')
    ap.add_argument('--lang', default='')
    a = ap.parse_args()
    if a.art or not a.only:
        art()
    if not a.art:
        shots(a.only.split(',') if a.only else list(SIZES), a.lang.split(',') if a.lang else LANGS)
