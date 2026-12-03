# -*- coding: utf-8 -*-
"""주요 낱말 — 예수·여호와·하나님·복음·부활·사랑·백성·징계·(이방) 신 — 의 한국어↔영어 짝을 바로잡는다.

무엇이 틀려 있었나 (창·출·시·잠·사복음·롬을 tools/analysis/keyword_audit.py 로 조사)
  - 엇갈림: 삼상 28:18 "the voice of the Lord … therefore hath the Lord done" 와
    "여호와의 목소리를 … 여호와께서 … 행하셨고" 는 순서가 같은데, 첫 여호와가
    둘째 Lord 에, 둘째가 첫째에 걸려 있었다. 구약 전체의 이런 두 쌍 가운데
    115쌍이 그랬고, 골라 본 열 개가 모두 순서가 같은 문장이었다.
  - 몰림: 창 3:5 의 God 과 gods 가 둘 다 '하나님과' 에 걸리고 '하나님이' 는 빈 것.
  - 끊김: 마 9:10 '예수와', 창 3:5 '하나님이' 처럼 짝 영어 낱말이 있는데 안 걸린 것.
  - 덧붙은 주어: 원문·영어는 "he said" 인데 개역이 '예수께서'·'여호와께서' 를
    넣은 자리가 unto·disciples·Now·subdue 같은 엉뚱한 낱말에 걸려 있었다.

어떻게 고치나 — 추측하지 않는다
  이름(예수·여호와·하나님·복음·부활)
    그 절의 한국어 열쇠 낱말 수와 영어 열쇠 낱말 수가 **정확히 같을 때만**
    차례대로 1:1 로 잇는다. 영어 열쇠 낱말은 원문 번호로 고른다 — 여호와는
    H3068·H3069·H3050 에 닿는 영어(주 여호와의 GOD 포함, 아도나이의 Lord 제외),
    하나님은 대문자 God 이면서 엘로힘·엘·데오스에 닿는 것. 원문에 없는 KJV
    보충어(원문 연결이 아예 없는 Lord·God·Jesus)도 센다.
    영어 낱말 바로 앞의 the·O 는 함께 옮긴다 (fix_articles 와 같은 규칙).
  사랑·징계 (동사라 한국어에서 순서가 자주 뒤집힌다 — 요 15:12, 요일 5:2)
    그 절에 한국어 '사랑*' 도 영어 love* 도 **하나뿐이고 둘 다 비어 있을 때만** 잇는다.
  백성 은 이름처럼 개수가 같을 때만 차례대로 잇는다.
  덧붙은 주어 (이름만)
    한국어 이름이 영어 열쇠 낱말에도, 대명사에도 안 걸리고 엉뚱한 낱말에만
    걸려 있으면 그 연결을 뗀다 — 비워 둔다. 대명사(he·him)에 걸려 있으면 그것은
    두고, 기능어가 아닌 엉뚱한 낱말만 뗀다.
  tools/fix_links.py 의 한국어 손 교정에 나오는 낱말(영어 쪽이든 한국어 쪽이든)이
  끼어 있으면 그 절의 그 열쇠는 건드리지 않는다.

tools/fix_articles.py 다음, tools/fix_links.py 앞에 돌린다.
  python3 tools/fix_keywords.py [--dry] [--books 0,1,18]
"""
import collections, io, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from wordrule import toks   # 낱말 끊기는 한 곳에서만 정한다

D = os.path.join(HERE, '..', 'web', 'data')
TX = os.path.join(HERE, '..', 'text')
AP = '’'
CARRY = ('the', 'o')
PRON = set('he him his himself they them their thee thou thy thine ye you your i me my mine we us our '
           'it its who whom which that one she her'.split())
FUNC = set('the a an of and to in unto by on at as for with from upon into before against o'.split())
# 한국어 '여호와인'·'하나님이시라' 처럼 서술격이 붙은 낱말은 am·is 에 걸리는 게 맞다
AUX = set('am is are art was were be been being will shall shalt wilt hath have has hast had did do doth dost '
          'may might can could must should would let'.split())
