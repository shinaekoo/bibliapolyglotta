# -*- coding: utf-8 -*-
"""로고 한 장으로 앱 아이콘과 띄움 그림을 모두 만든다.

    python3 tools/make_icons.py logo.png

넣는 그림은 흰 바탕에 그린 통짜 로고다(글자 + 책 그림). 흰 바탕은 투명하게
바꾸고, 쓰임에 따라 두 가지로 자른다.

  통짜    web/logo.png, drawable-*/launch_logo.png  — 띄움 화면
  글자만  mipmap-*/ic_launcher*.png                 — 앱 아이콘

아이콘에는 글자(connect BIBLE)만 쓴다. 책 그림은 선이 가늘어 48dp 에서
흐려지지만 글자는 작아도 읽힌다. 적응형 아이콘은 바깥 테두리가 잘려 나가므로, 안쪽 66% 안에만
그림이 들어가게 여백을 둔다.

  foreground / monochrome  108dp  투명 바탕 (바탕색은 colors.xml 의 icon_bg)
  ic_launcher / _round      48dp  바탕색을 깔고 둥글게도 한 벌
"""
import os
import sys

from PIL import Image, ImageDraw

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
RES = os.path.join(D, 'android/app/src/main/res')
ICON_BG = (0xFB, 0xF7, 0xEE, 255)      # colors.xml 의 icon_bg
SAFE = 0.66                            # 적응형 아이콘에서 반드시 보이는 안쪽 비율

FG = {'mdpi': 108, 'hdpi': 162, 'xhdpi': 216, 'xxhdpi': 324, 'xxxhdpi': 432}
LEG = {'mdpi': 48, 'hdpi': 72, 'xhdpi': 96, 'xxhdpi': 144, 'xxxhdpi': 192}
LAUNCH = {'mdpi': (108, 120), 'hdpi': (161, 180), 'xhdpi': (215, 240),
          'xxhdpi': (323, 360), 'xxxhdpi': (430, 480)}
SPLASH = {'mdpi': 288, 'hdpi': 432, 'xhdpi': 576, 'xxhdpi': 864, 'xxxhdpi': 1152}


def unwhite(im):
    """흰 바탕을 투명하게. 글자 가장자리는 흐린 정도에 따라 반투명으로 둔다."""
    im = im.convert('RGBA')
    px = im.load()
    w, h = im.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            m = max(r, g, b)
            if m >= 250 and min(r, g, b) >= 240:
                px[x, y] = (r, g, b, 0)
            elif m > 200:                      # 가장자리를 부드럽게
                px[x, y] = (r, g, b, int(a * (255 - m) / 55))
    return im


def trim(im):
    b = im.getbbox()
    return im.crop(b) if b else im


def rows_of_ink(im):
    """내용이 있는 가로줄 — 글자 덩이와 책 그림을 가르는 데 쓴다."""
    a = im.split()[3]
    w, h = im.size
    px = a.load()
    return [y for y in range(h) if any(px[x, y] > 24 for x in range(0, w, 2))]


def split_logo(im):
    """통짜 로고를 위쪽 글자와 아래쪽 그림(책)으로 가른다. 가장 넓은 빈 줄에서."""
    ink = set(rows_of_ink(im))
    h = im.size[1]
    runs, s = [], None
    for y in range(h):
        if y not in ink:
            if s is None:
                s = y
        elif s is not None:
            runs.append((s, y)); s = None
    body = [r for r in runs if r[0] > h * 0.35 and r[1] < h * 0.95]
    if not body:
        return im, im
    a, b = max(body, key=lambda r: r[1] - r[0])
    return trim(im.crop((0, 0, im.size[0], a))), trim(im.crop((0, b, im.size[0], h)))


