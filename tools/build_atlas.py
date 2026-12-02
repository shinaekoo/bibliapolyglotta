# -*- coding: utf-8 -*-
"""도감에서 뽑은 풀이와 그림을 앱 자료로 만든다.

    python3 tools/build_atlas.py <도감.pdf>

tools/import_atlas.py 가 만든 tools/atlas.json 을 바탕으로

  web/data/tx.json  용어 → {d 설명, r 구절, i 그림, c 출처}
  web/img/*.jpg     그림 (가로세로 720px, 품질 80)

소장처·라이선스·작품 주소는 PDF 에서 그대로 가져온다. 그림 설명과 '어느 말의
그림인가'는 손으로 확인해 아래 PICS 에 적었다 — 쪽마다 짜임이 달라 자동으로
집으면 쪽 부제목까지 딸려 들어온다. 스무 장뿐이라 손으로 보는 편이 맞다.

그림은 공개 자료(CC0 · Public Domain Mark)만 쓴다. 출처 줄은 그림마다 따라
붙고, 누르면 그 소장품 기록으로 간다.
"""
import io
import json
import os
import subprocess
import sys

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')

# (atlas.json 의 pics 차례, 어느 말, 그림 설명)
# 사람은 pn: 을 앞에 붙인다 — 인물 팝업에 붙는다.
PICS = [
    (0,  '성막',        '14세기 성경 주석서에 실린 성막 평면도'),
    (1,  '궤',          '언약궤와 그 위의 그룹을 표현한 후대 판화'),
    (2,  '물두멍',      '고대 이집트의 금속 대야. 씻는 그릇의 비교 유물'),
    (3,  '에봇',        '에봇을 입은 아론을 그린 후대 판화'),
    (4,  '세마포',      '이집트에서 전해진 아마 직물 조각. 세마포의 재료'),
    (5,  '만나',        '광야에서 만나를 거두는 장면을 표현한 그림'),
    (6,  '무교',        '출애굽 때 반죽을 들고 떠나는 이야기를 다룬 후대 그림'),
    (7,  '규빗',        '고대 이집트의 규빗 자. 팔 길이를 기준으로 한 자'),
    (8,  '세겔',        '오리 모양의 고대 근동 저울추'),
    (9,  '게라',        '개구리 모양의 저울추. 고대 근동에서 무게를 재던 유물'),
    (10, '데나리온',    '율리우스 카이사르 시대의 데나리온. 복음서보다 앞선 로마 은화'),
    (11, '드라크마',    '아폴론의 머리와 리라를 새긴 드라크마'),
    (12, '렙돈',        '알렉산드로스 얀나이오스 때의 유대 소액 청동화'),
    (13, '다릭',        '왕의 모습이 새겨진 페르시아 다릭 금화'),
    (14, 'pn:아구스도', '아구스도의 얼굴을 새긴 고대 로마 상아 초상'),
    (15, 'pn:디베료',   '디베료 황제를 묘사한 16세기 이탈리아 청동 작품'),
    (16, 'pn:헤롯',     '헤롯 대왕의 명령에 따른 베들레헴 사건을 그린 후대 회화'),
    (17, 'pn:안티파스', '헤롯 안티파스 앞에 선 예수를 표현한 후대 판화'),
    (18, 'pn:아구스도', '대리석으로 조각한 아구스도 황제의 얼굴'),
    (19, 'pn:헤롯',     '월계관을 쓴 헤롯 대왕의 조각상을 묘사한 판화'),
]

# 도감의 올림말이 앱의 줄기와 다른 것
ALIAS = {'성막 · 회막': '성막', '분봉왕': '분봉', '규빗 · 척': '규빗', '침례 · 세례': '침례',
         '무교병': '무교', '초막': '초막', '솔로몬 성전': '성전'}


