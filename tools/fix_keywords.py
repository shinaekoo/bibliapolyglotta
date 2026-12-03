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

LIVE = re.compile(r'^살(?!인|펴|피|을|이|과|코|진|찐|구|육|해|기|림|던$)')
RISE = {'raise', 'raised', 'raiseth', 'rise', 'risen', 'rose', 'arise', 'arose', 'riseth'}
RISE_SN = {'G1453', 'G450', 'G1825', 'G4891', 'G386'}
SAVE = {'salvation', 'save', 'saved', 'saveth', 'saving', 'saviour'}
KING = re.compile(r'^(?:열)?(?:왕|임금)(?:들)?(?:$|[이가의께을를은는도과와에여으만])')
KINGS = {'king', 'kings', 'king' + AP + 's', 'kings' + AP}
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
    # 왕 — 열왕기·역대기·에스더에서 한 절에 왕이 서너 번 나오면 첫 king 만 이어지고 나머지가
    # 비어 있었다 (왕상 1:2 '왕께' 만 이어지고 '왕을'·'왕을'·'왕의'·'왕으로' 는 빔). 이미 1:1 인
    # 두 쌍 이상 127절 중 126절이 영어와 순서가 같다. 왕후·왕궁·왕위·왕래·왕성하다는 뺀다.
    '왕':     (lambda k: bool(KING.match(k)), lambda w, r: low(w) in KINGS, True),
    # 그리스도 — 바울 서신 첫 인사에서 순서가 자주 뒤집힌다 (딤전 1:1 '그리스도 예수의 명령 … 그리스도 예수의
    # 사도' ↔ 'apostle of Jesus Christ … Lord Jesus Christ'; 이미 1:1 인 11쌍 중 2쌍). 차례대로 잇지 않고,
    # 바로 옆 '예수' 를 닻으로 쓰거나(아래) 그 절에 하나씩뿐일 때만 잇는다.
    '그리스도': (lambda k: k.startswith('그리스도') and not k.startswith('그리스도인'),
                 lambda w, r: low(w) in ('christ', 'christ' + AP + 's') and ('G5547' in r or not r), False),
    # 약속·구원·생명은 자료가 적어 순서를 믿을 수 없다 — 사랑처럼 하나씩일 때만. 구원은 영어 표면이 달라도
    # 원문이 같으면 짝이다 (행 28:1 '구원을 얻은' ↔ escaped, διασῴζω).
    '약속':   (lambda k: '약속' in k, lambda w, r: low(w).startswith('promis') or bool(r & {'G1860', 'G1861', 'G1862'}), False),
    '구원':   (lambda k: '구원' in k,
               lambda w, r: low(w) in SAVE or bool(r & {'G4991', 'G4982', 'G4990', 'G4992', 'G1295', 'G4506'}), False),
    '생명':   (lambda k: '생명' in k, lambda w, r: low(w) in ('life', 'lives') or bool(r & {'G2222', 'G5590'}), False),
}
ANCHOR = {'왕'}


def proper_names():
    """KJV 에서 한 번도 소문자로 쓰이지 않는 낱말 — 이름(Jerusalem·Solomon). 문장 첫머리라 대문자인
    Why·And·Behold 를 이름으로 잘못 보면 엉뚱한 king 을 고른다 (삼하 19:41 '어찌' ↔ Why)."""
    up, lo = set(), set()
    for b in range(66):
        for ch in json.load(io.open(os.path.join(TX, 'en%02d.json' % b), encoding='utf-8')):
            for vs in ch:
                for w in toks(vs or ''):
                    (up if w[:1].isupper() else lo).add(w)
    return {w for w in up if w.lower() not in lo and w.lower().replace(AP + 's', '') not in lo}           # 개수가 달라도 옆 이름을 닻으로 잇는 낱말
# 덧붙은 주어의 엉뚱한 연결을 떼는 것은 사람·하나님을 가리키는 이름만
JUNK_KEYS = {'예수', '여호와', '하나님', '복음', '부활', '왕', '그리스도'}


