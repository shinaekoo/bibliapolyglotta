# -*- coding: utf-8 -*-
"""뜻이 거의 확정적인 영어 관용구를 그 번역의 낱말에 잇는다.

  python3 tools/fix_phrases.py [--dry]
  build 순서: fix_enders.py 다음, fix_articles.py 앞
              (손으로 고친 fix_links.py 가 언제나 마지막에 이기도록)

'cut off' 는 개역한글에서 거의 언제나 끊어질·끊어지리라·끊쳐질 이다. 뜻이
그만큼 좁은데도 정렬은 자주 놓친다 — 223곳 가운데 68곳이 비어 있었다.

**추측하지 않는다.** 한 절에서 관용구가 나온 횟수와 그 줄기로 시작하는
번역 낱말의 수가 **정확히 같을 때만** 차례대로 잇는다. 수가 다르면
그냥 둔다. 사람이 이미 다르게 판단한 자리는 SKIP 에 적어 건너뛴다.

exclusive 를 켜면 관용구의 영어 낱말이 줄기 아닌 낱말에 걸려 있을 때 뗀다.
다만 **줄기 낱말 바로 옆에 있는 것은 그대로 둔다.** 개역한글은 cut off 를
'끊어 버리지' 처럼 두 낱말로 옮기기도 해서, 그 '버리지' 가 off 를 쥔 것은
옳다. 수 3:16 의 '멀리' 처럼 멀리 떨어져 있는 것만 뗀다.
"""
import json, io, os, sys, unicodedata, collections

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, '..', 'web', 'data') + '/'
TX = os.path.join(HERE, '..', 'text') + '/'
DRY = '--dry' in sys.argv

PHRASES = [
    dict(name='cut off', lang='ko', stem='끊', gap=3,
         first=('cut', 'cutteth'), rest=('off',), exclusive=True,
         # 렘 7:29 는 'Cut off thine hair' — 머리털을 **베어** 버리고 가 맞다.
         # 그 절의 '끊어버리셨음이니라' 는 뒤쪽 rejected 의 짝이다.
         skip={(23, 7, 29)}),

    # 이동 동사. tools/analysis/phrase_mine.py 로 캔 것들이다 — 그 자리에
    # 실제로 걸린 한국어 줄기가 한쪽으로 몰려 있고 빈 자리가 많은 것만 골랐다.
    # cut off 와 달리 exclusive 는 켜지 않는다. 더하기만 하고 떼지 않는다.
    # 몰림이 100% 가 아닌 것은 틀려서가 아니다 — went up 을 '오르니라' 로
    # 옮긴 데는 줄기에 안 잡혀 그냥 지나간다.
    dict(name='went/come up', lang='ko', stem='올라', gap=1,
         first=('went', 'come', 'came', 'gone'), rest=('up',), skip=set()),
    dict(name='went/come down', lang='ko', stem='내려', gap=1,
         first=('went', 'come', 'came', 'gone'), rest=('down',), skip=set()),
    dict(name='rose/stood up', lang='ko', stem='일어', gap=1,
         first=('rose', 'rise', 'stood', 'stand'), rest=('up',), skip=set()),
    dict(name='fell down', lang='ko', stem='엎드', gap=1,
         first=('fell', 'fall'), rest=('down',), skip=set()),
]


def toks(s):
    """앱·fix_links 와 똑같이 끊는다 (엔대시는 낱말 속 글자)."""
    out, cur = [], []
    s = s or ''
    for i, ch in enumerate(s):
        if unicodedata.category(ch)[0] in ('L', 'M'):
            cur.append(ch)
        elif (ch == '–' and cur and i + 1 < len(s)
              and unicodedata.category(s[i + 1])[0] in ('L', 'M')):
            cur.append(ch)
        elif cur:
            out.append(''.join(cur)); cur = []
    if cur: out.append(''.join(cur))
    return out


def text(lang, b):
    p = '%s%s%02d.json' % (TX, lang, b)
    return json.load(io.open(p, encoding='utf-8')) if os.path.exists(p) else None


def spots(ew, ph):
    """관용구가 나온 자리들. 각 자리는 영어 낱말 번호의 묶음이다."""
    low = [w.lower() for w in ew]
    out = []
    for i, w in enumerate(low):
        if w not in ph['first']: continue
        grp = [i]
        for want in ph['rest']:
            for j in range(grp[-1] + 1, min(grp[-1] + ph['gap'] + 1, len(low))):
                if low[j] == want: grp.append(j); break
            else:
                grp = None; break
            if grp is None: break
        if grp and len(grp) == 1 + len(ph['rest']): out.append(grp)
    return out


def main():
    tally = collections.Counter()
    for ph in PHRASES:
        lang = ph['lang']
        for b in range(66):
            f = '%sal%02d.json' % (D, b)
            if not os.path.exists(f): continue
            al = json.load(io.open(f, encoding='utf-8'))
            en, tx = text('en', b), text(lang, b)
            if not en or not tx: continue
            touched = False
            V = al['v']
            for c in range(len(V)):
                for v in range(len(V[c] or [])):
                    rec = V[c][v]
                    if not rec or lang not in rec: continue
                    if (b, c + 1, v + 1) in ph['skip']:
                        tally['건너뜀 (사람이 정한 자리)'] += 1; continue
                    try: tw, ew = toks(tx[c][v]), toks(en[c][v])
                    except Exception: continue
                    gs = spots(ew, ph)
                    if not gs: continue
                    K = [i for i, w in enumerate(tw) if w.startswith(ph['stem'])]
                    if not K:
                        tally['그냥 둠 — 그 줄기의 낱말이 없음'] += 1; continue
                    if len(K) != len(gs):
                        tally['그냥 둠 — 수가 다름'] += 1; continue
                    pairs = set(zip(rec[lang][0::2], rec[lang][1::2]))
                    before = set(pairs)
                    for k, grp in zip(sorted(K), gs):
                        for e in grp:
                            if ph.get('exclusive'):
                                # 줄기 낱말 바로 옆('끊어 버리지' 의 버리지)은 둔다
                                pairs -= {(kk, ee) for kk, ee in pairs
                                          if ee == e and kk not in K
                                          and not any(abs(kk - x) <= 1 for x in K)}
                            pairs.add((k, e))
                    if pairs == before:
                        tally['이미 제대로'] += 1; continue
                    tally['이음'] += len(pairs - before)
                    tally['뗌 (엉뚱한 데 걸려 있던 것)'] += len(before - pairs)
                    rec[lang] = [n for x in sorted(pairs) for n in x]
                    touched = True
            if touched and not DRY:
                json.dump(al, io.open(f, 'w', encoding='utf-8'),
                          ensure_ascii=False, separators=(',', ':'))
    print('관용구 잇기' + (' (세기만 함)' if DRY else ''))
    for k, n in tally.most_common(): print('  %-28s %d' % (k, n))


main()