# PDF 의 그림 대신 쓸 것. 더 또렷한 사진을 따로 받았을 때 여기에 적는다.
# 'u' 를 비워 두면 출처 줄에 링크를 걸지 않는다 — 다른 작품의 링크를 물려받아
# 엉뚱한 소장품을 가리키느니 아예 걸지 않는 편이 낫다.
SWAP = {
    # The Met 08.170.89 — 옥타비아누스(아구스도)의 은 데나리온, 기원전 29~27년경.
    # 소장품 기록에 'Public Domain' 으로 표시되어 있다. PDF 의 다른 Met 그림은
    # CC0 로 적혀 있지만, 이 한 장은 기록에서 확인한 말 그대로 적는다.
    10: {'f': 'tools/atlas_img/denarius.jpg',
         'cap': '아구스도의 얼굴을 새긴 은 데나리온. 기원전 29~27년경으로 복음서보다 앞선다',
         'by': 'The Met', 'lic': 'Public Domain',
         'u': 'https://www.metmuseum.org/art/collection/search/248037'},
    # 언약궤 — 판 아래에 'CALMET'과 'J. Pine Sculp'가 새겨져 있다. 도판 자체가
    # 말하는 것만 적는다. 18세기 책이라 저작권은 소멸했다.
    1: {'f': 'tools/atlas_img/ark_lamy.jpg',
        'cap': '언약궤와 그룹, 아론의 지팡이와 만나 항아리. 존 파인(J. Pine)이 새긴 동판화 (Calmet)',
        'by': 'Internet Archive', 'lic': 'Public Domain',
        'u': 'https://archive.org/details/apparatusbiblicu00lamy/page/n127/mode/1up'},
}


def imgfiles(pics):
    """그림 파일을 '쪽과 그 쪽에서 몇 번째'로 짝지어 준다.

    차례만 세면 안 된다 — pdfimages 는 1쪽과 21쪽 그림까지 뽑는데 풀이는
    2~15쪽만 읽으므로, 그대로 세면 전부 한 칸씩 밀려 데나리온 자리에
    개구리 저울추가 들어간다.
    """
    lst = subprocess.run(['pdfimages', '-list', '/tmp/pdfin/doc.pdf'],
                         capture_output=True).stdout.decode()
    bypage = {}
    for ln in lst.split('\n')[2:]:
        f = ln.split()
        if len(f) > 3 and f[2] != 'smask':
            pg, num = int(f[0]), int(f[1])
            bypage.setdefault(pg, []).append('/tmp/pdfin/img/p-%03d-%03d.png' % (pg, num))
    seen, out = {}, {}
    for n, c in enumerate(pics):
        pg = c['p']
        k = seen.get(pg, 0)
        seen[pg] = k + 1
        fs = bypage.get(pg, [])
        if k < len(fs):
            out[n] = fs[k]
    return out


