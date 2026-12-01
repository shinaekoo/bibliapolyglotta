# -*- coding: utf-8 -*-
"""관사에만 걸린 한국어 낱말을 센다.

'열매 ↔ the' 처럼 한국어가 관사에는 걸렸는데 정작 명사(fruit)에는
안 걸린 경우를 찾아 얼마나 되는지, 왜 그런지 본다. 고치지는 않는다.

  python3 tools/analysis/art_only.py [ko]
"""
import json, io, os, sys, unicodedata, collections

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.normpath(os.path.join(HERE, '..', '..', 'web', 'data')) + '/'
TX = os.path.normpath(os.path.join(HERE, '..', '..', 'text')) + '/'
ART = {'the', 'a', 'an'}
LANG = (sys.argv[1] if len(sys.argv) > 1 else 'ko')


def toks(s):
    out, cur = [], []
    for i, ch in enumerate(s or ''):
        if unicodedata.category(ch)[0] in ('L', 'M'):
            cur.append(ch)
        elif (ch == '–' and cur and i + 1 < len(s)
              and unicodedata.category(s[i + 1])[0] in ('L', 'M')):
            cur.append(ch)
        elif cur:
            out.append(''.join(cur)); cur = []
    if cur: out.append(''.join(cur))
    return out


def load(lang, b):
    p = '%s%s%02d.json' % (TX, lang, b)
    return json.load(io.open(p, encoding='utf-8')) if os.path.exists(p) else None


def main():
    tot_ko = art_only = both = 0
    noun_state = collections.Counter()
    samples = []
    for b in range(66):
        al = '%sal%02d.json' % (D, b)
        if not os.path.exists(al): continue
        A = json.load(io.open(al, encoding='utf-8'))
        ko, en = load(LANG, b), load('en', b)
        if not ko or not en: continue
        V = A['v']
        for c in range(len(V)):
            for v in range(len(V[c] or [])):
                cell = V[c][v]
                if not cell or LANG not in cell: continue
                try:
                    kw, ew = toks(ko[c][v]), toks(en[c][v])
                except Exception:
                    continue
                pr = cell[LANG]
                # 한국어 낱말 → 걸린 영어 낱말들
                m = collections.defaultdict(set)
                # 영어 낱말 → 걸린 한국어 낱말들
                rev = collections.defaultdict(set)
                for i in range(0, len(pr) - 1, 2):
                    m[pr[i]].add(pr[i + 1]); rev[pr[i + 1]].add(pr[i])
                for ki, es in m.items():
                    if ki >= len(kw): continue
                    tot_ko += 1
                    ws = {ew[e].lower() for e in es if e < len(ew)}
                    if not ws or not ws <= ART: 
                        if ws & ART: both += 1
                        continue
                    art_only += 1
                    # 그 관사 바로 뒤 낱말은 어떻게 돼 있나?
                    ai = max(es)
                    ni = ai + 1
                    if ni >= len(ew):
                        noun_state['뒤에 낱말 없음'] += 1; continue
                    if ni not in rev:
                        noun_state['명사가 아무 데도 안 걸림'] += 1
                        tag = '명사 미연결'
                    elif ki in rev[ni]:
                        noun_state['같은 한국어에 걸림(정상)'] += 1; continue
                    else:
                        noun_state['명사는 다른 한국어에 걸림'] += 1
                        tag = '명사→다른 낱말'
                    if len(samples) < 14:
                        samples.append('%d %d:%d  %s ↔ %s   (뒤 낱말 %s, %s)'
                                       % (b, c + 1, v + 1, kw[ki], '/'.join(sorted(ws)), ew[ni], tag))
    print('%s 낱말 연결 %d개 중' % (LANG, tot_ko))
    print('  관사에만 걸린 것        %d개  (%.2f%%)' % (art_only, 100.0 * art_only / max(1, tot_ko)))
    print('  관사 + 다른 낱말        %d개' % both)
    print('\n관사에만 걸린 것을 뜯어보면:')
    for k, n in noun_state.most_common():
        print('  %-26s %5d개  (%.0f%%)' % (k, n, 100.0 * n / max(1, art_only)))
    print('\n보기:')
    for s in samples: print('  ' + s)


main()
