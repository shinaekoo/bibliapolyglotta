# -*- coding: utf-8 -*-
"""한국어 본문에서 '소리를 그대로 옮긴 말'을 뽑는다.

    python3 tools/loanwords.py [개수]

데나리온·고르반·호산나처럼 뜻으로 옮기지 않고 음을 빌려 온 말은, 한국어만
읽는 사람이 뜻을 짐작할 수 없다. 이런 말에 낱말 풀이를 열어 주면 값이 크다.

가려내는 법 — 원어 머리말을 로마자로 옮겨, 한국어 낱말의 로마자와 얼마나
닮았는지 본다. '데나리온'은 dēnarion 과 닮지만 '땅'은 country 와 닮지 않는다.
빈도만 보면 땅·왕·모든 같은 평범한 말이 올라와 쓸 수 없다.

사람·지명은 이미 제 팝업이 있으므로 뺀다.
"""
import json
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
D = os.path.join(HERE, '..')
from nameutil import sim, key_ko, key_lat          # noqa: E402

GR = {'α': 'a', 'β': 'b', 'γ': 'g', 'δ': 'd', 'ε': 'e', 'ζ': 'z', 'η': 'e', 'θ': 'th',
      'ι': 'i', 'κ': 'k', 'λ': 'l', 'μ': 'm', 'ν': 'n', 'ξ': 'x', 'ο': 'o', 'π': 'p',
      'ρ': 'r', 'σ': 's', 'ς': 's', 'τ': 't', 'υ': 'u', 'φ': 'ph', 'χ': 'ch',
      'ψ': 'ps', 'ω': 'o'}
HE = {'א': '', 'ב': 'b', 'ג': 'g', 'ד': 'd', 'ה': 'h', 'ו': 'v', 'ז': 'z', 'ח': 'ch',
      'ט': 't', 'י': 'y', 'כ': 'k', 'ך': 'k', 'ל': 'l', 'מ': 'm', 'ם': 'm', 'נ': 'n',
      'ן': 'n', 'ס': 's', 'ע': '', 'פ': 'p', 'ף': 'p', 'צ': 'ts', 'ץ': 'ts', 'ק': 'q',
      'ר': 'r', 'ש': 'sh', 'ת': 't'}


def translit(s):
    """원어 머리말을 로마자로. 악센트·니쿠드는 떨어뜨린다."""
    import unicodedata
    s = unicodedata.normalize('NFD', s)
    out = []
    for ch in s:
        if unicodedata.category(ch) == 'Mn':
            continue
        c = ch.lower()
        out.append(GR.get(c, HE.get(c, c if c.isalpha() and c.isascii() else '')))
    return ''.join(out)


def head(d):
    """풀이 글의 첫 낱말이 머리말이다 (δηνάριον, -ου, τό → δηνάριον)."""
    first = (d or '').strip().split('\n')[0]
    return re.split(r'[,;\s(]', first.strip())[0]


def main(limit):
    O = {}
    for n in ('ox0', 'ox1', 'ox2', 'ox3'):
        f = os.path.join(D, 'web/data/%s.json' % n)
        if os.path.exists(f):
            O.update(json.load(io.open(f, encoding='utf-8')))
    # 사람·지명은 제 팝업이 이미 있다. 번호로만 거르면 새는 것이 있어
    # (라못·야베스·시돈), 한국어 이름 자체로도 거른다.
    names = set()
    for s in ('pi', 'gi', 'oi'):
        f = os.path.join(D, 'web/data/%s.json' % s)
        if not os.path.exists(f):
            continue
        J = json.load(io.open(f, encoding='utf-8'))
        names |= set(J['d'])


    rows = []
    for k, e in O.items():
        if k in names:
            continue
        d = (e.get('d') or '').strip()
        ko = (e.get('r') or {}).get('ko') or []
        if not d or not ko:
            continue
        w, n = ko[0]
        if n < 2 or len(w) < 2:
            continue
        h = head(d)
        t = translit(h)
        if len(t) < 3:
            continue
        # 이름으로 거르는 것은 번호로만 한다. 낱말로 거르면 세겔(Zecher)·
        # 에바(Ephah)처럼 사람 이름이기도 한 말이 함께 떨어져 나간다 —
        # 오히려 그런 말일수록 풀이가 필요하다.
        sc = sim(key_ko(w), key_lat(t))
        if sc < 0.72:                       # 그 아래는 우연이 섞인다 (불에/pur, 배로/belly)
            continue
        rows.append((round(sc, 3), n, k, w, h, t, d.split('\n')[-1][:54].strip()))

    rows.sort(key=lambda r: (-r[0], -r[1]))
    print('소리를 빌려 온 것으로 보이는 말 %d가지 (닮음 0.72 이상)\n' % len(rows))
    print('%-6s %5s  %-9s %-10s %-14s %s' % ('닮음', '횟수', '번호', '한국어', '원어', '로마자'))
    for sc, n, k, w, h, t, d in rows[:limit]:
        print('%-6.3f %5d  %-9s %-10s %-14s %s' % (sc, n, k, w, h, t))
    return 0


if __name__ == '__main__':
    sys.exit(main(int(sys.argv[1]) if len(sys.argv) > 1 else 70))
