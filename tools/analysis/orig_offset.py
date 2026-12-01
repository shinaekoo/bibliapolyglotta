# -*- coding: utf-8 -*-
"""원어(ow)가 그 절의 영어와 맞는지 보고, 어긋났으면 얼마나 밀렸는지 찾는다.

ox*.json 이 스트롱 번호마다 영어 번역어를 갖고 있으므로, 그 낱말들이
같은 자리의 KJV 절에 실제로 나오는지로 점수를 매긴다. 그런 다음 장·절을
조금씩 밀어 보며 가장 잘 맞는 자리를 찾는다. 0,0 이 아니면 어긋난 것이다.

  python3 tools/analysis/orig_offset.py            # 전체
  python3 tools/analysis/orig_offset.py 18         # 한 책만, 장별로
"""
import json, io, os, sys, unicodedata, collections

D = 'web/data/'; TX = 'text/'
OFF = [(0,0),(0,1),(1,0),(1,1),(0,-1),(-1,0),(-1,-1),(1,-1),(-1,1)]


def toks(s):
    out, cur = [], []
    for i, ch in enumerate(s or ''):
        if unicodedata.category(ch)[0] in ('L','M'): cur.append(ch)
        elif cur: out.append(''.join(cur)); cur = []
    if cur: out.append(''.join(cur))
    return out


print('사전 읽는 중...', file=sys.stderr)
GL = {}
for f in ('ox0','ox1','ox2','ox3'):
    p = D + f + '.json'
    if not os.path.exists(p): continue
    for k, e in json.load(io.open(p, encoding='utf-8')).items():
        ws = set()
        for w, n in (e.get('r', {}).get('en') or [])[:6]:
            if len(w) > 2: ws.add(w.lower())
        if ws: GL[k] = ws


def score(ow_cell, en_text):
    """그 절의 원어 낱말들이 내놓는 영어가 실제 영어 절에 몇이나 있나."""
    if not ow_cell or not en_text: return None
    ew = {w.lower() for w in toks(en_text)}
    hit = n = 0
    for t in ow_cell.split():
        s = t.split('|')[0]
        g = GL.get(s) or GL.get(s.rstrip('ABCDEFGH'))
        if not g: continue
        n += 1
        if g & ew: hit += 1
    return (hit, n)


def book(b, per_chapter=False):
    ap = '%sal%02d.json' % (D, b)
    ep = '%sen%02d.json' % (TX, b)
    if not (os.path.exists(ap) and os.path.exists(ep)): return None
    A = json.load(io.open(ap, encoding='utf-8')); en = json.load(io.open(ep, encoding='utf-8'))
    ow = A.get('ow') or []
    tot = collections.Counter(); cnt = collections.Counter()
    bych = collections.defaultdict(lambda: collections.Counter())
    bychn = collections.defaultdict(lambda: collections.Counter())
    for c in range(1, len(ow)):
        for v in range(1, len(ow[c] or [])):
            cell = ow[c][v]
            if not cell: continue
            for dc, dv in OFF:
                cc, vv = c + dc, v + dv
                if not (1 <= cc <= len(en) and 1 <= vv <= len(en[cc-1] or [])): continue
                r = score(cell, en[cc-1][vv-1])
                if not r or r[1] < 3: continue
                tot[(dc,dv)] += r[0]; cnt[(dc,dv)] += r[1]
                bych[c][(dc,dv)] += r[0]; bychn[c][(dc,dv)] += r[1]
    if not cnt: return None
    rate = {k: tot[k] / cnt[k] for k in cnt if cnt[k] > 30}
    if not rate: return None
    best = max(rate, key=rate.get)
    if per_chapter:
        for c in sorted(bych):
            rr = {k: bych[c][k]/bychn[c][k] for k in bychn[c] if bychn[c][k] >= 5}
            if not rr: continue
            bb = max(rr, key=rr.get)
            if bb != (0,0):
                print('   %d장: 가장 잘 맞는 밀림 %s (%.0f%%)  제자리는 %.0f%%'
                      % (c, bb, 100*rr[bb], 100*rr.get((0,0), 0)))
    return best, rate.get(best, 0), rate.get((0,0), 0)


if len(sys.argv) > 1:
    b = int(sys.argv[1]); r = book(b, True)
    print('책 %d: 가장 잘 맞는 밀림 %s (%.0f%%) · 제자리 %.0f%%' % (b, r[0], 100*r[1], 100*r[2]))
else:
    bad = []
    for b in range(66):
        r = book(b)
        if not r: continue
        if r[0] != (0,0): bad.append((b, r[0], r[1], r[2]))
    if not bad:
        print('66권 모두 제자리입니다.')
    else:
        print('어긋난 책 %d권:' % len(bad))
        for b, o, s1, s0 in bad:
            print('  책 %-2d  밀림 %-8s 맞음 %.0f%%  (제자리였다면 %.0f%%)' % (b, o, 100*s1, 100*s0))