def book_crop(im):
    """책 그림에서 좌우로 길게 뻗은 밑줄 장식을 덜어 낸다.

    그대로 두면 가로가 너무 길어 네모 아이콘 안에서 책이 작아 보인다.
    세로로 내용이 두툼한 칸만 남긴다.
    """
    a = im.split()[3]
    w, h = im.size
    px = a.load()
    col = [sum(1 for y in range(h) if px[x, y] > 24) for x in range(w)]
    hi = max(col)
    keep = [x for x in range(w) if col[x] > hi * 0.18]
    if not keep:
        return im
    return trim(im.crop((keep[0], 0, keep[-1] + 1, h)))


def fit_round(src, box, d=0.66):
    """지름 d 인 동그라미 안에 모서리까지 들어가게 넣는다.

    적응형 아이콘은 바깥이 깎여 나가고 어떤 기기는 동그랗게 자른다. 가로로
    긴 글자 덩이는 가로만 재면 양 끝 모서리가 잘리므로 대각선으로 잰다.
    """
    bw = box if isinstance(box, int) else box[0]
    sw, sh = src.size
    diag = (sw * sw + sh * sh) ** 0.5
    return fit(src, box, ratio=d * sw / diag) if sw >= sh else fit(src, box, d)


def fit(src, box, ratio=1.0):
    """box 크기의 투명 그림 가운데에 src 를 ratio 만큼 채워 넣는다."""
    bw, bh = (box, box) if isinstance(box, int) else box
    out = Image.new('RGBA', (bw, bh), (0, 0, 0, 0))
    sw, sh = src.size
    k = min(bw * ratio / sw, bh * ratio / sh)
    r = src.resize((max(1, int(sw * k)), max(1, int(sh * k))), Image.LANCZOS)
    out.paste(r, ((bw - r.size[0]) // 2, (bh - r.size[1]) // 2), r)
    return out


def on_bg(im, round_=False):
    out = Image.new('RGBA', im.size, ICON_BG)
    out.alpha_composite(im)
    if round_:
        m = Image.new('L', im.size, 0)
        ImageDraw.Draw(m).ellipse((0, 0, im.size[0] - 1, im.size[1] - 1), fill=255)
        out.putalpha(m)
    return out


def mono(im):
    """한 가지 색 실루엣 — 안드로이드가 제 색으로 물들인다."""
    out = Image.new('RGBA', im.size, (0, 0, 0, 0))
    out.paste((0, 0, 0, 255), (0, 0), im.split()[3])
    return out


def save(im, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.save(path)
    print('  ', os.path.relpath(path, D), im.size)


def main(src_path):
    full = trim(unwhite(Image.open(src_path)))
    word, _book = split_logo(full)
    print('통짜', full.size, '· 아이콘에 쓸 글자', word.size)

    print('앱 아이콘 (글자)')
    for dpi, n in FG.items():
        fg = fit_round(word, n, SAFE)      # 적응형: 깎여도 글자가 안 잘리게
        save(fg, f'{RES}/mipmap-{dpi}/ic_launcher_foreground.png')
        save(mono(fg), f'{RES}/mipmap-{dpi}/ic_launcher_monochrome.png')
    for dpi, n in LEG.items():
        sq = on_bg(fit(word, n, 0.90))     # 옛 아이콘: 안 깎이니 꽉 채운다
        save(sq, f'{RES}/mipmap-{dpi}/ic_launcher.png')
        save(on_bg(fit_round(word, n, 0.80), True), f'{RES}/mipmap-{dpi}/ic_launcher_round.png')

    print('띄움 그림 (통짜)')
    for dpi, box in LAUNCH.items():
        save(fit(full, box, 1.0), f'{RES}/drawable-{dpi}/launch_logo.png')
    for dpi, n in SPLASH.items():
        save(fit(full, n, 0.80), f'{RES}/drawable-{dpi}/splash_icon.png')

    save(fit(full, (966, 724), 1.0), os.path.join(D, 'web/logo.png'))
    return 0


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    sys.exit(main(sys.argv[1]))
