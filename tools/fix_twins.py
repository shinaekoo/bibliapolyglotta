# -*- coding: utf-8 -*-
"""한 절에 되풀이되는 영어 낱말의 한국어 연결을 '주변 낱말'로 제자리에 나눠 준다.

  python3 tools/fix_twins.py [--dry] [--books 0,1,18] [--show 42:8:38]

왜 필요한가
-----------
자동 정렬은 같은 영어 낱말이 한 절에 두 번 넘게 나오면 한국어 짝을 첫 자리에 몰아
놓는다. 요 8:38 에서는 첫 Father 에 '아버지에게서'와 '아비에게서'가 함께 붙고 둘째
father 는 비어서, '내 아버지'를 누르면 '너희 아비'까지 켜졌다. 롬 14:3 의 eateth 네
번, 전 3:6 의 time 네 번도 같은 꼴이다 (ChatGPT 검토, 2026-12-02).

fix_repeats.py 는 한국어 겉모습이 똑같고 개수가 맞을 때만 순서대로 채운다. 그런데
순서만 믿으면 틀리는 곳이 있다 — 출 19:23 은 영어에서 'mount Sinai' 가 앞에, 한국어
에서는 '시내 산에 오르지' 가 절 끝에 온다. 그래서 이 도구는 **주변 낱말**을 근거로 한다.

  각 영어 출현 e 와 한국어 후보 k 의 점수 =
      주변 근거  e 의 앞뒤 3낱말과 k 의 바로 앞뒤 낱말 사이에 이미 있는 연결 (가까울수록 무겁게)
    + 낱말 근거  성경 전체에서 그 영어 낱말이 k 의 첫 음절에 걸린 비율
    + 자리 근거  절 안에서의 상대 위치가 비슷한 정도 (약하게 — 동점일 때만 갈리게)

  후보는 그 영어 낱말에 이미 걸려 있던 한국어 낱말과, 아무 데도 안 걸린 한국어 낱말 중
  첫 음절이 그 영어 낱말과 자주 짝을 이루는 것 (출 26:25 의 '받침이')이다.
  점수 합이 가장 큰 배정을 고르고, 지금 연결과 다를 때만 바꾼다.

손댈 절
  - 그 낱말의 한 출현은 비었는데 다른 출현에 한국어가 둘 넘게 몰려 있거나,
  - 두 출현이 같은 한국어 낱말을 함께 쥐고 있는 곳 (히 8:8 의 house).
  fix_links.py 에 손으로 적은 절은 건드리지 않는다. 기능어(the, of …)는 다루지 않는다.

fix_repeats.py 다음, 맨 끝에 돌린다. al*.json 의 v 는 0 부터 센다.
"""
import json, os, sys, re, itertools
from collections import defaultdict, Counter

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, '..')
D = os.path.join(R, 'web', 'data')
TX = os.path.join(R, 'text')
sys.path.insert(0, HERE)
from wordrule import toks   # 낱말 끊기는 한 곳에서만 정한다
from fix_repeats import STOP

DRY = '--dry' in sys.argv
ARG = {a: sys.argv[i + 1] for i, a in enumerate(sys.argv[:-1]) if a in ('--books', '--show')}
BOOKS = [int(x) for x in ARG['--books'].split(',')] if '--books' in ARG else list(range(66))
SHOW = set(ARG.get('--show', '').split(',')) - {''}
L = 'ko'
WE, WK = 3, 1          # 주변으로 볼 영어·한국어 낱말 수 — 한국어는 바로 앞뒤만 (잃을 때가 · 지킬 때가)


def hand_fixed():
    """fix_links.py 에 손으로 적은 (책, 장, 절, 영어 낱말). 사람이 본 낱말은 건드리지 않는다."""
    s = open(os.path.join(HERE, 'fix_links.py'), encoding='utf-8').read()
    return {(int(m.group(1)), int(m.group(2)), int(m.group(3)), m.group(4).split('#')[0].lower()) for m in
            re.finditer(r"ref=\((\d+),\s*(\d+),\s*(\d+)\),\s*lang='ko',\s*en='([^']+)'", s)}


def syl(k):
    return k[:1]


