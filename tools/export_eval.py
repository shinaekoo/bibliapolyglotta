# -*- coding: utf-8 -*-
"""낱말 연결(영어 KJV ↔ 한국어 개역한글)의 정확도를 다른 AI·사람이 평가할 수 있도록
읽기 쉬운 마크다운으로 내보낸다.

  python3 tools/export_eval.py            → eval/ 아래에 파일을 만든다

- eval/passages.md : 잘 알려진 본문 몇 곳 (창 1, 시 23, 사 53, 마 5:1-12, 요 1:1-18 …)
- eval/random.md   : 성경 전체에서 고정 시드로 무작위로 뽑은 절 (편향 없는 표본)

al*.json 의 절 번호와 낱말 번호는 0 부터 센다. 화면에 보일 때만 1 을 더한다.
"""
import json, io, os, random, collections, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, '..')
D = os.path.join(R, 'web', 'data') + '/'
TX = os.path.join(R, 'text') + '/'
OUT = os.path.join(R, 'eval')
BK = ['창세기','출애굽기','레위기','민수기','신명기','여호수아','사사기','룻기','사무엘상','사무엘하',
      '열왕기상','열왕기하','역대상','역대하','에스라','느헤미야','에스더','욥기','시편','잠언','전도서',
      '아가','이사야','예레미야','예레미야애가','에스겔','다니엘','호세아','요엘','아모스','오바댜','요나',
      '미가','나훔','하박국','스바냐','학개','스가랴','말라기','마태복음','마가복음','누가복음','요한복음',
      '사도행전','로마서','고린도전서','고린도후서','갈라디아서','에베소서','빌립보서','골로새서',
      '데살로니가전서','데살로니가후서','디모데전서','디모데후서','디도서','빌레몬서','히브리서','야고보서',
      '베드로전서','베드로후서','요한일서','요한이서','요한삼서','유다서','요한계시록']


def toks(s):
    # 앱·다른 도구와 같은 낱말 나누기 (csv_links.py 와 같다)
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


_cache = {}
def book(b):
    if b not in _cache:
        rd = lambda p: json.load(io.open(p, encoding='utf-8'))
        _cache[b] = (rd(f'{D}al{b:02d}.json'), rd(f'{TX}en{b:02d}.json'), rd(f'{TX}ko{b:02d}.json'))
    return _cache[b]


def verse_md(b, c, v):
    """한 절(c, v 는 0 부터)을 마크다운 덩어리로 만든다."""
    al, EN, KO = book(b)
    try:
        en, ko = EN[c][v], KO[c][v]
        rec = al['v'][c][v] or {}
    except IndexError:
        return None
    E, K = toks(en), toks(ko)
    q = rec.get('ko') or []
    # q 는 [한국어번호, 영어번호, 한국어번호, 영어번호, …]
    by_ko = collections.defaultdict(list)
    linked_en = set()
    for i in range(0, len(q) - 1, 2):
        k, e = q[i], q[i + 1]
        if k < len(K) and e < len(E):
            by_ko[k].append(e); linked_en.add(e)
    lines = [f'### {BK[b]} {c + 1}:{v + 1}', '', f'- KJV: {en}', f'- 개역한글: {ko}', '',
             '| # | 한국어 낱말 | 연결된 영어 낱말 |', '|---|---|---|']
    for k, w in enumerate(K):
        es = sorted(by_ko.get(k, []))
        lines.append(f'| {k + 1} | {w} | {" ".join(E[e] for e in es) if es else "—"} |')
    miss = [E[e] for e in range(len(E)) if e not in linked_en]
    lines += ['', f'연결 안 된 영어 낱말: {", ".join(miss) if miss else "없음"}', '']
    return '\n'.join(lines)


HEAD = """# Connect Bible 낱말 연결 평가용 표본

이 파일은 Connect Bible 앱의 **영어(KJV) ↔ 한국어(개역한글) 낱말 연결**을 그대로 옮긴 것이다.
앱 화면에서 한국어 낱말을 누르면 표의 '연결된 영어 낱말'이 함께 표시된다.

평가하는 분께 부탁: 절마다 다음 셋을 세어 주세요.
1. **틀린 연결** — 한국어 낱말에 뜻이 다른 영어 낱말이 붙음
2. **빠진 연결** — 짝이 분명히 있는데 '—' 이거나 '연결 안 된 영어 낱말'에 남음
3. **애매하지만 허용** — 관사·전치사·조사처럼 어디에 붙여도 무방한 것

한국어에 관사가 없으므로 the·a 는 뒤 낱말과 같은 한국어에 함께 붙이는 것이 이 앱의 규칙이다.
개역한글이 의역했거나 영어에 없는 말을 넣은 곳은 연결이 없는 것이 정상이다.

"""


def main():
    os.makedirs(OUT, exist_ok=True)
    # 1) 잘 알려진 본문 — (책, 장, 시작절, 끝절) 모두 1 부터 적고 아래에서 0 부터로 바꾼다
    PICK = [(0, 1, 1, 31), (18, 23, 1, 6), (22, 53, 1, 12), (39, 5, 1, 12),
            (42, 1, 1, 18), (44, 8, 28, 39), (57, 11, 1, 6), (45, 13, 1, 13)]
    parts = [HEAD, '## 잘 알려진 본문\n']
    n = 0
    for b, c, v1, v2 in PICK:
        for v in range(v1, v2 + 1):
            m = verse_md(b, c - 1, v - 1)
            if m: parts.append(m); n += 1
    io.open(os.path.join(OUT, 'passages.md'), 'w', encoding='utf-8').write('\n'.join(parts))
    print(f'passages.md: {n}절')

    # 2) 무작위 표본 — 모든 절에서 고르게, 시드 고정이라 다시 돌려도 같은 절이 뽑힌다
    allv = []
    for b in range(66):
        al, EN, KO = book(b)
        for c, chap in enumerate(al['v']):
            for v, rec in enumerate(chap):
                if rec and c < len(EN) and v < len(EN[c]) and c < len(KO) and v < len(KO[c]):
                    allv.append((b, c, v))
    rnd = random.Random(20261202)
    sample = sorted(rnd.sample(allv, 100))
    parts = [HEAD, f'## 무작위 표본 100절 (전체 {len(allv)}절 중, 시드 20261202)\n']
    for b, c, v in sample:
        m = verse_md(b, c, v)
        if m: parts.append(m)
    io.open(os.path.join(OUT, 'random.md'), 'w', encoding='utf-8').write('\n'.join(parts))
    print(f'random.md: {len(sample)}절')


if __name__ == '__main__':
    main()
