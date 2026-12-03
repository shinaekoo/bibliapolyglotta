# -*- coding: utf-8 -*-
"""하나님의 이름들을 원문에 바로 잇는다 — 영어↔원문 층.

왜 필요한가
  KJV 를 스트롱 번호 태깅 없이 원문에 잇게 된 뒤(38db98b)부터, 정렬기가
  'the LORD' 를 자주 놓쳤다. 여호와에는 관사 'the' 만 붙고, 'Lord' 는 옆의
  엉뚱한 원어 낱말로 갔다 — 창 4:16 'the presence of the Lord' 의 Lord 가
  פְּנֵי(앞, H6440)에, 창 12:7 의 둘째 Lord 가 אֶרֶץ(땅)에 붙는 식이다.
  한국어 '여호와' 는 영어 'Lord' 에 제대로 붙어 있어도, 누르면 원문은
  엉뚱한 낱말이 켜진다. 구약의 영어 Lord 6,643개 가운데 1,823개가 그랬다.
  '주 여호와'(Lord GOD) 의 GOD 은 302개 가운데 40개가, 신약 Jesus 는
  975개 가운데 7개가 그랬다.

단계
  1. Lord GOD — 원문 '아도나이 여호와'(H136 H3069). 영어 'Lord God' 의 God 을
     H3069 에, 그 앞 Lord 를 바로 앞 아도나이에.
  2. LORD — 원문 여호와(H3068)와 야(H3050, 'Praise ye the LORD'). 아도나이·
     아돈(주, 주인)이 영어 lord 에 걸려 있는 절은 어느 lord 가 여호와인지
     표면으로 가릴 수 없어 건너뛴다.
  3. Jesus — 신약 Ἰησοῦς(G2424).
  4. Christ — 신약 Χριστός(G5547).

어떻게 고치나 — 추측하지 않는다
  - 그 절의 원문 낱말 수와 영어 낱말 수가 **정확히 같을 때만** 차례대로 잇는다.
  - 영어 낱말 바로 앞의 'the' 와 부르는 말 'O' 는 함께 옮긴다 (원래 어딘가에
    걸려 있었을 때만). 관사를 제 명사와 함께 묶는 이 앱의 규칙(fix_or_articles)
    과 같고, 'O LORD' 는 한국어 '여호와여' 한 낱말이다.
  - 영어 낱말이 쥐고 있던 엉뚱한 원어 낱말, 이름을 쥐고 있던 엉뚱한 영어
    낱말은 떼기만 하고 다른 데 붙이지 않는다 — 비워 둔다. 서로 맞바꿔
    보았더니(창 10:9 Even↔upon, 17:1 thou↔늙은) 맞지 않았다.
  - tools/fix_links.py 에 원문(lang='or') 손 교정이 있는 절은 건드리지 않는다.

tools/align_original.py 바로 뒤, fix_jehovah.py 앞에 돌린다.
  python3 tools/fix_or_names.py [--dry]
"""
import io, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from wordrule import toks   # 낱말 끊기는 한 곳에서만 정한다

D = os.path.join(HERE, '..', 'web', 'data')
TX = os.path.join(HERE, '..', 'text')
CARRY = ('the', 'o')     # 이름과 함께 옮기는 앞 낱말


def sn(tag):
    m = re.match(r'([HG])0*(\d+)', tag)
    return m.group(1) + m.group(2) if m else None


def hand_or_refs():
    """fix_links.py 에서 원문(lang='or') 손 교정이 있는 (책, 장, 절)."""
    src = io.open(os.path.join(HERE, 'fix_links.py'), encoding='utf-8').read()
    return {tuple(map(int, m.groups()))
            for m in re.finditer(r"ref=\((\d+),\s*(\d+),\s*(\d+)\),\s*lang='or'", src)}


# 단계마다: 이 절에서 (원어 자리, 영어 자리) 짝 목록을 만든다. 못 만들면 그 까닭을 돌려준다.
def pairs_lord_god(ost, ew, pairs):
    Z = [i for i, s in enumerate(ost) if s == 'H3069']
    if not Z: return None, None
    G = [j for j, w in enumerate(ew) if w.lower() == 'god' and j and ew[j - 1].lower() == 'lord']
    if len(Z) != len(G): return None, '개수다름'
    out = []
    for z, g in zip(Z, G):
        out.append((z, g))
        if z and ost[z - 1] == 'H136':          # 히브리어도 '아도나이 여호와' 로 붙어 있으면 Lord 도
            out.append((z - 1, g - 1))
    return out, None


def pairs_lord(ost, ew, pairs):
    # 여호와(H3068)와 야(H3050). 'Praise ye the LORD' 의 LORD 는 야다 — 한국어로는 둘 다 '여호와'.
    Y = [i for i, s in enumerate(ost) if s in ('H3068', 'H3050')]
    if not Y: return None, None
    # Lord GOD 단계에서 다룬 'Lord' 는 빼고 센다
    lg = {j - 1 for j, w in enumerate(ew) if w.lower() == 'god' and j and ew[j - 1].lower() == 'lord'} \
        if 'H3069' in ost else set()
    L = [j for j, w in enumerate(ew) if w.lower() in ('lord', 'lord\u2019s') and j not in lg]
    if len(Y) != len(L): return None, '개수다름'
    # 아도나이·아돈(주, 주인)이 섞인 절: 그 낱말이 영어 lord 에 걸려 있으면 어느 lord 가
    # 여호와인지 가릴 수 없다. master·sir 같은 데 걸려 있거나 비어 있으면 헷갈릴 일이 없다.
    adon = {i for i, s in enumerate(ost) if s in ('H136', 'H113', 'H112')
            and not (s == 'H136' and i + 1 < len(ost) and ost[i + 1] == 'H3069')}
    if any(o in adon and e in L for o, e in pairs): return None, '섞임'
    return list(zip(Y, L)), None