# 이름이 접속사일 수는 없다
# 같은 분을 가리키는 이름 — 공인본문과 개역의 바탕 본문이 달라 이름이 바뀐 자리가 있다
# (롬 14:10 '그리스도의 심판대' ↔ '하나님의 심판대'). 대명사처럼 맞는 짝으로 둔다.
REFERENT = set('christ christ’s lord lord’s god god’s jesus father spirit saviour master holy son'.split())
CONJ = set('now but when then so therefore wherefore because yea behold if while after also even neither nor'.split())
COMPOUND = ('여호와이레', '여호와닛시', '여호와살롬', '여호와샬롬', '여호와삼마', '여호와치드게누')


def sn(tag):
    m = re.match(r'([HG])0*(\d+)', tag)
    return m.group(1) + m.group(2) if m else None


def low(w):
    return w.lower()


# 열쇠마다: 한국어 낱말 고르기, 영어 낱말 고르기(낱말, 닿는 원문 번호들), 이름인가
NAME_YHWH = {'lord', 'lord' + AP + 's', 'god', 'god' + AP + 's', 'jehovah', 'jah'}
YHWH = {'H3068', 'H3069', 'H3050'}


def en_yhwh(w, reach):
    # 표면이 이름이어야 한다 — fix_or_names 가 the·O 도 여호와에 함께 옮겨 놓았다
    if low(w) not in NAME_YHWH: return False
    if reach & YHWH: return True
    return not reach and low(w) in ('lord', 'lord' + AP + 's')


def en_god(w, reach):
    if not (w == 'God' or w == 'God' + AP + 's'): return False
    if 'H3069' in reach: return False                 # 주 여호와의 GOD 은 여호와 쪽
    return bool(reach & {'H430', 'H410', 'H433', 'H426', 'G2316'}) or not reach


def en_jesus(w, reach):
    if not low(w).startswith('jesus'): return False
    return 'G2424' in reach or not reach


LOVE = {'love', 'loved', 'loveth', 'lovest', 'loving', 'lovers', 'lover', 'loves', 'lovely', 'beloved',
        'charity', 'lovingkindness'}

SIN = re.compile(r'^신(들)?(을|를|이|가|의|에게|은|는|과|와|도|이라|이니|이니라|이며|으로|이요|에게는|들에게)?$')
CHASTEN = {'chasten', 'chastened', 'chasteneth', 'chastening', 'chastenest', 'chastise', 'chastised',
           'chastisement', 'chastiseth', 'correction', 'correct', 'corrected', 'correcteth', 'instruction',
           'rebuke', 'rebuked', 'rebuketh', 'reproof', 'reprove'}

KEYS = {
    '예수':   (lambda k: k.startswith('예수') and not k.startswith('예수아'), en_jesus, True),   # 예수아 = 에스라의 Jeshua
    '여호와': (lambda k: k.startswith('여호와') and not k.startswith(COMPOUND), en_yhwh, True),
    '하나님': (lambda k: k.startswith('하나님'), en_god, True),
    '복음':   (lambda k: '복음' in k, lambda w, r: low(w).startswith('gospel'), True),
    # (복음은 εὐαγγελίζω '복음을 전하다' 의 preach·tidings 도 짝이다 — 아래 SURE 로 지킨다)
    '부활':   (lambda k: '부활' in k, lambda w, r: low(w) == 'resurrection', True),
    '사랑':   (lambda k: '사랑' in k, lambda w, r: low(w) in LOVE, False),
    # 백성은 되풀이될 때 영어와 순서가 같다 (이미 1:1 인 두 쌍 41개 중 39개, 나머지 둘도 실은 같은 순서)
    '백성':   (lambda k: k.startswith('백성'), lambda w, r: low(w) in ('people', 'people' + AP + 's'), True),
    # 징계는 자료가 적어 순서를 잴 수 없다 — 사랑처럼 빈 짝이 꼭 하나씩일 때만
    '징계':   (lambda k: '징계' in k, lambda w, r: low(w) in CHASTEN, False),
    # 이방 신 — 영어 소문자 god·gods 는 원문이 하나님과 같은 엘로힘이라 '하나님' 에서 빠지고,
    # 짝 '신들' 에도 안 걸려 있었다 (299개 중 105개). '신을 벗으라'(출 3:5) 의 신발과 헷갈리지
    # 않게, 그 절에 god·gods 가 있고 한국어 '신*' 수가 정확히 같을 때만 차례대로.
    '신':     (lambda k: bool(SIN.match(k)), lambda w, r: w in ('god', 'gods', 'god' + AP + 's', 'gods' + AP), True),
}
# 덧붙은 주어의 엉뚱한 연결을 떼는 것은 사람·하나님을 가리키는 이름만
JUNK_KEYS = {'예수', '여호와', '하나님', '복음', '부활'}


