# -*- coding: utf-8 -*-
"""자료에 실린 한국어 이름을 본문이 실제로 쓰는 말과 견준다.

    python3 tools/check_names.py [--write]

'야고보'가 '야'로 나오던 것 같은 데를 찾는다. 원인은 이름 후보를 영어 이름과의
소리 닮음으로만 고르는 데 있다. 음역이 짧을수록 닮음 점수가 높게 나오기 쉬워
(야 0.571 > 야고보 0.364) 토막이 이긴다.

여기서는 소리를 보지 않는다. 그 사람·그 곳의 원어 꼬리표가 달린 절에서
한국어 본문이 실제로 어떤 말을 쓰는지 세어, 가장 많이 쓰인 말을 바른
이름으로 본다. 조사는 ko_names.ko_bare 로 뗀다.

--write 를 주면 pi.json·gi.json 의 이름을 그 말로 고친다.
"""
import json
import io
import os
import sys
import collections
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
D = os.path.join(HERE, '..')
from ko_names import ko_bare as _ko_bare                       # noqa: E402
from nameutil import sim, key_ko, key_lat                      # noqa: E402

TX = os.path.join(D, 'text')


def ko_bare(nm, en):
    """조사를 뗀다. 닮음값은 반드시 진짜를 넘겨야 한다 — 1.0 을 넘기면
    '고라'가 '라'를 조사로 보고 '고'까지 깎인다."""
    return _ko_bare(nm, en, TX, sim, key_ko, key_lat)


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


def main(write):
    IDX = {s: json.load(io.open(os.path.join(D, 'web/data/%s.json' % s), encoding='utf-8'))
           for s in ('pi', 'gi')}
    # 꼬리표 번호 → (어느 자료, 대표 번호)
    owner = {}
    for s, J in IDX.items():
        for k, c in J['d'].items():
            owner[k] = (s, c)

    # 꼬리표가 달린 절마다, 그 자리의 한국어 낱말을 모은다
    used = collections.defaultdict(collections.Counter)
    for bb in range(66):
        fa = os.path.join(D, 'web/data/al%02d.json' % bb)
        ft = os.path.join(TX, 'ko%02d.json' % bb)
        fe = os.path.join(TX, 'en%02d.json' % bb)
        if not (os.path.exists(fa) and os.path.exists(ft)):
            continue
        A = json.load(io.open(fa, encoding='utf-8'))
        K = json.load(io.open(ft, encoding='utf-8'))
        E = json.load(io.open(fe, encoding='utf-8'))
        for ci, ch in enumerate(A.get('ow') or []):
            for vi, tag in enumerate(ch or []):
                if not tag:
                    continue
                rec = (A['v'][ci][vi] or {}) if ci < len(A['v']) and vi < len(A['v'][ci]) else {}
                pr, kp = rec.get('or') or [], rec.get('ko') or []
                if not (pr and kp):
                    continue
                kt = toks(K[ci][vi]) if ci < len(K) and vi < len(K[ci]) else []
                et = toks(E[ci][vi]) if ci < len(E) and vi < len(E[ci]) else []
                if not kt:
                    continue
                for o, x in enumerate(tag.split(' ')):
                    d = x.split('|')[0]
                    if d not in owner:
                        continue
                    # 원어 자리 o → 영어 자리들 → 한국어 자리들
                    for i in range(0, len(pr), 2):
                        if pr[i] != o:
                            continue
                        e = pr[i + 1]
                        if e >= len(et) or not et[e][:1].isupper():
                            continue           # 고유명사로 옮긴 자리만 본다
                        for j in range(0, len(kp), 2):
                            if kp[j + 1] == e and kp[j] < len(kt):
                                used[owner[d][1]][(kt[kp[j]], et[e])] += 1

    bad = []
    for s, J in IDX.items():
        for k, v in J['n'].items():
            if len(v) < 2:
                continue
            cur = v[1]
            c = used.get(k)
            if not c:
                continue
            # 낱말을 세고 나서 조사를 뗀다 — 영어 이름이 있어야 제대로 뗀다
            bare = collections.Counter()
            for (w, e), m in c.items():
                bare[ko_bare(w, v[0])] += m
            top, n = bare.most_common(1)[0]
            tot = sum(bare.values())
            if not top or top == cur or n < 2 or n < tot * 0.5:
                continue
            bad.append((n, tot, s, k, v[0], cur, top))

    bad.sort(key=lambda t: -t[0])
    print('본문이 쓰는 말과 다른 이름 %d개\n' % len(bad))
    print('%-5s %-9s %-20s %-10s %-10s %s' % ('자료', '번호', '영어', '자료의 이름', '본문의 말', '쓰임'))
    for n, tot, s, k, en, cur, top in bad:
        print('%-5s %-9s %-20s %-10s %-10s %d/%d' % (s, k, en[:20], cur, top, n, tot))

    if write and bad:
        for s in IDX:
            J = IDX[s]
            for n, tot, s2, k, en, cur, top in bad:
                if s2 == s:
                    J['n'][k][1] = top
            io.open(os.path.join(D, 'web/data/%s.json' % s), 'w', encoding='utf-8').write(
                json.dumps(J, ensure_ascii=False, separators=(',', ':')))
        print('\n고쳐 적었습니다.')
    elif bad:
        print('\n(적지 않았습니다 — 적으려면 --write)')
    return 0


if __name__ == '__main__':
    sys.exit(main('--write' in sys.argv))