def load(b):
    al = json.load(open(os.path.join(D, f'al{b:02d}.json'), encoding='utf-8'))
    en = json.load(open(os.path.join(TX, f'en{b:02d}.json'), encoding='utf-8'))
    ko = json.load(open(os.path.join(TX, f'ko{b:02d}.json'), encoding='utf-8'))
    return al, en, ko


# ---- 성경 전체에서 '영어 낱말 → 한국어 첫 음절' 짝 횟수 ----
LEX, ENC = defaultdict(Counter), Counter()
for b in range(66):
    al, en, ko = load(b)
    for ci, ch in enumerate(al['v']):
        for vi, rec in enumerate(ch):
            try:
                E, K = toks(en[ci][vi]), toks(ko[ci][vi])
            except IndexError:
                continue
            q = (rec or {}).get(L) or []
            for j in range(0, len(q) - 1, 2):
                if q[j] < len(K) and q[j + 1] < len(E):
                    w = E[q[j + 1]].lower(); LEX[w][syl(K[q[j]])] += 1; ENC[w] += 1


def lex(w, k):
    return LEX[w][syl(k)] / ENC[w] if ENC[w] else 0.0


def solve(occ, cand, score, keep):
    """출현마다 후보를 하나씩 주는, 점수 합이 가장 큰 배정.
    후보가 출현보다 많으면 남는 후보는 keep(j) 가 참일 때만 가장 맞는 출현에 더 붙이고,
    아니면 이 낱말과의 연결을 뗀다."""
    n, m = len(occ), len(cand)
    best, arg = None, None
    if m <= n:
        # 후보마다 서로 다른 출현 하나
        if n > 8: return None
        for perm in itertools.permutations(range(n), m):
            s = sum(score[perm[j]][j] for j in range(m))
            if best is None or s > best: best, arg = s, {j: perm[j] for j in range(m)}
    else:
        # 출현마다 서로 다른 후보 하나, 남는 후보는 가장 맞는 출현으로
        if m > 8: return None
        for perm in itertools.permutations(range(m), n):
            got = {perm[i]: i for i in range(n)}
            s = sum(score[i][perm[i]] for i in range(n))
            for j in range(m):
                if j not in got:
                    i = max(range(n), key=lambda i: score[i][j])
                    if keep(i, j): got[j] = i   # 남는 후보는 점수에 넣지 않는다 — 넣으면 후보를 많이 쓰는 배정이 이긴다
            if best is None or s > best: best, arg = s, got
    return arg