SURE = {
    '예수': {'G2424'}, '여호와': YHWH, '하나님': {'H430', 'H410', 'H433', 'H426', 'G2316'},
    '복음': {'G2098', 'G2097', 'G4283'}, '부활': {'G386', 'G1454', 'G1815'}, '사랑': set(),
    '백성': {'H5971', 'H5972', 'G2992'}, '신': {'H430', 'H410', 'H426', 'G2316'},
    '징계': {'H4148', 'H3256', 'G3809', 'G3811', 'G3810', 'G1651'},
    # 왕: 멜렉·다스리다(말락)·나라(말쿠트)·바실류스 — 왕이 되다 ↔ reign 은 맞는 짝
    '왕': {'H4428', 'H4430', 'H4427', 'H4437', 'H4438', 'H4410', 'G935', 'G936'},
    '그리스도': {'G5547'},
}
SURF = {'예수': ('jesus',), '여호와': tuple(NAME_YHWH), '하나님': ('god',), '복음': ('gospel', 'preach', 'tidings'),
        '부활': ('resurrection',), '사랑': ('lov',), '백성': ('people',), '징계': ('chast', 'correct'), '신': ('god',), '왕': ('king', 'reign', 'royal', 'throne', 'palace', 'majesty', 'crown', 'pharaoh',
              # 개역은 prince 를 '왕·임금' 으로 옮기기도 한다 — 겔 26:16 '바다의 모든 왕', 요 12:31 '이 세상 임금'
              'prince', 'ruler'),
        '그리스도': ('christ', 'jesus', 'lord', 'messias')}
