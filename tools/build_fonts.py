#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""앱에 넣을 글꼴을 만든다 — 인터넷 없이도 처음부터 같은 글꼴로 보이게.

  python3 tools/build_fonts.py [google/fonts 저장소 경로]

전에는 Google Fonts 에서 받아 썼다. 그러면 처음부터 오프라인인 기기에서는 폰 기본 글꼴로 나왔다.
글꼴 8가족은 모두 SIL Open Font License(OFL) — 앱에 넣어 함께 배포해도 된다(OFL.txt 를 같이 둔다).

통째로 넣으면 한·중·일 글꼴이 수십 MB 라서, 앱 자료(web/data, web/index.html)에 실제로 쓰인
글자만 남긴다(서브셋). 다만 묵상·검색에 사람이 새로 치는 글자를 위해 다음은 늘 넣는다:
  · 한글 완성형 2,350자(KS X 1001), 한글 자모 · 히라가나·가타카나 · ASCII·라틴-1·흔한 문장부호
본문 자료가 바뀌어 새 글자가 생기면 이 도구를 다시 돌린다. 없는 글자는 기기 글꼴로 대신 나온다.

가변 글꼴은 앱이 쓰는 굵기 범위(400~600 등)로만 줄인다. 압축은 woff(zlib) — 이 환경에 brotli 가 없어 woff2 를 못 만든다.
결과: web/fonts/*.woff, web/fonts/fonts.css, web/fonts/OFL-*.txt
웹페이지판(tools/make_web.py)은 이 글꼴 대신 Google Fonts 를 쓴다(필요한 조각만 받으므로 첫 화면이 가볍다).
"""
import glob, os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'web', 'fonts')
GF = sys.argv[1] if len(sys.argv) > 1 else '/tmp/gfonts'
GF_COMMIT = '4662aa00aa3cbe69de11428b65ead922c2ab9683'   # google/fonts 받은 판

# (css 가족 이름, 저장소 안 파일, css 굵기, 기울임, 가변 축 제한, 내보낼 이름)
FONTS = [
    ('Source Serif 4', 'ofl/sourceserif4/SourceSerif4[opsz,wght].ttf', '400 600', 'normal', 'wght=400:600', 'sourceserif4'),
    ('EB Garamond', 'ofl/ebgaramond/EBGaramond[wght].ttf', '400 600', 'normal', 'wght=400:600', 'ebgaramond'),
    ('EB Garamond', 'ofl/ebgaramond/EBGaramond-Italic[wght].ttf', '400', 'italic', 'wght=400', 'ebgaramond-italic'),
    ('Gentium Book Plus', 'ofl/gentiumbookplus/GentiumBookPlus-Regular.ttf', '400', 'normal', None, 'gentium'),
    ('Gentium Book Plus', 'ofl/gentiumbookplus/GentiumBookPlus-Bold.ttf', '700', 'normal', None, 'gentium-bold'),
    ('Gentium Book Plus', 'ofl/gentiumbookplus/GentiumBookPlus-Italic.ttf', '400', 'italic', None, 'gentium-italic'),
    ('Noto Serif Hebrew', 'ofl/notoserifhebrew/NotoSerifHebrew[wdth,wght].ttf', '400 600', 'normal', 'wdth=100 wght=400:600', 'notoserifhebrew'),
    ('Gowun Batang', 'ofl/gowunbatang/GowunBatang-Regular.ttf', '400', 'normal', None, 'gowunbatang', 'ko'),
    ('Gowun Batang', 'ofl/gowunbatang/GowunBatang-Bold.ttf', '700', 'normal', None, 'gowunbatang-bold', 'ko'),
    ('IBM Plex Sans KR', 'ofl/ibmplexsanskr/IBMPlexSansKR-Regular.ttf', '400', 'normal', None, 'plexsanskr', 'ko'),
    ('IBM Plex Sans KR', 'ofl/ibmplexsanskr/IBMPlexSansKR-Medium.ttf', '500', 'normal', None, 'plexsanskr-medium', 'ko'),
    ('IBM Plex Sans KR', 'ofl/ibmplexsanskr/IBMPlexSansKR-SemiBold.ttf', '600', 'normal', None, 'plexsanskr-semibold', 'ko'),
    ('Noto Serif TC', 'ofl/notoseriftc/NotoSerifTC[wght].ttf', '400 600', 'normal', 'wght=400:600', 'notoseriftc', 'zh'),
    ('Noto Serif JP', 'ofl/notoserifjp/NotoSerifJP[wght].ttf', '400 600', 'normal', 'wght=400:600', 'notoserifjp', 'ja'),
]


def is_han(c):
    o = ord(c)
    return 0x3400 <= o <= 0x9FFF or 0xF900 <= o <= 0xFAFF or o >= 0x20000


def used_chars(lang=None):
    """lang 이 ko/zh/ja 면 한자는 그 언어 본문과 화면 글자에 쓰인 것만 넣는다(한자 글꼴이 가장 크다)."""
    s = set()
    for f in glob.glob(os.path.join(ROOT, 'web', 'data', '*.json')) + [os.path.join(ROOT, 'web', 'index.html')]:
        t = set(open(f, encoding='utf-8').read())
        b = os.path.basename(f)
        if lang and not (b == 'index.html' or b.startswith(lang + '_')):
            t = {c for c in t if not is_han(c)}
        s |= t
    # 사람이 새로 치는 글자를 위해 늘 넣는 것
    for o in range(0xAC00, 0xD7A4):                      # 한글 완성형 가운데 KS X 1001 2,350자
        ch = chr(o)
        try:
            ch.encode('euc-kr')
            s.add(ch)
        except UnicodeEncodeError:
            pass
    s |= {chr(o) for o in range(0x3131, 0x3190)}         # 한글 호환 자모
    s |= {chr(o) for o in range(0x3040, 0x3100)}         # 히라가나·가타카나
    s |= {chr(o) for o in range(0x20, 0x7F)} | {chr(o) for o in range(0xA0, 0x100)}
    s |= set('‘’“”–—…·•※→←↑↓↗⌃✎⚑「」『』、。・（）！？：；，．')
    return {c for c in s if c.isprintable() or c == ' '}


def main():
    if not os.path.isdir(os.path.join(GF, 'ofl')):
        sys.exit(f'google/fonts 저장소가 없음: {GF}\n'
                 f'  git clone --depth 1 --filter=blob:none --sparse https://github.com/google/fonts.git {GF}\n'
                 f'  (cd {GF} && git sparse-checkout set ' + ' '.join(sorted({os.path.dirname(f[1]) for f in FONTS})) + ')')
    from fontTools.ttLib import TTFont
    from fontTools.varLib import instancer
    chars = used_chars()
    txts = {}
    for lang in (None, 'ko', 'zh', 'ja'):
        txts[lang] = os.path.join('/tmp', f'font_chars_{lang or "all"}.txt')
        open(txts[lang], 'w', encoding='utf-8').write(''.join(sorted(used_chars(lang))))
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    css = ['/* tools/build_fonts.py 가 만든다. 글꼴은 모두 SIL Open Font License — OFL-*.txt */']
    total = 0
    for fam, path, wt, style, axes, name, *lg in FONTS:
        txt = txts[lg[0] if lg else None]
        src = os.path.join(GF, path)
        tmp = src
        if axes:   # 가변 축을 앱이 쓰는 범위로 줄인다
            f = TTFont(src)
            lim = {}
            for a in axes.split():
                k, v = a.split('=')
                lim[k] = tuple(float(x) for x in v.split(':')) if ':' in v else float(v)
            if 'opsz' in [ax.axisTag for ax in f['fvar'].axes] and 'opsz' not in lim:
                lim['opsz'] = (8, 60)
            f = instancer.instantiateVariableFont(f, lim)
            tmp = os.path.join('/tmp', name + '-inst.ttf')
            f.save(tmp)
        out = os.path.join(OUT, name + '.woff')
        subprocess.run(['pyftsubset', tmp, f'--text-file={txt}', '--flavor=woff', f'--output-file={out}',
                        '--layout-features=*', '--no-hinting', '--desubroutinize', '--name-IDs=*'], check=True)
        sz = os.path.getsize(out)
        total += sz
        css.append(f"@font-face{{font-family:'{fam}';src:url('{name}.woff') format('woff');font-weight:{wt};"
                   f"font-style:{style};font-display:swap}}")
        print(f'  {name}.woff {sz/1e6:.2f}MB')
    for d in sorted({os.path.dirname(f[1]) for f in FONTS}):
        shutil.copy(os.path.join(GF, d, 'OFL.txt'), os.path.join(OUT, f'OFL-{os.path.basename(d)}.txt'))
    open(os.path.join(OUT, 'fonts.css'), 'w', encoding='utf-8').write('\n'.join(css) + '\n')
    open(os.path.join(OUT, 'SOURCE.txt'), 'w', encoding='utf-8').write(
        f'google/fonts @ {GF_COMMIT}\n글자 {len(chars)}자로 서브셋. 만든 도구: tools/build_fonts.py\n')
    print(f'글꼴 {len(FONTS)}개 · 합계 {total/1e6:.1f}MB · 글자 {len(chars)}자')


if __name__ == '__main__':
    main()