def fix_verse(E, K, q, tag, skipw=()):
    """q(짝 목록)를 고쳐 돌려준다. 바뀐 게 없으면 None."""
    by_e, by_k = defaultdict(set), defaultdict(set)
    for j in range(0, len(q) - 1, 2):
        if q[j] < len(K) and q[j + 1] < len(E):
            by_e[q[j + 1]].add(q[j]); by_k[q[j]].add(q[j + 1])
    grp = defaultdict(list)
    for i, w in enumerate(E):
        grp[w.lower()].append(i)
    pairs = {(q[j], q[j + 1]) for j in range(0, len(q) - 1, 2)}
    changed = False
    for w, occ in grp.items():
        if len(occ) < 2 or w in STOP or len(w) < 2 or w in skipw: continue
        linked = set().union(*(by_e[e] for e in occ))
        empty = [e for e in occ if not by_e[e]]
        # 안 걸린 한국어 중 첫 음절이 이 낱말과 자주 짝짓는 것 (출 26:25 의 '받침이')
        spare = {k for k in range(len(K)) if not by_k[k] and lex(w, K[k]) >= 0.15}
        lump = any(len(by_e[e]) >= 2 for e in occ) and empty
        share = any(by_e[a] & by_e[b] for a, b in itertools.combinations(occ, 2))
        if not linked or not (lump or share or (empty and spare)): continue
        cand = sorted(linked | spare)
        # 한국어 하나를 여러 출현이 나눠 쥔 곳에서 후보가 출현보다 적으면 어느 쪽인지 가를
        # 근거가 모자라다 (히 8:8 의 saith — '일렀으되'와 '가라사대'). 그대로 둔다.
        if share and not lump and len(cand) < len(occ): continue
        others = set(occ)
        def ctx(e, k):
            s = 0.0
            for k2 in range(max(0, k - WK), min(len(K), k + WK + 1)):
                if k2 == k or k2 in cand: continue
                for e2 in by_k[k2]:
                    d = abs(e2 - e)
                    # 기능어(the, that, not …)의 연결은 근거로 치지 않는다 — 어디에나 있어 아무 자리나 끌어당긴다
                    if 0 < d <= WE and e2 not in others and E[e2].lower() not in STOP: s += 1.0 / d
            return s
        # 이미 걸려 있던 후보에는 작은 덤을 준다 (정렬기가 본 근거를 아주 버리지는 않는다)
        score = [[ctx(e, k) + 0.5 * lex(w, K[k]) + 0.3 * (1 - abs(e / len(E) - k / len(K)))
                  + (0.2 if k in linked else 0) for k in cand] for e in occ]
        # 남는 후보: 원래 걸려 있었고 주변 근거가 있을 때만 붙여 둔다
        arg = solve(occ, cand, score, lambda i, j: cand[j] in linked and ctx(occ[i], cand[j]) > 0)
        if arg is None: continue
        new = {(cand[j], occ[i]) for j, i in arg.items()}
        old = {(k, e) for (k, e) in pairs if e in others and k in cand}
        if new == old: continue
        if tag:
            print(f'  {tag} {w}: ' + ', '.join(f'{E[e]}#{occ.index(e)+1}→{K[k]}{k}' for k, e in sorted(old, key=lambda x: x[1]))
                  + '  ⇒  ' + ', '.join(f'{E[e]}#{occ.index(e)+1}→{K[k]}{k}' for k, e in sorted(new, key=lambda x: x[1])))
        pairs = (pairs - old) | new
        by_e, by_k = defaultdict(set), defaultdict(set)
        for k, e in pairs:
            by_e[e].add(k); by_k[k].add(e)
        changed = True
    if not changed: return None
    return [n for p in sorted(pairs, key=lambda x: (x[0], x[1])) for n in p]


def main():
    skip = hand_fixed()
    BK = '창세기 출애굽기 레위기 민수기 신명기 여호수아 사사기 룻기 사무엘상 사무엘하 열왕기상 열왕기하 역대상 역대하 에스라 느헤미야 에스더 욥기 시편 잠언 전도서 아가 이사야 예레미야 예레미야애가 에스겔 다니엘 호세아 요엘 아모스 오바댜 요나 미가 나훔 하박국 스바냐 학개 스가랴 말라기 마태복음 마가복음 누가복음 요한복음 사도행전 로마서 고린도전서 고린도후서 갈라디아서 에베소서 빌립보서 골로새서 데살로니가전서 데살로니가후서 디모데전서 디모데후서 디도서 빌레몬서 히브리서 야고보서 베드로전서 베드로후서 요한일서 요한이서 요한삼서 유다서 요한계시록'.split()
    tot = Counter()
    for b in BOOKS:
        al, en, ko = load(b)
        n = 0
        for ci, ch in enumerate(al['v']):
            for vi, rec in enumerate(ch):
                if not rec or not rec.get(L): continue
                skipw = {w for (b2, c2, v2, w) in skip if (b2, c2, v2) == (b, ci + 1, vi + 1)}
                try:
                    E, K = toks(en[ci][vi]), toks(ko[ci][vi])
                except IndexError:
                    continue
                key = f'{b}:{ci + 1}:{vi + 1}'
                tag = f'{BK[b]} {ci + 1}:{vi + 1}' if (key in SHOW or '*' in SHOW) else None
                new = fix_verse(E, K, rec[L], tag, skipw)
                if new is not None:
                    rec[L] = new; n += 1
        tot[BK[b]] = n
        if n and not DRY:
            json.dump(al, open(os.path.join(D, f'al{b:02d}.json'), 'w', encoding='utf-8'),
                      ensure_ascii=False, separators=(',', ':'))
    print(f'고친 절 {sum(tot.values()):,}' + (' (--dry: 쓰지 않음)' if DRY else ''))
    for k, v in tot.most_common(10):
        if v: print(f'  {k} {v}')


if __name__ == '__main__':
    main()
