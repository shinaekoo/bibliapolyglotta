# -*- coding: utf-8 -*-
"""원어 팝업의 '이 단어가 쓰인 곳' 을 묶는 자료 — web/data/oxg.json

왜 필요한가
  원어 사전(ox*.json)의 cc 는 쓰인 곳을 최대 240곳만 표본으로 담고, 앱은 처음에 40개,
  펼치면 240개까지 칩을 늘어놓았다. 그런데 본문에서 아무 원어 낱말이나 누르면 그 낱말이
  300절 넘게 쓰인 낱말일 확률이 54% 다 (관사 ὁ 7,053절, 여호와 5,519절). 칩 40개는 의미가
  없고, 240곳이 넘는 249개 낱말은 나머지 절에 아예 닿을 수 없었다.

어떻게 묶나 (2026-12-03 정함)
  d  떼기 — 관사, 그리고·그러나·또는 류 접속사. '쓰인 곳' 칸을 아예 두지 않는다.
  s  통계만 — 30회 이상 쓰인 나머지 문법 낱말(전치사·대명사·부정어·관계사·다른 접속사),
     그리고 특징을 찾을 수 없는 낱말(כֹּל 모든, הָיָה 되다 — 어느 책에나 책 크기만큼 나온다).
     "성경에 N회 · B권 C장" 한 줄만.
  g  묶기 — 30회 이상 쓰이고 특징이 있는 낱말.
       주요 장: 그 낱말 전체의 10% 이상이면서 3절 이상 몰린 장 (민 33 '진 치다' 42절,
                레 13 '피부', 겔 40 '규빗'). 몰린 낱말은 거의 모두 한 주제를 다룬 단락이다.
       특징 책: 주요 장 밖에서 3절 이상이고, 책 길이에 견주어 두 배 이상 몰린 책
                (특징도 = 그 책 안의 비율 / 그 책이 그 성경(구약 또는 신약)에서 차지하는 비율.
                히브리어는 구약, 헬라어는 신약 길이로 나눈다 — 성경 전체로 나누면 신약 책이 모두
                몰린 책으로 잡힌다). 많은 순.
       다른 책: 많은 순. 앱은 책을 16권까지 그대로 보이고 그 다음부터 '그 밖의 책' 으로 접는다.
       한 책에 3회 이하인 책은 [책, 절 수, [[장, 절, 낱말 자리], …]] 로 절 목록을 함께 넣어,
       앱이 책 칩 대신 절 칩으로 바로 보인다.
  30회 미만은 여기 넣지 않는다 — 앱이 지금처럼 cc 의 절 칩을 다 보여 준다 (문법 낱말도).

책이나 장 칩을 눌렀을 때의 절 목록은 앱이 그 책의 정렬 파일(al*.json)에서 찾는다.
그래서 이 파일에는 장·책별 절 수만 둔다.

  python3 tools/build_cc_groups.py
"""
import collections, io, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, '..', 'web', 'data')

OMIN = 30          # 전체 30회 미만은 묶지 않고 절 칩 전부 (2026-12-03 바꿈 — 처음엔 '30절 이하')
SMALL = 3          # 한 책에 3회 이하면 책 칩 대신 그 절들을 바로 풀어 보인다 — 절 목록을 함께 넣는다
MAIN = 0.10        # 주요 장: 전체의 10% 이상
MAIN_MIN = 3       #          그리고 3절 이상
LIFT = 2.0         # 특징 책: 책 길이에 견주어 두 배 이상
BOOK_MIN = 3       #          그리고 3절 이상

# 떼는 낱말 — 관사와 '그리고·그러나·또는' 류 접속사
DROP = {
    'G3588',                                   # ὁ 관사
    'G2532', 'G1161', 'G0235', 'G5037',        # καί, δέ, ἀλλά, τε
    'G2228', 'G3761', 'G3366', 'G3777', 'G3383',  # ἤ, οὐδέ, μηδέ, οὔτε, μήτε
    'G4133', 'G3305',                          # πλήν, μέντοι
    'H0176A', 'H0176',                         # אוֹ 또는
}