SURE = {
    '예수': {'G2424'}, '여호와': YHWH, '하나님': {'H430', 'H410', 'H433', 'H426', 'G2316'},
    '복음': {'G2098', 'G2097', 'G4283'}, '부활': {'G386', 'G1454', 'G1815'}, '사랑': set(),
}
SURF = {'예수': ('jesus',), '여호와': tuple(NAME_YHWH), '하나님': ('god',), '복음': ('gospel', 'preach', 'tidings'),
        '부활': ('resurrection',), '사랑': ('lov',), '백성': ('people',), '징계': ('chast', 'correct'), '신': ('god',)}


def hand_ko():
    """fix_links.py 의 한국어 손 교정: {(책, 장, 절): [(영어 낱말, [한국어 낱말...]), ...]}"""
    src = io.open(os.path.join(HERE, 'fix_links.py'), encoding='utf-8').read()
    out = collections.defaultdict(list)
    for m in re.finditer(r"dict\(ref=\((\d+),\s*(\d+),\s*(\d+)\),\s*lang='ko',\s*en=('[^']*'|\"[^\"]*\"),"
                         r"\s*words=(\[[^\]]*\])\)", src):
        b, c, v = map(int, m.group(1, 2, 3))
        en = eval(m.group(4)); words = eval(m.group(5))
        out[(b, c, v)].append((en, words))
    return out


def nth(words, want):
    w, _, n = want.partition('#')
    at = [i for i, x in enumerate(words) if x == w]
    if not at: return None
    k = int(n) - 1 if n else 0
    return at[k] if k < len(at) else None


