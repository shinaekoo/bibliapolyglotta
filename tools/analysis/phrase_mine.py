# -*- coding: utf-8 -*-
"""fix_phrases.py 에 넣을 만한 관용구 후보를 자료에서 캔다.

영어 두 낱말짜리 관용구마다, 그 자리에 실제로 걸려 있는 한국어 낱말들의
줄기를 모아 한 줄기가 얼마나 몰려 있는지 본다. 몰림이 높을수록 뜻이 좁고,
그런데도 안 걸린 자리가 많으면 이을 값어치가 있다.

  python3 tools/analysis/phrase_mine.py [최소몰림 0.55]
"""
import json, io, os, sys, unicodedata, collections

D = 'web/data/'; TX = 'text/'
MIN_HIT = float(sys.argv[1]) if len(sys.argv) > 1 else 0.55
PARTICLE = {'off', 'out', 'up', 'down', 'away', 'forth', 'again', 'back',
            'asunder', 'through', 'under', 'over', 'together', 'about'}
SKIPV = {'is', 'was', 'be', 'are', 'were', 'am', 'been', 'shall', 'will',
         'may', 'can', 'do', 'did', 'doth', 'hath', 'have', 'had', 'let',
         'and', 'the', 'of', 'to', 'in', 'that', 'it', 'he', 'they', 'them',
         'him', 'her', 'you', 'ye', 'thou', 'thee', 'his', 'their', 'not',
         'for', 'with', 'all', 'from', 'which', 'as', 'but', 'by', 'on',
         'there', 'then', 'when', 'so', 'at', 'into', 'this', 'these'}


def toks(s):
    out, cur = [], []
    s = s or ''
    for i, ch in enumerate(s):
        if unicodedata.category(ch)[0] in ('L', 'M'): cur.append(ch)
        elif (ch == '–' and cur and i + 1 < len(s)
              and unicodedata.category(s[i + 1])[0] in ('L', 'M')): cur.append(ch)
        elif cur: out.append(''.join(cur)); cur = []
    if cur: out.append(''.join(cur))
    return out


def T(l, b):
    p = '%s%s%02d.json' % (TX, l, b)
    return json.load(io.open(p, encoding='utf-8')) if os.path.exists(p) else None


def main():
    seen = collections.defaultdict(lambda: {'n': 0, 'ko': collections.Counter(),
                                            'blank': 0})
    for b in range(66):
        ap = '%sal%02d.json' % (D, b)
        if not os.path.exists(ap): continue
        A = json.load(io.open(ap, encoding='utf-8'))
        ko, en = T('ko', b), T('en', b)
        if not ko or not en: continue
        V = A['v']
        for c in range(len(V)):
            for v in range(len(V[c] or [])):
                cell = V[c][v]
                if not cell or 'ko' not in cell: continue
                try: kw, ew = toks(ko[c][v]), toks(en[c][v])
                except Exception: continue
                low = [w.lower() for w in ew]
                pr = cell['ko']
                rev = collections.defaultdict(set)
                for i in range(0, len(pr) - 1, 2): rev[pr[i + 1]].add(pr[i])
                for i in range(len(low) - 1):
                    a, z = low[i], low[i + 1]
                    if z not in PARTICLE or a in SKIPV or len(a) < 3: continue
                    key = a + ' ' + z
                    e = seen[key]; e['n'] += 1
                    held = rev.get(i, set()) | rev.get(i + 1, set())
                    if not held: e['blank'] += 1
                    for k in held:
                        if k < len(kw): e['ko'][kw[k][:2]] += 1
    rows = []
    for key, e in seen.items():
        if e['n'] < 15 or not e['ko']: continue
        stem, hit = e['ko'].most_common(1)[0]
        share = hit / e['n']
        if share < MIN_HIT: continue
        rows.append((e['n'] - hit, key, e['n'], stem, share, e['blank']))
    rows.sort(reverse=True)
    print('%-18s %5s %7s %7s %7s' % ('관용구', '나옴', '줄기', '몰림', '빈 자리'))
    for gain, key, n, stem, share, blank in rows[:28]:
        print('%-18s %5d   %-5s %5.0f%%  %5d' % (key, n, stem, 100 * share, blank))


main()