def stem_pos(m):
    """형태 표지에서 본 낱말의 품사. 히브리어는 접두어(C·R·Rd·Td·Ti)를 건너뛰고 첫 조각,
    접미어(S…)는 뒤에 붙으니 보지 않는다 — 접미어를 보면 נָסָה(시험하다) 같은 동사가
    대명사로 잘못 잡힌다."""
    if m.startswith('H'):
        segs = [x for x in m[1:].split('/') if x]
        return next((x for x in segs if x not in ('C', 'R', 'Rd', 'Td', 'Ti')), segs[-1] if segs else '')
    return m.split('-')[0]


def is_func(k, pos):
    top = pos.most_common(1)[0][0] if pos else ''
    if k[0] == 'H':
        return top[:1] in ('R', 'C', 'T', 'P', 'S')   # 전치사·접속사·불변화사·대명사·접미대명사
    return top[:1] in ('T', 'P', 'R', 'D') or top.startswith(('CON', 'PRE', 'PRT'))


def main():
    occ = collections.Counter()                        # 낱말 → 나온 횟수
    pos = collections.defaultdict(collections.Counter)
    chap = collections.defaultdict(collections.Counter)  # 낱말 → (책, 장) → 절 수
    refs = collections.defaultdict(lambda: collections.defaultdict(list))   # 낱말 → 책 → [(장, 절, 낱말 자리)]
    book_v = collections.Counter()                     # 책 → 절 수 (특징도의 분모)
    for b in range(66):
        A = json.load(io.open(os.path.join(D, 'al%02d.json' % b), encoding='utf-8'))
        for c, ch in enumerate(A['ow']):
            for v, s in enumerate(ch or []):
                if not s: continue
                book_v[b] += 1
                seen = set()
                for i, t in enumerate(s.split()):
                    p = t.split('|')
                    k = p[0]
                    if not k or k[0] not in 'HG': continue
                    occ[k] += 1
                    pos[k][stem_pos(p[1] if len(p) > 1 else '')[:4]] += 1
                    if k not in seen:
                        refs[k][b].append((c + 1, v + 1, i))   # 절마다 처음 쓰인 자리 하나
                    seen.add(k)
                for k in seen:
                    chap[k][(b, c + 1)] += 1             # 장은 1 부터 — 앱의 S.c 와 같게
    ot = sum(n for b, n in book_v.items() if b < 39)
    nt = sum(n for b, n in book_v.items() if b >= 39)
    out = {}
    st = collections.Counter()
    for k in occ:
        V = sum(chap[k].values()); C = len(chap[k]); B = len({b for b, _ in chap[k]})
        if k in DROP:
            out[k] = ['d']; st['d'] += 1; continue
        if occ[k] < OMIN:
            st['30회 미만'] += 1; continue
        if is_func(k, pos[k]):
            out[k] = ['s', occ[k], V, B, C]; st['s 문법'] += 1; continue
        mains = sorted([(b, c, n) for (b, c), n in chap[k].items() if n >= max(MAIN_MIN, MAIN * V)],
                       key=lambda x: (-x[2], x[0], x[1]))
        ms = {(b, c) for b, c, _ in mains}
        bk = collections.Counter()
        for (b, c), n in chap[k].items():
            if (b, c) not in ms: bk[b] += n
        T = ot if k[0] == 'H' else nt
        feats = [b for b in bk if bk[b] >= BOOK_MIN and (bk[b] / V) / (book_v[b] / T) >= LIFT]
        if not mains and not feats:
            out[k] = ['s', occ[k], V, B, C]; st['s 특징 없음'] += 1; continue
        feats.sort(key=lambda b: (-bk[b], b))
        rest = sorted((b for b in bk if b not in feats), key=lambda b: (-bk[b], b))
        def item(b):   # 3회 이하인 책은 절 목록을 함께 (주요 장의 절은 빼고)
            if bk[b] > SMALL: return [b, bk[b]]
            return [b, bk[b], [list(r) for r in refs[k][b] if (b, r[0]) not in ms][:SMALL]]
        out[k] = ['g', occ[k], V, B, C,
                  [[b, c, n] for b, c, n in mains],
                  [item(b) for b in feats],
                  [item(b) for b in rest]]
        st['g 묶기'] += 1
    f = os.path.join(D, 'oxg.json')
    json.dump(out, io.open(f, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('oxg.json %d KB — %s' % (os.path.getsize(f) // 1024,
          ' · '.join('%s %d' % kv for kv in sorted(st.items()))), file=sys.stderr)


if __name__ == '__main__':
    main()
