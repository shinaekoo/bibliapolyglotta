# -*- coding: utf-8 -*-
"""한국어 본문에서 빠진 것으로 의심되는 자리를 뽑아 대조표로 만든다.

  python3 tools/analysis/text_gaps.py [내보낼 파일]

고치지는 않는다. 개역한글 본문은 인쇄된 것과 한 글자도 달라서는 안 되고,
확인 전에는 고치지 않는 것이 규칙이기 때문이다. 사람이 인쇄본과 맞대어
보라고 목록만 만든다.

두 가지를 본다.
  가. 영어에는 있는데 한국어가 아예 빈 절
  나. 원어에 하나님(H430·G2316)이 있는데 한국어에 '하나님' 이 없는 절.
      개역한글이 여호와·주·신 으로 옮긴 자리는 빼서 잡음을 줄인다.
"""
import sys, io, os, json, re

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from wordrule import toks

ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, '..', '본문-대조표.md')
BC = {x['i']: x['ko'] for x in json.load(
    io.open(os.path.join(ROOT, 'web', 'data', 'bc.json'), encoding='utf-8'))}
# 끝을 막아야 한다. ^H0*430 만 쓰면 H4305(비를 내리다) 까지 걸린다.
GOD = re.compile(r'^(?:H0*430|G0*2316)[A-Z]?$')
ALT = ('하나님', '여호와', '주께', '주의', '주를', '주는', '주여', '신이', '신을')


def load(l, b):
    p = os.path.join(ROOT, 'text', '%s%02d.json' % (l, b))
    return json.load(io.open(p, encoding='utf-8')) if os.path.exists(p) else None


def cell(t, c, v):
    try:
        return (t[c][v] or '').strip()
    except Exception:
        return ''


def main():
    empty, god = [], []
    for b in range(66):
        K, E = load('ko', b), load('en', b)
        if not K or not E:
            continue
        ap = os.path.join(ROOT, 'web', 'data', 'al%02d.json' % b)
        OW = (json.load(io.open(ap, encoding='utf-8')).get('ow') or []) \
            if os.path.exists(ap) else []
        for c in range(len(E)):
            for v in range(len(E[c] or [])):
                e, k = cell(E, c, v), cell(K, c, v)
                if e and not k:
                    empty.append((b, c + 1, v + 1, e)); continue
                if not k:
                    continue
                ow = ''
                if c < len(OW) and OW[c] and v < len(OW[c]):
                    ow = OW[c][v] or ''
                if not any(GOD.match(t.split('|')[0]) for t in ow.split()):
                    continue
                if any(a in k for a in ALT):
                    continue
                god.append((b, c + 1, v + 1, k, e))

    L = []
    L.append('# 개역한글 본문 대조표\n')
    L.append('자동으로 뽑은 **의심 목록**이다. 고친 것은 하나도 없다.')
    L.append('인쇄된 개역한글과 맞대어 보고, 다른 데를 아래 빈칸에 적어 주면 된다.\n')
    L.append('본문은 scrollmapper/bible_databases · Beblia 의 퍼블릭 도메인 자료다.\n')

    L.append('\n## 가. 한국어가 아예 빈 절 — %d개\n' % len(empty))
    L.append('영어에는 있는데 한국어가 비어 있다. 사본에 따라 없는 절도 섞여 있지만,')
    L.append('고후 13:14(축도)처럼 어느 한국어 성경에나 있는 절도 들어 있다.\n')
    for b, c, v, e in empty:
        L.append('### %s %d:%d' % (BC.get(b, b), c, v))
        L.append('- KJV: %s' % e)
        L.append('- 개역한글: `                                        `')
        L.append('')

    L.append('\n## 나. 원어에 하나님이 있는데 한국어에 없는 절 — %d개\n' % len(god))
    L.append('여호와·주·신 으로 옮긴 자리는 뺐다. 그래도 정상인 것이 섞여 있다.\n')
    L.append('| 책 | 장:절 | 지금 한국어 본문 | 맞는지 |')
    L.append('|---|---|---|---|')
    for b, c, v, k, e in god:
        L.append('| %s | %d:%d | %s | |' % (BC.get(b, b), c, v, k.replace('|', '/')))

    io.open(OUT, 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print('빈 절 %d개 · 하나님 빠짐 의심 %d개' % (len(empty), len(god)))
    print('→ %s' % os.path.abspath(OUT))


main()
