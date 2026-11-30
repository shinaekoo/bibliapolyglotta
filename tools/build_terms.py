# -*- coding: utf-8 -*-
"""한국어 본문에서 낱말 풀이를 열어 줄 말을 골라 web/data/tm.json 을 만든다.

    python3 tools/build_terms.py

한국어 낱말을 아무거나 눌러 원어 풀이를 열면 '그리고'·'있는' 같은 말에도
헬라어 사전이 뜬다. 그래서 **골라 둔 말에만** 연다.

고른 기준은 한국어만 읽는 사람이 뜻을 짐작할 수 없는 말이다 — 음을 빌려 온
말(데나리온·호산나), 값을 모르면 비유가 안 통하는 도량형(규빗·에바), 그리고
그 시대를 알아야 하는 예배·절기·무리 이름(속죄소·바리새인·천부장).

낱말이 아니라 **원어 번호**로 고른다. 그래야 '데나리온씩'·'세겔을'처럼 조사가
붙은 꼴이 저절로 따라온다. 본문의 그 자리가 원어까지 이어져 있어야 하므로,
tools/fix_links.py 로 연결을 고치면 닿는 자리가 늘어난다.
"""
import json
import io
import os
import sys
import unicodedata

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')

# 갈래: 돈 money · 도량형 measure · 예배 worship · 절기 feast · 무리 group
TERMS = {
    'money': {
        'G1220': '데나리온', 'G5007': '달란트', 'G3414': '므나', 'G1406': '드라크마',
        'G0787': '앗사리온', 'G3016': '렙돈', 'H8255': '세겔', 'H1626': '게라',
        'H1871': '다릭',
    },
    'measure': {
        'H0520A': '규빗', 'H0521': '규빗', 'H0374': '에바', 'H1969': '힌',
        'H2563C': '호멜', 'H1324': '밧', 'H6016B': '오멜',
    },
    'worship': {
        'H5930A': '번제', 'H2403H': '속죄제', 'H4503G': '소제', 'H5262': '전제',
        'H8002': '화목제', 'H8573': '요제', 'H8641': '거제', 'H0817': '속건제',
        'H3727': '속죄소', 'H0646': '에봇', 'H4908': '성막', 'H6944H': '지성소',
        'H0224': '우림', 'H5139': '나실인', 'H4643': '십일조', 'G2878': '고르반',
    },
    'feast': {
        'H7676': '안식일', 'H6453': '유월절', 'H4682': '무교절', 'H3104': '희년',
        'H5521': '초막절', 'H7620G': '칠칠절', 'G1456': '수전절', 'H2320H': '월삭',
    },
    'group': {
        'G5506': '천부장', 'G1543': '백부장', 'G2760': '백부장', 'G2265': '헤롯당',
        'G3531': '니골라당', 'G4864': '회당', 'G0752': '회당장', 'G5330': '바리새인',
        'G1122': '서기관', 'H5608B': '서기관', 'G4523': '사두개인',
    },
}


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


def main():
    byid = {}
    for cat, m in TERMS.items():
        for k in m:
            byid[k] = cat

    O = {}
    for n in ('ox0', 'ox1', 'ox2', 'ox3'):
        f = os.path.join(D, 'web/data/%s.json' % n)
        if os.path.exists(f):
            O.update(json.load(io.open(f, encoding='utf-8')))
    miss = [k for k in byid if k not in O]
    if miss:
        print('풀이가 없는 번호:', miss)

    # 본문에서 그 자리가 한국어까지 이어져 있는지 센다
    reach = {k: 0 for k in byid}
    tagged = {k: 0 for k in byid}
    forms = {}
    for bb in range(66):
        fa = os.path.join(D, 'web/data/al%02d.json' % bb)
        ft = os.path.join(D, 'text/ko%02d.json' % bb)
        if not (os.path.exists(fa) and os.path.exists(ft)):
            continue
        A = json.load(io.open(fa, encoding='utf-8'))
        K = json.load(io.open(ft, encoding='utf-8'))
        for ci, ch in enumerate(A.get('ow') or []):
            for vi, tag in enumerate(ch or []):
                if not tag:
                    continue
                rec = A['v'][ci][vi] or {}
                pr, kp = rec.get('or') or [], rec.get('ko') or []
                kt = toks(K[ci][vi]) if ci < len(K) and vi < len(K[ci]) else []
                for o, x in enumerate(tag.split(' ')):
                    d = x.split('|')[0]
                    if d not in byid:
                        continue
                    tagged[d] += 1
                    es = [pr[i + 1] for i in range(0, len(pr), 2) if pr[i] == o]
                    ks = [kp[j] for j in range(0, len(kp), 2) if kp[j + 1] in es]
                    if ks:
                        reach[d] += 1
                        for i in ks:
                            if i < len(kt):
                                forms.setdefault(d, set()).add(kt[i])

    out = {k: byid[k] for k in sorted(byid)}
    io.open(os.path.join(D, 'web/data/tm.json'), 'w', encoding='utf-8').write(
        json.dumps(out, ensure_ascii=False, separators=(',', ':')))

    t = sum(tagged.values()); r = sum(reach.values())
    print('\n고른 말 %d가지 · 본문에 꼬리표가 달린 자리 %d곳 · 한국어까지 닿는 자리 %d곳 (%.0f%%)'
          % (len(byid), t, r, 100 * r / t if t else 0))
    print('\n닿는 비율이 낮은 것 (연결을 손봐야 한다):')
    low = [(reach[k], tagged[k], k, TERMS[byid[k]][k]) for k in byid if tagged[k] >= 4]
    low.sort(key=lambda x: (x[0] / x[1]) if x[1] else 0)
    for r0, t0, k, w in low[:14]:
        ex = ' '.join(sorted(forms.get(k, set()))[:4])
        print('   %-9s %-7s %3d/%-3d  %s' % (k, w, r0, t0, ex))
    print('\nweb/data/tm.json 을 적었습니다.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