def main():
    dry = '--dry' in sys.argv
    books = range(66)
    if '--books' in sys.argv:
        books = [int(x) for x in sys.argv[sys.argv.index('--books') + 1].split(',')]
    hand = hand_ko()
    st = collections.defaultdict(collections.Counter)
    log = collections.defaultdict(list)
    for b in books:
        f = os.path.join(D, 'al%02d.json' % b)
        A = json.load(io.open(f, encoding='utf-8'))
        K = json.load(io.open(os.path.join(TX, 'ko%02d.json' % b), encoding='utf-8'))
        E = json.load(io.open(os.path.join(TX, 'en%02d.json' % b), encoding='utf-8'))
        touched = False
        for c, chap in enumerate(A['v']):
            for v, cell in enumerate(chap or []):
                if not cell or 'ko' not in cell: continue
                try:
                    kw, ew = toks(K[c][v]), toks(E[c][v])
                except (IndexError, TypeError):
                    continue
                ow = A['ow'][c][v].split() if A['ow'][c][v] else []
                ost = [sn(t.split('|')[0]) for t in ow]
                reach = collections.defaultdict(set)
                po = cell.get('or') or []
                for o, e in zip(po[0::2], po[1::2]):
                    if o < len(ost): reach[e].add(ost[o])
                pr = cell['ko']
                P = set(zip(pr[0::2], pr[1::2]))
                start = set(P)
                # 손 교정에 나오는 낱말
                h_en, h_ko = set(), set()
                for en_w, words in hand.get((b, c + 1, v + 1), []):
                    i = nth(ew, en_w)
                    if i is not None: h_en.add(i)
                    for w in words:
                        j = nth(kw, w)
                        if j is not None: h_ko.add(j)
                ref = '%d %d:%d' % (b, c + 1, v + 1)
                for key, (kpick, epick, is_name) in KEYS.items():
                    Kk = [i for i, x in enumerate(kw) if kpick(x)]
                    if not Kk: continue
                    Ek = [j for j, w in enumerate(ew) if epick(w, reach.get(j, set()))]
                    if (set(Ek) & h_en) or (set(Kk) & h_ko):
                        st[key]['손교정'] += 1; continue
                    eset = set(Ek)
                    if is_name and Ek and len(Kk) == len(Ek):
                        clean = all((k, e) in P for k, e in zip(Kk, Ek)) and \
                            not any((k, e) in P for i, k in enumerate(Kk) for j, e in enumerate(Ek) if i != j) and \
                            not any(e in eset and k not in Kk for k, e in P)
                        if clean: continue
                        before = set(P)
                        for k, e in zip(Kk, Ek):
                            moved = {e}
                            if e > 0 and low(ew[e - 1]) in CARRY:
                                holders = {x for x, y in P if y == e}
                                if not any(y == e - 1 for _, y in P) or \
                                        {x for x, y in P if y == e - 1} <= (holders | set(Kk)):
                                    moved.add(e - 1)
                            P = {(x, y) for x, y in P if not (y in moved and x != k)}   # 그 영어를 쥔 다른 한국어
                            P = {(x, y) for x, y in P if not (x == k and y in eset and y != e)}  # 이 한국어가 쥔 다른 열쇠
                            P |= {(k, y) for y in moved}
                            # '주 여호와' ↔ 'Lord GOD': 여호와가 GOD 을 가졌으면 그 앞 Lord 는 바로 앞 '주' 의 것
                            if key == '여호와' and low(ew[e]) == 'god' and e > 0 and low(ew[e - 1]) == 'lord' \
                                    and k > 0 and kw[k - 1] == '주' and (e - 1) not in h_en and (k - 1) not in h_ko:
                                lm = {e - 1} | ({e - 2} if e > 1 and low(ew[e - 2]) in CARRY else set())
                                P = {(x, y) for x, y in P if y not in lm}
                                P |= {(k - 1, y) for y in lm}
                        if P != before:
                            st[key]['차례'] += 1
                            log[(key, '차례')].append((ref, [kw[k] for k in Kk], [ew[e] for e in Ek]))
                        continue
                    if not is_name:
                        # 그 절에 한국어도 영어도 꼭 하나뿐일 때만. 여럿 가운데 빈 것이 하나씩이어도
                        # 다른 짝이 이미 엇갈려 있으면 남은 빈 짝도 엇갈린다 — 히 12:7 '징계하지' 가
                        # 끝의 chasteneth 가 아니라 앞의 chastening 에 이어졌었다.
                        kfree = [k for k in Kk if not any(x == k for x, _ in P)]
                        efree = [e for e in Ek if not any(y == e for _, y in P)]
                        if len(Kk) == 1 and len(Ek) == 1 and len(kfree) == 1 and len(efree) == 1:
                            P.add((kfree[0], efree[0])); st[key]['하나씩'] += 1
                            log[(key, '하나씩')].append((ref, kw[kfree[0]], ew[efree[0]]))
                        continue
                    if key not in JUNK_KEYS: continue
                    # 이름: 덧붙은 주어의 엉뚱한 연결 — 내용어와 접속사만 뗀다
                    def junk(y):
                        w = low(ew[y])
                        if w in PRON or w in FUNC or w in AUX or w in REFERENT: return False
                        # 고유명사는 이름 칸끼리의 짝이다 — 눅 3:29 '예수요' ↔ Jose (개역은 Ἰησοῦ,
                        # 공인본문은 Ἰωσῆ 를 읽었다). 덧붙은 주어의 엉뚱한 짝은 늘 보통 낱말이었다.
                        if ew[y][:1].isupper() and w not in CONJ: return False
                        if w.startswith(SURF[key]): return False              # 이름 표면이면 원문이 어긋나도 둔다
                        if reach.get(y, set()) & SURE[key]: return False     # 원문이 열쇠 낱말이면 짝이 맞다
                        return y not in h_en
                    for k in Kk:
                        ys = sorted(y for x, y in P if x == k)
                        if not ys or any(y in eset for y in ys): continue
                        drop = [y for y in ys if junk(y)]
                        if drop:
                            P = {(x, y) for x, y in P if not (x == k and y in drop)}
                            st[key]['뗌'] += 1
                            log[(key, '뗌')].append((ref, kw[k], [ew[y] for y in drop]))
                if P != start:
                    cell['ko'] = [n for p in sorted(P) for n in p]
                    touched = True
        if touched and not dry:
            json.dump(A, io.open(f, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    for key in KEYS:
        s = st[key]
        print('%-4s 차례대로 %4d절 · 하나씩 이음 %3d · 엉뚱한 연결 뗌 %3d · 손 교정이라 건너뜀 %d'
              % (key, s['차례'], s['하나씩'], s['뗌'], s['손교정']), file=sys.stderr)
    if dry: print('— 세기만 함', file=sys.stderr)
    json.dump({'%s|%s' % k: v for k, v in log.items()}, io.open('/tmp/fix_keywords_log.json', 'w', encoding='utf-8'),
              ensure_ascii=False, indent=0)


if __name__ == '__main__':
    main()