def pairs_jesus(ost, ew, pairs):
    Y = [i for i, s in enumerate(ost) if s == 'G2424']
    if not Y: return None, None
    L = [j for j, w in enumerate(ew) if w.lower() in ('jesus', 'jesus’', 'jesus’s')]
    if len(Y) != len(L): return None, '개수다름'
    return list(zip(Y, L)), None


def pairs_christ(ost, ew, pairs):
    # Χριστός(G5547). Jesus 단계가 Jesus 에서 Χριστός 를 떼자, Χριστός 를 쥔 영어가 없고 Christ 는
    # γάρ·διά 같은 옆 낱말에 가 있는 곳이 드러났다 (571개 중 78개 — 마 1:18, 요 1:17).
    Y = [i for i, s in enumerate(ost) if s == 'G5547']
    if not Y: return None, None
    L = [j for j, w in enumerate(ew) if w.lower() in ('christ', 'christ\u2019s')]
    if len(Y) != len(L): return None, '개수다름'
    return list(zip(Y, L)), None


STEPS = [('Lord GOD', range(0, 39), pairs_lord_god),
         ('LORD',     range(0, 39), pairs_lord),
         ('Jesus',    range(39, 66), pairs_jesus),
         ('Christ',   range(39, 66), pairs_christ)]


def apply(pairs, want, ew):
    """want 의 (원어, 영어) 짝을 세운다. 바뀐 짝 집합을 돌려준다."""
    names = {o for o, _ in want}
    for o, e in want:
        keep = {e}
        if e > 0 and ew[e - 1].lower() in CARRY and any(x == e - 1 for _, x in pairs):
            keep.add(e - 1)
        pairs = {(a, b) for a, b in pairs if b not in keep}                      # 영어가 쥐던 연결을 뗀다
        pairs = {(a, b) for a, b in pairs if not (a == o and b not in keep)}     # 이름을 쥐던 다른 영어를 뗀다
        pairs |= {(o, k) for k in keep}
    return pairs


def main():
    dry = '--dry' in sys.argv
    hand = hand_or_refs()
    stat = {name: dict(verse=0, word=0, skip_mix=0, skip_cnt=0, skip_hand=0) for name, _, _ in STEPS}
    freed_en = freed_or = 0
    for b in range(66):
        f = os.path.join(D, 'al%02d.json' % b)
        A = json.load(io.open(f, encoding='utf-8'))
        en = json.load(io.open(os.path.join(TX, 'en%02d.json' % b), encoding='utf-8'))
        touched = False
        for c, chap in enumerate(A['v']):
            for v, cell in enumerate(chap or []):
                if not cell or not A['ow'][c][v]: continue
                try:
                    ew = toks(en[c][v])
                except (IndexError, TypeError):
                    continue
                ost = [sn(t.split('|')[0]) for t in A['ow'][c][v].split()]
                po = cell.get('or') or []
                start = pairs = set(zip(po[0::2], po[1::2]))
                for name, books, fn in STEPS:
                    if b not in books: continue
                    want, why = fn(ost, ew, pairs)
                    st = stat[name]
                    if why == '섞임': st['skip_mix'] += 1; continue
                    if why == '개수다름': st['skip_cnt'] += 1; continue
                    if not want: continue
                    if all((o, e) in pairs and not any(a != o for a, x in pairs if x == e) for o, e in want):
                        continue                                   # 이미 맞다
                    if (b, c + 1, v + 1) in hand: st['skip_hand'] += 1; continue
                    new = apply(pairs, want, ew)
                    if new != pairs:
                        st['verse'] += 1; st['word'] += len(want); pairs = new
                if pairs == start: continue
                freed_en += len({e for _, e in start} - {e for _, e in pairs})
                freed_or += len({o for o, _ in start} - {o for o, _ in pairs})
                cell['or'] = [x for pr in sorted(pairs) for x in pr]
                touched = True
        if touched and not dry:
            json.dump(A, io.open(f, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    for name, _, _ in STEPS:
        s = stat[name]
        print('%-9s %4d절 %4d낱말 바로잡음 · 건너뜀: 섞임 %d, 개수 다름 %d, 손 교정 %d'
              % (name, s['verse'], s['word'], s['skip_mix'], s['skip_cnt'], s['skip_hand']), file=sys.stderr)
    print('떼기만 하고 비워 둔 것: 영어 낱말 %d개, 원어 낱말 %d개%s'
          % (freed_en, freed_or, ' — 세기만 함' if dry else ''), file=sys.stderr)


if __name__ == '__main__':
    main()
