# -*- coding: utf-8 -*-
"""고유명사를 옮겨 적다 한 글자 어긋난 데를 찾는다.

    python3 tools/typo_names.py [--all]

계 1:11 의 '빌라멜비아'(→ 빌라델비아) 같은 것을 찾는다. 이런 오타는 눈에
잘 안 띄면서, 이름이 맞지 않아 낱말 연결과 지명·인물 팝업까지 조용히
망가뜨린다.

찾는 법 — 그 절의 **원어 꼬리표**가 가리키는 이름만 견준다. 꼬리표에 달린
이름이 그 절에 통째로는 없는데 **한 글자만 다른** 드문 낱말이 있으면, 그것이
오타다. 꼬리표를 안 보고 이름만 견주면 '하나니'(이름)와 '더하니'(보통말)가
섞여 쓸 수 없다.

한 글자 차이를 빨리 찾으려고 '한 글자 뺀 꼴'을 열쇠로 쓴다. 두 낱말이 길이가
같고 한 글자 뺀 꼴을 하나라도 같이 가지면, 둘은 한 글자만 다르다.

사람이 봐야 한다. 성경에는 한 글자 다른 **다른** 이름이 실제로 많다
(미가/미가야, 아하스/아하시야, 요람/요담, 사울/사울로). 여기 나온 것을
그대로 고치지 말고 인쇄된 성경과 맞춰 본 뒤에 고친다.
"""
import collections
import json
import io
import os
import sys
import unicodedata

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
RARE = 2        # 이보다 드물게 나오면 수상하게 본다
COMMON = 3      # 바른 이름은 적어도 이만큼은 나와야 한다


def toks(s):
    out, cur = [], []
    for ch in (s or ''):
        if unicodedata.category(ch)[0] in ('L', 'M'):
            cur.append(ch)
        elif cur:
            out.append(''.join(cur)); cur = []
    if cur:
        out.append(''.join(cur))
    return out


def dels(w):
    """한 글자씩 뺀 꼴들."""
    return {w[:i] + w[i + 1:] for i in range(len(w))}


def main(show_all):
    names = set()
    for src in ('pi', 'gi', 'oi'):
        f = os.path.join(D, 'web/data/%s.json' % src)
        if not os.path.exists(f):
            continue
        for v in json.load(io.open(f, encoding='utf-8'))['n'].values():
            if len(v) > 1 and v[1] and len(v[1]) >= 2:
                names.add(v[1])
    print('자료에 실린 한국어 이름 %d개' % len(names))

    # 꼬리표 번호 → 한국어 이름
    byid = {}
    for src in ('pi', 'gi', 'oi'):
        f = os.path.join(D, 'web/data/%s.json' % src)
        if not os.path.exists(f):
            continue
        J = json.load(io.open(f, encoding='utf-8'))
        for k, c in J['d'].items():
            v = J['n'].get(c)
            if v and len(v) > 1 and v[1]:
                byid[k] = v[1]

    cnt = collections.Counter()
    for bb in range(66):
        f = os.path.join(D, 'text/ko%02d.json' % bb)
        if not os.path.exists(f):
            continue
        for ch in json.load(io.open(f, encoding='utf-8')):
            for v in (ch or []):
                cnt.update(toks(v))
    print('본문 낱말 %d가지' % len(cnt))

    hits = []
    for bb in range(66):
        ft = os.path.join(D, 'text/ko%02d.json' % bb)
        fa = os.path.join(D, 'web/data/al%02d.json' % bb)
        if not (os.path.exists(ft) and os.path.exists(fa)):
            continue
        T = json.load(io.open(ft, encoding='utf-8'))
        A = json.load(io.open(fa, encoding='utf-8'))
        ow = A.get('ow') or []
        for ci, ch in enumerate(ow):
            for vi, tag in enumerate(ch or []):
                if not tag or ci >= len(T) or vi >= len(T[ci]):
                    continue
                want = {byid[x.split('|')[0]] for x in tag.split(' ')
                        if x.split('|')[0] in byid}
                if not want:
                    continue
                ws = toks(T[ci][vi])
                have = set(ws)
                for nm in want:
                    if nm in have or len(nm) < 3:
                        continue
                    nd = dels(nm)
                    for w in ws:
                        if (len(w) == len(nm) and w != nm and cnt[w] <= RARE
                                and (dels(w) & nd)):
                            hits.append((cnt[w], cnt.get(nm, 0), w, nm,
                                         (bb, ci + 1, vi + 1)))

    seen, out = set(), []
    for h in hits:
        if h[2:5] in seen:
            continue
        seen.add(h[2:5]); out.append(h)
    out.sort(key=lambda t: (t[0], -t[1]))
    print('\n꼬리표의 이름과 한 글자 다른 드문 낱말 %d곳 — 사람이 봐야 한다\n' % len(out))
    print('%-12s %4s  %-12s %4s   곳' % ('본문의 말', '횟수', '꼬리표의 이름', '횟수'))
    for n, c, w, nm, loc in out:
        print('%-12s %4d  %-12s %4d   %d %d:%d' % (w, n, nm, c, *loc))
    return 0


if __name__ == '__main__':
    sys.exit(main('--all' in sys.argv))