def main(pdf):
    A = json.load(io.open(os.path.join(D, 'tools/atlas.json'), encoding='utf-8'))
    files = imgfiles(A['pics'])
    outdir = os.path.join(D, 'web/img')
    os.makedirs(outdir, exist_ok=True)
    from PIL import Image

    pic = {}
    for n, who, cap in PICS:
        c = dict(A['pics'][n])
        sw = SWAP.get(n)
        if sw:
            c.update({k: v for k, v in sw.items() if k != 'f'})
            cap = sw['cap']
        # 바꿔 넣을 그림이 아직 없으면 PDF 의 것을 그대로 쓴다. 자리만 잡아 두고
        # 파일을 나중에 받을 때가 있어서다.
        src = os.path.join(D, sw['f']) if sw else None
        if src and not os.path.exists(src):
            print('아직 없음 — PDF 그림을 그대로 둔다:', sw['f'])
            c, cap, src = dict(A['pics'][n]), PICS[[x[0] for x in PICS].index(n)][2], None
        if src is None:
            src = files.get(n)
        if not src or not os.path.exists(src):
            print('그림 없음:', n, who)
            continue
        name = 'a%02d.jpg' % n
        im = Image.open(src).convert('RGB')
        w, h = im.size
        if max(w, h) > 720:
            k = 720 / max(w, h)
            im = im.resize((int(w * k), int(h * k)), Image.LANCZOS)
        im.save(os.path.join(outdir, name), quality=80, optimize=True, progressive=True)
        e = {'i': name, 'cap': cap}
        if c.get('by'):
            e.update({'by': c['by'], 'lic': c['lic'], 'u': c['u']})
        pic.setdefault(who, []).append(e)

    # 사람은 인물 팝업으로 간다. 도감의 올림말이 '헤롯 대왕'처럼 길어
    # 인물 자료의 이름과 그대로 맞지 않으므로 맞출 열쇠를 따로 적는다.
    PEOPLE = {'아구스도': '아구스도', '디베료': '디베료',
              '헤롯 대왕': '헤롯', '헤롯 안티파스': '안티파스'}
    # 풀이가 아니라 쪽 설명이 올림말로 잘못 잡힌 것
    JUNK = ('로마 은화.', '성경 속 인물', '가이사의 형상', 'The Met')

    tx, pn = {}, {}
    for e in A['terms']:
        w0 = e['w']
        if w0.startswith(JUNK):
            continue
        if w0 in PEOPLE:
            pn.setdefault(PEOPLE[w0], {}).update({'d': e['d'], 'r': e['r']})
            continue
        w = ALIAS.get(w0, w0)
        if len(w) > 12 or '·' in w:
            continue
        tx[w] = {'d': e['d'], 'r': e['r']}
    for who, ps in pic.items():
        if who.startswith('pn:'):
            pn.setdefault(who[3:], {})['p'] = ps
        else:
            tx.setdefault(who, {'d': '', 'r': ''})['p'] = ps
    tx = {k: v for k, v in tx.items() if v.get('d') or v.get('p')}

    # 거르기 전의 모든 것. 검토기(atlas_editor.py)가 이것을 읽는다.
    io.open(os.path.join(D, 'tools/atlas_all.json'), 'w', encoding='utf-8').write(
        json.dumps({'t': tx, 'pn': pn}, ensure_ascii=False, indent=1))

    # 무엇을 넣을지는 사람이 고른다 (tools/atlas_editor.py 로 만든 검토기).
    # **고른 것만 들어간다** — 자동으로 뽑은 글에는 쪽 맨 아래 주석까지 섞여
    # 들어오므로, 기본을 '안 넣음'으로 두고 하나씩 넣는 편이 안전하다.
    # 열쇠는 't:규빗' · 'pn:헤롯' · 't:궤#2'(둘째 그림) 꼴이다.
    ed = {}
    fe = os.path.join(D, 'tools/atlas_edits.json')
    if os.path.exists(fe):
        ed = json.load(io.open(fe, encoding='utf-8'))
    # 먼저 고친 글을 반영하고, 그림 차례를 가리키는 열쇠를 처리한다
    for key, o in ed.items():
        g, _, w = key.partition(':')
        w, _, idx = w.partition('#')
        e = (tx if g == 't' else pn).get(w)
        if not e or idx:
            continue
        if 'd' in o:
            e['d'] = o['d']
        if 'r' in o:
            e['r'] = o['r']

    def picked(g, w, n):
        o = ed.get('%s:%s' % (g, w)) if n == 1 else ed.get('%s:%s#%d' % (g, w, n))
        return bool(o and o.get('on'))

    for g, box in (('t', tx), ('pn', pn)):
        for w in list(box):
            e = box[w]
            e['p'] = [x for n, x in enumerate(e.get('p') or [], 1) if picked(g, w, n)]
            keep = bool(ed.get('%s:%s' % (g, w), {}).get('on'))
            if not keep:
                e.pop('d', None); e.pop('r', None)
            if not e.get('p') and not e.get('d'):
                box.pop(w)
            elif not e.get('p'):
                e.pop('p', None)
    print('넣기로 고른 것 — 용어 %d개 · 인물 %d명' % (len(tx), len(pn)))

    f = os.path.join(D, 'web/data/tx.json')
    out = {'t': tx, 'pn': pn}
    # 다른 메뉴 언어 번역 (tools/i18n_content.py) — 한국어 풀이를 고쳤으면 그쪽도 고칠 것
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from i18n_content import tx_apply
    for m in tx_apply(out):
        print('  번역 없음:', m)
    io.open(f, 'w', encoding='utf-8').write(
        json.dumps(out, ensure_ascii=False, separators=(',', ':')))
    tot = sum(os.path.getsize(os.path.join(outdir, x)) for x in os.listdir(outdir))
    print('용어 %d개 · 그림 %d장 (%.1fMB) · 인물 그림 %d명'
          % (len(tx), sum(len(v) for v in pic.values()), tot / 1048576, len(pn)))
    print('그림이 붙은 말:', ' '.join(k for k in tx if tx[k].get('p')))
    print('인물:', ' '.join(pn))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else '/tmp/pdfin/doc.pdf'))
