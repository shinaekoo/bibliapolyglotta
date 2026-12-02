# -*- coding: utf-8 -*-
"""원어 낱말에 흘러든 엉뚱한 관사를 뗀다.

  python3 tools/fix_or_articles.py [--dry]
  build 순서: align_original.py 다음, fix_articles.py 앞

창세기 1:1 의 'ha./sha.Ma.yim'(하늘)이 'In **the** beginning' 의 the 까지
쥐고 있었다. 그 탓에 한국어 '태초에' 를 누르면 — 태초에는 그 the 를 쥔다 —
히브리어 낱말이 둘 켜졌다.

**가장 안전한 것만 뗀다.** 한 원어 낱말이 관사를 **둘 이상** 쥐고 있을 때,
자기 짝 바로 옆에 있는 관사만 남기고 멀리 떨어진 것을 뗀다. 관사를 하나만
쥔 경우(15842곳)는 'the great lights' 처럼 사이에 낱말이 끼어 떨어져 보일
수 있으므로 건드리지 않는다.
"""
import sys, io, os, json, collections

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from wordrule import toks

D = os.path.join(HERE, '..', 'web', 'data') + '/'
TX = os.path.join(HERE, '..', 'text') + '/'
ART = {'the', 'a', 'an'}
DRY = '--dry' in sys.argv


def main():
    cut = 0
    words = 0
    for b in range(66):
        f = '%sal%02d.json' % (D, b)
        p = '%sen%02d.json' % (TX, b)
        if not (os.path.exists(f) and os.path.exists(p)):
            continue
        al = json.load(io.open(f, encoding='utf-8'))
        en = json.load(io.open(p, encoding='utf-8'))
        touched = False
        V = al['v']
        for c in range(len(V)):
            for v in range(len(V[c] or [])):
                rec = V[c][v]
                if not rec or 'or' not in rec:
                    continue
                try:
                    ew = toks(en[c][v])
                except Exception:
                    continue
                pr = rec['or']
                o2e = collections.defaultdict(set)
                for i in range(0, len(pr) - 1, 2):
                    o2e[pr[i]].add(pr[i + 1])
                drop = set()
                for o, es in o2e.items():
                    arts = {e for e in es if e < len(ew) and ew[e].lower() in ART}
                    if len(arts) < 2 or not (es - arts):
                        continue
                    far = {e for e in arts
                           if not any(abs(x - e) == 1 for x in es - {e})}
                    if not far or far == arts:      # 다 멀면 손대지 않는다
                        continue
                    for e in far:
                        drop.add((o, e))
                    words += 1
                if not drop:
                    continue
                keep = [(x, y) for x, y in zip(pr[0::2], pr[1::2])
                        if (x, y) not in drop]
                cut += len(pr) // 2 - len(keep)
                rec['or'] = [n for q in keep for n in q]
                touched = True
        if touched and not DRY:
            json.dump(al, io.open(f, 'w', encoding='utf-8'),
                      ensure_ascii=False, separators=(',', ':'))
    print('흘러든 관사 %d개를 뗐다 (원어 낱말 %d개에서)%s'
          % (cut, words, ' — 세기만 함' if DRY else ''))


main()
