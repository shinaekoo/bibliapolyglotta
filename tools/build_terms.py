# -*- coding: utf-8 -*-
"""한국어 본문에서 낱말 풀이를 열어 줄 말을 골라 web/data/tm.json 을 만든다.

    python3 tools/build_terms.py

한국어 낱말을 아무거나 눌러 원어 풀이를 열면 '그리고'·'있는' 같은 말에도
헬라어 사전이 뜬다. 그래서 **골라 둔 말에만** 연다.

고른 기준은 한국어만 읽는 사람이 뜻을 짐작할 수 없는 말이다 — 음을 빌려 온
말(데나리온·호산나), 값을 모르면 비유가 안 통하는 도량형(규빗·에바), 그리고
그 시대를 알아야 하는 예배·절기·무리 이름(속죄소·바리새인·천부장).

원어 번호로 고르되, 낱말 꼴로 한 번 더 거른다. 번호만 보면 정렬이 낱말
하나하나까지 정확하지 않아서 '열조'의 번호가 '가로되'·'감동되어'에도 번진다.
그래서 번호와 함께 **그 말의 줄기**(제사장·규빗)를 적어 두고, 본문 낱말이 그
줄기를 품을 때만 표시한다. '제사장들'·'데나리온씩'은 따라오고 '거민과'는 빠진다.

'궤'가 '언약궤'·'증거궤' 안에 들어 있으므로 앞부분만 보지 않고 품는지를 본다.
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
        'H7133A': '예물', 'H0727': '궤', 'H5715': '증거궤', 'H4150I': '회막',
        'H6607': '회막문', 'H4135A': '할례', 'H5088': '서원', 'G0907': '세례',
        'H4635': '진설병', 'G4286': '진설병', 'H0906': '세마포', 'H3595': '물두멍',
        'H8655': '드라빔', 'H4720': '성소', 'H6944G': '성소', 'H4196': '제단',
        'G2379': '제단', 'G3131': '만나',
        # 만나(음식)는 G3131 뿐이다. H4672·G2147 은 '만나다(to find)'라서
        # 넣으면 '만나니'·'만나거든'에 광야의 만나 그림이 붙는다.
    },
    'feast': {
        'H7676': '안식일', 'H6453': '유월절', 'H4682': '무교', 'H3104': '희년',
        'H5521': '초막', 'H7620G': '칠칠절', 'G1456': '수전절', 'H2320H': '월삭',
        'H0143': '아달월', 'H0024': '아빕월', 'H2557A': '유교병',
    },
    # 번제물·소제물·화목제물·무교병·초막은 번제·소제·화목제·무교절·초막절과
    # 원어 번호가 같아 따로 적지 않아도 따라온다. 언약궤도 궤(H0727)와 같다.
    'law': {
        'G3551': '율법', 'H2706G': '율례', 'H2708': '규례', 'H4687': '계명',
        'G2098': '복음', 'G4202': '음행', 'H6912': '장사', 'H1698': '염병',
        'H5035B': '비파', 'G1654': '구제', 'H5410B': '첩경', 'H5667': '전집물',
        'H0001G': '열조', 'H2100H': '유출병', 'G2411': '성전', 'H2506A': '분깃',
        'H4256': '반차', 'H2564': '역청',
    },
    'cry': {
        'G4518': '사박다니',
    },
    'group': {
        'G5506': '천부장', 'G1543': '백부장', 'G2760': '백부장', 'G2265': '헤롯당',
        'G3531': '니골라당', 'G4864': '회당', 'G0752': '회당장', 'G5330': '바리새인',
        'G1122': '서기관', 'H5608B': '서기관', 'G4523': '사두개인',
        'G1484': '이방인', 'H4294H': '지파', 'H1004M': '족속', 'H1471A': '열방',
        'H5030': '선지자', 'H3548': '제사장', 'G0749': '대제사장',
        # '분봉'만 줄기로 두면 '분봉 왕 헤롯'에서 '분봉'에만 표시가 붙어,
        # 마치 '분봉'이라는 행정 단위를 가리키는 것처럼 읽힌다. 줄기는
        # '분봉왕'으로 두고, 띄어 쓴 자리는 화면에서 두 낱말을 묶어 표시한다.
        'G5076': '분봉왕', 'G5075': '분봉왕',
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
                    stem = TERMS[byid[d]][d]
                    ks = [i for i in ks if i < len(kt) and stem in kt[i]]
                    if ks:
                        reach[d] += 1
                        for i in ks:
                            forms.setdefault(d, set()).add(kt[i])

    out = {k: [byid[k], TERMS[byid[k]][k]] for k in sorted(byid)}
    io.open(os.path.join(D, 'web/data/tm.json'), 'w', encoding='utf-8').write(
        json.dumps(out, ensure_ascii=False, separators=(',', ':')))

    t = sum(tagged.values()); r = sum(reach.values())
    print('\n고른 말 %d가지 · 본문에 꼬리표가 달린 자리 %d곳 · 한국어까지 닿는 자리 %d곳 (%.0f%%)'
          % (len(byid), t, r, 100 * r / t if t else 0))
    print('\n고른 말과 딴판인 낱말에도 표시가 붙는 것 — 원어가 여러 뜻이거나 연결이 어긋난 자리다:')
    bad = []
    for k in byid:
        w = TERMS[byid[k]][k]
        fs = forms.get(k, set())
        if not fs:
            continue
        off = [x for x in fs if not (x.startswith(w[:2]) or w.startswith(x[:2]))]
        if len(off) > len(fs) * 0.4 and len(fs) >= 3:
            bad.append((len(off) / len(fs), k, w, sorted(off)[:5]))
    bad.sort(reverse=True)
    for r, k, w, ex in bad[:16]:
        print('   %-9s %-7s %3.0f%%  %s' % (k, w, 100 * r, ' '.join(ex)))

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
