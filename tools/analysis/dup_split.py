# -*- coding: utf-8 -*-
"""같은 영어 낱말이 한 절에 여러 번 나오는데 한쪽만 걸린 데를 센다.

창세기 1:11 의 fruit 처럼, 한 절에 두 번 나온 낱말의 한 벌만 한국어를 쥐고
다른 벌은 비어 있는 자리를 찾는다. 고치지는 않는다 — 세기만 한다.

안전하다고 보는 기준은 fix_pairs·fix_namepairs 와 같다:
**영어 쪽 나온 횟수와 한국어 쪽 걸린 낱말 수가 정확히 같을 때만.**
그때는 한 벌에 하나씩 차례로 나눠 주면 되므로 지어낼 것이 없다.

  python3 tools/analysis/dup_split.py [--list 40]
"""
import json, io, os, sys, unicodedata, collections

D = 'web/data/'; TX = 'text/'
STOP = {'the','a','an','of','and','to','in','that','he','shall','unto','for','is',
 'was','be','it','with','his','her','they','not','him','them','which','their','all',
 'my','thy','me','thou','ye','i','as','but','from','were','when','are','on','out',
 'up','by','there','then','you','so','into','at','have','had','hath','this','these',
 'those','will','shalt','did','do','doth','also','if','or','no','nor','what','who',
 'thee','your','we','our','us','ourselves','yourselves','himself'}


def shared(ws):
    """한국어 낱말들이 함께 가진 앞 글자 수. 한글은 한 글자가 한 형태소라
    한 글자만 같아도 대개 같은 낱말이다 (땅과/땅에, 낳은/낳았으며).
    다만 이름은 예외다 — 벧엘/벧아웬 은 한 글자가 같아도 다른 곳이다."""
    n = min(len(w) for w in ws); k = 0
    while k < n and len({w[k] for w in ws}) == 1: k += 1
    return k
WANT = int(sys.argv[sys.argv.index('--list') + 1]) if '--list' in sys.argv else 0


def toks(s):
    out, cur = [], []
    for ch in s or '':
        if unicodedata.category(ch)[0] in ('L', 'M'): cur.append(ch)
        elif cur: out.append(''.join(cur)); cur = []
    if cur: out.append(''.join(cur))
    return out


def load(l, b):
    p = '%s%s%02d.json' % (TX, l, b)
    return json.load(io.open(p, encoding='utf-8')) if os.path.exists(p) else None


def main():
    kinds = collections.Counter()
    verses = set(); safe_rows = []; words = collections.Counter()
    for b in range(66):
        ap = '%sal%02d.json' % (D, b)
        if not os.path.exists(ap): continue
        A = json.load(io.open(ap, encoding='utf-8'))
        ko, en = load('ko', b), load('en', b)
        if not ko or not en: continue
        V = A['v']
        for c in range(len(V)):
            for v in range(len(V[c] or [])):
                cell = V[c][v]
                if not cell or 'ko' not in cell: continue
                try: kw, ew = toks(ko[c][v]), toks(en[c][v])
                except Exception: continue
                pr = cell['ko']
                e2k = collections.defaultdict(set)
                for i in range(0, len(pr) - 1, 2): e2k[pr[i + 1]].add(pr[i])
                pos = collections.defaultdict(list)
                for i, w in enumerate(ew):
                    if w.lower() not in STOP: pos[w.lower()].append(i)
                for w, occ in pos.items():
                    if len(occ) < 2: continue
                    empty = [e for e in occ if not e2k[e]]
                    if not empty: continue           # 다 걸려 있으면 볼 일 없다
                    K = set()
                    for e in occ: K |= e2k[e]
                    if not K:
                        kinds['한 벌도 안 걸림 — 단서 없음'] += 1; continue
                    if len(K) < len(occ):
                        kinds['한국어가 모자람 — 합쳐 옮긴 것'] += 1; continue
                    if len(K) > len(occ):
                        kinds['한국어가 더 많음'] += 1; continue
                    ws2 = [kw[k] for k in sorted(K) if k < len(kw)]
                    if len(ws2) != len(occ):
                        kinds['한국어 자리가 깨짐'] += 1; continue
                    p = shared(ws2)
                    kinds['개수가 딱 맞음 — 나눠 줄 수 있음'] += 1
                    if len(set(ws2)) == 1: kinds['  └ 한국어가 똑같음'] += 1
                    elif p >= 2: kinds['  └ 앞 두 글자 이상 같음'] += 1
                    elif p == 1: kinds['  └ 앞 한 글자만 같음'] += 1
                    else: kinds['  └ 줄기가 다름 — 뒤집힐 수 있음'] += 1
                    verses.add((b, c, v)); words[w] += 1
                    if len(safe_rows) < 4000:
                        held = {e: sorted(e2k[e]) for e in occ if e2k[e]}
                        safe_rows.append((b, c + 1, v + 1, w, len(occ),
                                          [kw[k] for k in sorted(K) if k < len(kw)]))
    tot = sum(kinds.values())
    print('한 절에 같은 영어 낱말이 여러 번 나오면서 한 벌 이상이 빈 자리: %d곳\n' % tot)
    for k, n in kinds.most_common():
        print('  %-28s %6d  (%.0f%%)' % (k, n, 100.0 * n / max(1, tot)))
    safe = kinds['개수가 딱 맞음 — 나눠 줄 수 있음']
    print('\n→ 개수가 딱 맞아 안전하게 나눠 줄 수 있는 곳: %d곳 (절 %d개)' % (safe, len(verses)))
    print('   가장 잦은 낱말: ' + ', '.join('%s %d' % (w, n) for w, n in words.most_common(10)))
    if WANT:
        print('\n보기:')
        for r in safe_rows[:WANT]:
            print('  책%-2d %3d:%-3d %-12s ×%d   한국어: %s'
                  % (r[0], r[1], r[2], r[3], r[4], ' / '.join(r[5])))


main()