assert JUNK_KEYS <= set(SURE) and JUNK_KEYS <= set(SURF)   # 엉뚱한 연결을 떼는 낱말은 두 표에 다 있어야 한다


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
    global NAMES
    NAMES = proper_names()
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
                # 왕의 합성어 — 개역은 'the king’s commandment' 를 '왕명', 'the king’s house·palace' 를 '왕궁',
                # 'the king’s sons' 를 '왕자' 로 한 낱말에 담는다. 그 king’s 가 비어 있거나, 다른 '왕이' 가 쥐고
                # 그 바람에 진짜 king 이 비어 있었다 (에 1:12). 두 길로 잇는다.
                #  가) 머리말 기준: king’s 바로 뒤 낱말(commandment·palace…)이 이미 '왕○' 합성어 하나에만
                #      걸려 있으면, 비어 있는 king’s 도 그 합성어에 붙인다.
                #  나) 표: king’s sons·son ↔ 왕자, king’s house·palace ↔ 왕궁 — 영어 구의 수와 한국어 낱말
                #      수가 같을 때만 차례대로.
                comp = lambda x: x.startswith('왕') and not KING.match(x) and not x.startswith(('왕래', '왕성', '왕왕'))
                def link_comp(k, e, how):
                    P.add((k, e))
                    if e > 0 and low(ew[e - 1]) == 'the' and not any(y == e - 1 for _, y in P):
                        P.add((k, e - 1))
                    st['왕']['합성어'] += 1
                    log[('왕', '합성어')].append((ref, kw[k], ew[e] + ' ' + ew[e + 1], how))
                for e, w in enumerate(ew):
                    if w != 'king' + AP + 's' or e + 1 >= len(ew) or e in h_en: continue
                    if any(y == e and comp(kw[x]) for x, y in P): continue          # 이미 합성어에 걸림
                    heads = {x for x, y in P if y == e + 1}
                    if len(heads) == 1 and comp(kw[next(iter(heads))]) and next(iter(heads)) not in h_ko \
                            and not any(y == e for _, y in P):
                        link_comp(next(iter(heads)), e, '머리말')
                for tails, kor in ((('sons', 'son'), '왕자'), (('house', 'palace'), '왕궁')):
                    es = [j for j, w in enumerate(ew) if w == 'king' + AP + 's' and j + 1 < len(ew) and ew[j + 1] in tails]
                    ks = [i for i, x in enumerate(kw) if x.startswith(kor)]
                    if not es or len(es) != len(ks) or set(es) & h_en or set(ks) & h_ko: continue
                    for k, e in zip(ks, es):
                        if any(y == e for _, y in P): continue           # 이미 걸린 king’s 는 둔다
                        link_comp(k, e, '표')
                # 합성어가 가진 king 은 '왕' 개수에서 뺀다
                comp_king = {y for x, y in P if comp(kw[x])}
                # 생명 합성어 — '생명책'·'생명나무'·'생명수' 가 'the book·tree·water' 만 쥐고 뒤의 'of life' 는
                # 비어 있었다 (계 20:15). 머리말을 쥔 합성어에 바로 뒤 'of life' 를 붙인다.
                for k, x in enumerate(kw):
                    if not (x.startswith('생명') and len(x) > 2 and x[2] not in '이을의은도과에으') or k in h_ko: continue
                    for e in sorted({y for a, y in P if a == k}):
                        if e + 2 < len(ew) and low(ew[e + 1]) == 'of' and low(ew[e + 2]) == 'life' \
                                and not any(y == e + 2 for _, y in P) and (e + 2) not in h_en:
                            P |= {(k, e + 1), (k, e + 2)}
                            st['생명']['합성어'] += 1
                            log[('생명', '합성어')].append((ref, x, ' '.join(ew[e:e + 3])))
                # 다시 살다 ↔ raised·risen·rose — 개역은 부활을 '다시 살다' 로 옮겼는데 그 짝이 비어 있었다
                # (고전 15:13 '다시 살지' ↔ risen, 15:42 '다시 살며' ↔ raised). '살' 로 시작하는 다른 낱말
                # (살인·살펴·살을)과 헷갈리지 않게, 바로 앞이 '다시' 이고 영어 동사가 원문 ἐγείρω·ἀνίστημι 에
                # 닿을 때만, 양쪽 수가 같으면 둘 다 빈 짝끼리 차례대로 잇는다.
                if b >= 39:
                    Kr = [i for i, x in enumerate(kw) if i > 0 and kw[i - 1].startswith('다시') and LIVE.match(x)]
                    Er = [j for j, w in enumerate(ew) if low(w) in RISE and (reach.get(j, set()) & RISE_SN or not reach.get(j))]
                    if Kr and len(Kr) == len(Er) and not (set(Kr) & h_ko) and not (set(Er) & h_en):
                        for k, e in zip(Kr, Er):
                            if any(a == k for a, _ in P) or any(y == e for _, y in P): continue
                            P.add((k, e))
                            if e + 1 < len(ew) and low(ew[e + 1]) == 'again' and not any(y == e + 1 for _, y in P) \
                                    and not any(a == k - 1 for a, _ in P):
                                P.add((k - 1, e + 1))
                            st['부활']['다시살다'] += 1
                            log[('부활', '다시살다')].append((ref, kw[k - 1] + ' ' + kw[k], ew[e]))
                # 그리스도 ↔ 예수 닻 — '그리스도 예수' ↔ 'Jesus Christ'·'Christ Jesus' 처럼 붙어 다닌다.
                # 바로 옆 한국어 '예수' 가 이어진 영어 Jesus 의 바로 앞뒤에 빈 Christ 가 꼭 하나면 잇는다.
                isC = lambda x: x.startswith('그리스도') and not x.startswith('그리스도인')
                isCE = lambda j: low(ew[j]) in ('christ', 'christ' + AP + 's')
                while True:
                    claim = {}
                    for k, x in enumerate(kw):
                        if not isC(x) or k in h_ko or any(a == k for a, _ in P): continue
                        jes = {y for a, y in P if a in (k - 1, k + 1) and 0 <= a < len(kw) and kw[a].startswith('예수')
                               and low(ew[y]).startswith('jesus')}
                        near = {j for y in jes for j in (y - 1, y + 1) if 0 <= j < len(ew) and isCE(j)
                                and not any(b2 == j for _, b2 in P) and j not in h_en}
                        if len(near) == 1: claim[k] = near.pop()
                    taken = collections.Counter(claim.values())
                    new = [(k, j) for k, j in claim.items() if taken[j] == 1]
                    if not new: break
                    for k, j in new:
                        P.add((k, j)); st['그리스도']['닻'] += 1
                        log[('그리스도', '닻')].append((ref, kw[k], ' '.join(ew[max(0, j - 1):j + 2])))
                for key, (kpick, epick, is_name) in KEYS.items():
                    Kk = [i for i, x in enumerate(kw) if kpick(x)]
                    if not Kk: continue
                    Ek = [j for j, w in enumerate(ew) if epick(w, reach.get(j, set()))]
                    if key == '왕':
                        Ek = [j for j in Ek if j not in comp_king]
                        # 합성어가 king 을 가져갔는데 다른 '왕이' 도 그 king 을 쥐고 있으면 그 연결은 뗀다 (에 1:12)
                        P = {(x, y) for x, y in P if not (y in comp_king and KING.match(kw[x]) and x not in h_ko)}
                    if (set(Ek) & h_en) or (set(Kk) & h_ko):
                        st[key]['손교정'] += 1; continue
                    eset = set(Ek)
                    # 그리스도는 절 안에 '예수' 와 붙은 것이 하나도 없을 때만 이름처럼 차례대로 — 뒤집힌 두 쌍은
                    # 모두 '그리스도 예수' 가 붙은 첫 인사였다 (딤전 1:1, 딤후 1:1)
                    as_name = is_name or (key == '그리스도' and not any(
                        0 <= n < len(kw) and kw[n].startswith('예수') for k in Kk for n in (k - 1, k + 1)))
                    if as_name and Ek and len(Kk) == len(Ek):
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
                    if key in ANCHOR and Ek and len(Kk) != len(Ek):
                        # 앞 이름 닻 — '솔로몬 왕' ↔ 'king Solomon', '라기스 왕' ↔ 'the king of Lachish'.
                        # 한국어 왕 바로 앞 낱말이 영어 이름(KJV 에서 늘 대문자인 낱말)에 이어져 있고, 그 이름에서 세 낱말
                        # 안에 빈 king 이 꼭 하나 있으면 잇는다. 이미 맞게 이어진 1,477쌍에 대 보면 97.4%
                        # 가 같은 king 을 고르고, 나머지는 기존 연결이 틀린 쪽이었다(수 12:11).
                        while True:              # 방금 이은 것이 다음 닻이 될 수 있어 더 없을 때까지
                            efree = {e for e in Ek if not any(y == e for _, y in P)}
                            claim = {}
                            for k in Kk:
                                if any(x == k for x, _ in P): continue
                                # 왼쪽 낱말만 — 한국어에서 왕을 꾸미는 이름은 늘 앞에 온다('예루살렘 왕').
                                # 오른쪽은 뒤따르는 장소일 수 있다 (삼하 19:19 '왕께서 예루살렘에서 나오시던').
                                names = {y for x, y in P if x == k - 1 and ew[y] in NAMES}
                                near = {e for e in efree if any(abs(e - y) <= 3 for y in names)}
                                # '내 주 왕' ↔ 'my lord the king' — king 은 lord 뒤 세 낱말 안
                                # (이미 맞게 이어진 24쌍에 대 보면 24쌍 모두 같은 king)
                                if k > 0 and kw[k - 1] == '주':
                                    lords = {y for x, y in P if x == k - 1 and low(ew[y]) == 'lord'}
                                    near |= {e for e in efree if any(0 < e - y <= 3 for y in lords)}
                                if len(near) == 1: claim[k] = near.pop()
                            taken = collections.Counter(claim.values())
                            new = [(k, e) for k, e in claim.items() if taken[e] == 1]   # 두 왕이 같은 king 을 노리면 둘 다 둔다
                            if not new: break
                            for k, e in new:
                                P.add((k, e))
                                if e > 0 and low(ew[e - 1]) in CARRY and not any(y == e - 1 for _, y in P):
                                    P.add((k, e - 1))
                                st[key]['닻'] += 1
                                log[(key, '닻')].append((ref, kw[k], ew[e]))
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
        print('%-4s 차례대로 %4d절 · 하나씩 이음 %3d · 이름 닻 %3d · 합성어 %3d · 엉뚱한 연결 뗌 %3d · 손 교정이라 건너뜀 %d%s'
              % (key, s['차례'], s['하나씩'], s['닻'], s['합성어'], s['뗌'], s['손교정'],
                 ' · 다시 살다 %d' % s['다시살다'] if s['다시살다'] else ''), file=sys.stderr)
    if dry: print('— 세기만 함', file=sys.stderr)
    json.dump({'%s|%s' % k: v for k, v in log.items()}, io.open('/tmp/fix_keywords_log.json', 'w', encoding='utf-8'),
              ensure_ascii=False, indent=0)


if __name__ == '__main__':
    main()
