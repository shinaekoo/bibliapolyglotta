# -*- coding: utf-8 -*-
"""'성경 용어와 인물 도감' PDF 에서 풀이·그림·소장처를 뽑는다.

    python3 tools/import_atlas.py <도감.pdf> [--write]

도감은 두 가지를 담고 있어 따로 뽑는다.

  2~15쪽  그림이 딸린 용어 — 성막·에봇·규빗·데나리온·가이사·헤롯
  16~20쪽 개역한글 옛말 풀이 50개 — 가라사대·정녕·궁창·육축

앞엣것은 이미 낱말 풀이가 열리는 말(web/data/tm.json)에 그림과 한국어 설명을
덧붙이는 데 쓰고, 뒤엣것은 원어와 상관없이 **옛말 그 자체**를 풀어 주는
새 자료가 된다. 원어 사전으로는 '가라사대'를 설명할 수 없다.

글은 pdftotext -layout 으로 뽑는다. 왼쪽 칸에 올림말, 오른쪽 칸에 풀이와
구절이 들어가 자리만 보면 갈라진다.

그림은 pdfimages 로 뽑고, 소장처 주소는 쪽마다 달린 링크에서 가져온다.
그림 아래 두 줄(설명 + '소장처 · 라이선스')이 그 그림의 출처다.
"""
import io
import json
import os
import re
import subprocess
import sys

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
REF = re.compile(r'^[가-힣]{1,4}\s*\d+:\d')
CRED = re.compile(r'^(.+?)\s*·\s*(CC0|Public Domain Mark|.*Domain.*|CC BY.*)$')


def pages(pdf, layout=True):
    cmd = ['pdftotext'] + (['-layout'] if layout else []) + [pdf, '-']
    t = subprocess.run(cmd, capture_output=True).stdout.decode('utf-8', 'replace')
    return t.split('\f')


def links(pdf):
    """쪽마다 걸린 바깥 주소."""
    import pypdf
    out = {}
    r = pypdf.PdfReader(pdf)
    for i, p in enumerate(r.pages, 1):
        us = []
        for a in (p.get('/Annots') or []):
            try:
                u = (a.get_object().get('/A') or {}).get('/URI')
                if u and str(u) not in us:
                    us.append(str(u))
            except Exception:
                pass
        if us:
            out[i] = us
    return out


def split_cols(line):
    """왼쪽 칸(올림말)과 오른쪽 칸(풀이)으로 가른다. 칸 사이는 빈칸 셋 이상."""
    m = re.match(r'^(\S.*?)\s{3,}(\S.*)$', line)
    return (m.group(1).strip(), m.group(2).strip()) if m else (None, line.strip())


def parse_entries(txt):
    """올림말 → (풀이, 구절). 올림말 줄 뒤로 들여쓴 줄이 이어진다."""
    out, cur = [], None
    for raw in txt.split('\n'):
        if not raw.strip():
            continue
        left, right = split_cols(raw)
        if left and not left.startswith('BIBLIA') and len(left) <= 24:
            if cur:
                out.append(cur)
            cur = [left, [right] if right else [], '']
        elif cur is not None and (raw.startswith(' ') or not left):
            cur[1].append(right)
    if cur:
        out.append(cur)
    res = []
    for name, body, _ in out:
        body = [b for b in body if b]
        if not body:
            continue
        ref = ''
        while body and REF.match(body[-1]):
            ref = body.pop() + (' · ' + ref if ref else '')
        if not body:
            continue
        res.append({'w': name, 'd': ' '.join(body).strip(), 'r': ref.strip()})
    return res


def cells(line):
    """그림이 둘 나란히 놓인 쪽은 한 줄에 두 칸이 들어온다. 빈칸 셋으로 가른다."""
    return [c.strip() for c in re.split(r'\s{3,}', line.rstrip()) if c.strip()]


def parse_credits(txt):
    """그림 설명과 '소장처 · 라이선스' 를 짝지어 모은다.

    설명 줄 바로 아래에 소장처 줄이 온다. 나란히 놓인 그림은 두 줄 모두
    칸이 둘이므로 같은 자리끼리 짝지어 준다.
    """
    rows = [cells(l) for l in txt.split('\n') if l.strip()]
    out = []
    for i, r in enumerate(rows):
        if not i:
            continue
        prev = rows[i - 1]
        for n, c in enumerate(r):
            m = CRED.match(c)
            if not m:
                continue
            # 설명이 두 줄로 접히는 일이 있어 위로 두 줄까지 이어 받는다
            parts = []
            for k in (i - 2, i - 1):
                if k < 0:
                    continue
                row = rows[k]
                if len(row) <= n and len(row) != 1:
                    continue
                c2 = row[n] if n < len(row) else row[0]
                if CRED.match(c2) or len(c2) > 90:
                    continue
                parts.append(c2)
            cap = ' '.join(parts).strip()
            if not cap:
                continue
            out.append({'cap': cap, 'by': m.group(1).strip(), 'lic': m.group(2).strip()})
    return out


def main(pdf, write):
    P = pages(pdf)
    L = links(pdf)
    terms, gloss, pics = [], [], []
    for i, txt in enumerate(P, 1):
        if 2 <= i <= 15:
            for e in parse_entries(txt):
                e['p'] = i
                terms.append(e)
            for n, c in enumerate(parse_credits(txt)):
                c['p'] = i
                us = L.get(i, [])
                c['u'] = us[n] if n < len(us) else (us[0] if us else '')
                pics.append(c)
        elif 16 <= i <= 20:
            for e in parse_entries(txt):
                gloss.append(e)

    # 머리글·꼬리글과 그림 설명이 올림말인 척 섞여 들어온다. 그림 설명은
    # 이미 pics 에 모았으므로 그것과 같은 줄은 뺀다.
    caps = {c['cap'] for c in pics}
    drop = ('개역한글', 'BIBLIA', '부록', '자료 안내', '이 책의 순서')
    terms = [e for e in terms if not e['w'].startswith(drop) and e['d']
             and e['w'] not in caps and e['d'] not in caps and len(e['w']) <= 16]
    gloss = [e for e in gloss if not e['w'].startswith(drop) and e['d']]

    print('용어 %d개 · 옛말 풀이 %d개 · 그림 %d장' % (len(terms), len(gloss), len(pics)))
    print('\n용어 보기:')
    for e in terms[:6]:
        print('  %-12s %-52s %s' % (e['w'], e['d'][:52], e['r']))
    print('\n옛말 보기:')
    for e in gloss[:6]:
        print('  %-10s %-26s %s' % (e['w'], e['d'][:26], e['r']))
    print('\n그림 보기:')
    for c in pics[:4]:
        print('  %2d쪽 %-18s %-20s %s' % (c['p'], c['by'], c['lic'], c['u'][:46]))

    if write:
        out = {'terms': terms, 'gloss': gloss, 'pics': pics}
        f = os.path.join(D, 'tools/atlas.json')
        io.open(f, 'w', encoding='utf-8').write(json.dumps(out, ensure_ascii=False, indent=1))
        print('\ntools/atlas.json 에 적었습니다.')
    else:
        print('\n(적지 않았습니다 — 적으려면 --write)')
    return 0


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    sys.exit(main(sys.argv[1], '--write' in sys.argv))
