# -*- coding: utf-8 -*-
"""주요 낱말(예수·여호와·하나님·복음·부활·사랑)의 연결 상태를 감사한다.

한국어 낱말이 영어를 거쳐 원문의 어느 스트롱 번호에 닿는지 따라가,
닿아야 할 번호에 닿는지 본다. 고치지는 않는다.

  python3 tools/analysis/keyword_audit.py [책번호,...]   (기본: 창·출·시·잠·사복음·롬)

판정
  OK        기대한 원문 번호에 닿는다
  끊김      한국어 낱말이 아무 데도 안 걸렸는데, 그 절 원문에 기대한 번호가 있다
  원문없음  한국어 낱말이 안 걸렸고, 원문에도 없다 (개역이 덧붙인 주어 등 — 비워 둘 자리)
  대명사    he·him 같은 대명사에 걸렸고, 원문에 기대한 번호가 없다 (대개 맞는 연결)
  영어만    영어 표면은 맞는데 그 영어가 원문에 안 걸려 번호를 못 따라간다
  어긋남    걸리긴 했는데 엉뚱한 낱말에 걸렸다
그리고 반대쪽에서, 기대한 원문 번호의 영어 낱말이 한국어 어디에도 안
걸린 경우를 '영어 고아' 로 센다.
"""
import collections, io, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from wordrule import toks   # 낱말 끊기는 한 곳에서만 정한다

D = os.environ.get('DATA') or os.path.join(ROOT, 'web', 'data')   # DATA=다른 폴더 로 이전 자료와 비교
TX = os.path.join(ROOT, 'text')
ABBR = ('창 출 레 민 신 수 삿 룻 삼상 삼하 왕상 왕하 대상 대하 스 느 에 욥 시 잠 전 아 사 렘 애 겔 단 호 욜 암 옵 욘 미 나 합 습 학 슥 말 '
        '마 막 눅 요 행 롬 고전 고후 갈 엡 빌 골 살전 살후 딤전 딤후 딛 몬 히 약 벧전 벧후 요일 요이 요삼 유 계').split()
BK = {0: '창', 1: '출', 18: '시', 19: '잠', 39: '마', 40: '막', 41: '눅', 42: '요', 44: '롬'}   # 기본으로 보는 아홉 권

# 열쇠 낱말: (한국어 낱말을 고르는 규칙, 기대하는 스트롱 번호, 기대하는 영어 표면)
KEYS = {
    '예수':   (lambda k: k.startswith('예수'),
               {'G2424'}, {'jesus'}),
    '여호와': (lambda k: k.startswith('여호와'),
               {'H3068', 'H3069', 'H3050'}, {'lord', 'god', 'jehovah', 'jah'}),
    '하나님': (lambda k: k.startswith('하나님'),
               {'H430', 'H410', 'H433', 'H426', 'G2316'}, {'god', 'gods', 'godhead'}),
    '복음':   (lambda k: '복음' in k,
               {'G2098', 'G2097', 'G4283'}, {'gospel', 'tidings', 'preach', 'preached', 'preaching'}),
    '부활':   (lambda k: '부활' in k,
               {'G386', 'G1454', 'G1815', 'G450', 'G1453'}, {'resurrection', 'rise', 'rose', 'risen', 'raised', 'arise', 'rising'}),
    '사랑':   (lambda k: '사랑' in k,
               {'H157', 'H160', 'H1730', 'H3039', 'H7474', 'H7453', 'H2836', 'H7355', 'H7356',
                'H2617', 'H2654', 'H2655', 'H5689', 'H5690', 'H5691', 'H7522',
                'G25', 'G26', 'G27', 'G5368', 'G5384', 'G5360', 'G5363', 'G5361', 'G5362', 'G5387'},
               {'love', 'loved', 'loveth', 'lovest', 'loving', 'lovers', 'lover', 'loves', 'lovely',
                'beloved', 'charity', 'dear', 'lovingkindness', 'delight', 'affection', 'affectioned'}),
    # 징계: 훈계·견책의 무사르(H4148)·야사르(H3256), 신약의 파이데이아(G3809)·파이듀오(G3811)·엘렝코(G1651)
    '징계':   (lambda k: '징계' in k,
               {'H4148', 'H3256', 'H8433', 'H3198', 'G3809', 'G3811', 'G3810', 'G1651', 'G1649'},
               {'chasten', 'chastened', 'chasteneth', 'chastening', 'chastenest', 'chastise', 'chastised',
                'chastisement', 'chastiseth', 'correction', 'correct', 'corrected', 'correcteth', 'rebuke',
                'rebuked', 'rebuketh', 'reproof', 'reprove', 'instruction', 'discipline'}),
    # 백성: 암(H5971)·아람어 암(H5972)·라오스(G2992), 때로 고이(H1471, nation)·데모스(G1218)
    '백성':   (lambda k: k.startswith('백성'),
               {'H5971', 'H5972', 'G2992', 'H1471', 'H3816', 'G1218', 'G1484', 'G3793'},
               {'people', 'peoples', 'nation', 'nations', 'folk', 'multitude'}),
    # 왕: 멜렉(H4428)·아람어 멜렉(H4430)·다스리다 말락(H4427)·바실류스(G935). 한국어는 조사가 붙은 왕·열왕·임금만
    # (왕후·왕궁·왕위·왕래·왕성하다는 뺀다)
    '왕':     (lambda k: bool(KING.match(k)),
               {'H4428', 'H4430', 'H4427', 'H4437', 'H4438', 'G935', 'G936'},
               {'king', 'kings', 'reign', 'reigned', 'reigneth', 'reigning', 'royal'}),
    # 신약 — 그리스도(크리스토스 G5547; 그리스도인은 뺀다), 약속(에팡겔리아 G1860·에팡겔로마이 G1861),
    # 구원(소테리아 G4991·소조 G4982·소테르 G4990), 생명(조에 G2222·프쉬케 G5590·비오스 G979)
    '그리스도': (lambda k: k.startswith('그리스도') and not k.startswith('그리스도인'),
               {'G5547'}, {'christ'}),
    '약속':   (lambda k: '약속' in k,
               {'G1860', 'G1861', 'G1862', 'G3670', 'G4279'}, {'promise', 'promises', 'promised', 'promising'}),
    '구원':   (lambda k: '구원' in k,
               {'G4991', 'G4982', 'G4990', 'G4992', 'G1295', 'G4506'},
               {'salvation', 'save', 'saved', 'saveth', 'saving', 'saviour', 'deliver', 'delivered',
                'delivereth', 'health', 'whole'}),
    '생명':   (lambda k: '생명' in k,
               {'G2222', 'G5590', 'G979', 'G2227', 'G2198'}, {'life', 'lives', 'live', 'living', 'alive'}),
}
KING = re.compile(r'^(?:열)?(?:왕|임금)(?:들)?(?:$|[이가의께을를은는도과와에여으만])')
FUNC = set('the a an of and to in unto by on at as for with from upon into before against o'.split())
AUX = set('am is are art was were be been being will shall shalt wilt hath have has hast had did do doth dost'.split())
REFERENT = set('christ christ’s lord lord’s god god’s jesus father spirit saviour master holy son'.split())
PRON = {'he', 'him', 'his', 'himself', 'they', 'them', 'their', 'thee', 'thou', 'thy', 'thine',
        'ye', 'you', 'your', 'i', 'me', 'my', 'mine', 'we', 'us', 'our', 'it', 'its', 'who', 'whom',
        'which', 'that', 'this', 'one', 'she', 'her'}


def sn(tag):
    """'H0430G' → 'H430'. 스트롱 번호만 남긴다."""
    m = re.match(r'([HG])0*(\d+)', tag)
    return m.group(1) + m.group(2) if m else None


def surf(w):
    w = w.lower()
    return w[:-2] if w.endswith('’s') else w


def load(lang, b):
    return json.load(io.open(os.path.join(TX, '%s%02d.json' % (lang, b)), encoding='utf-8'))


def audit(books):
    st = collections.defaultdict(collections.Counter)      # 열쇠 → 판정 → 수
    ex = collections.defaultdict(lambda: collections.defaultdict(list))
    orph = collections.Counter()                           # 열쇠 → 영어 고아 수
    orph_ex = collections.defaultdict(list)
    for b in books:
        A = json.load(io.open(os.path.join(D, 'al%02d.json' % b), encoding='utf-8'))
        ko, en = load('ko', b), load('en', b)
        for c, chap in enumerate(A['v']):
            for v, cell in enumerate(chap or []):
                if not cell: continue
                try:
                    kw, ew = toks(ko[c][v]), toks(en[c][v])
                except (IndexError, TypeError):
                    continue
                ow = A['ow'][c][v].split() if A['ow'][c][v] else []
                ostr = [sn(t.split('|')[0]) for t in ow]
                ko2en = collections.defaultdict(set); en2ko = collections.defaultdict(set)
                pr = cell.get('ko') or []
                for i in range(0, len(pr) - 1, 2):
                    ko2en[pr[i]].add(pr[i + 1]); en2ko[pr[i + 1]].add(pr[i])
                en2or = collections.defaultdict(set)
                po = cell.get('or') or []
                for i in range(0, len(po) - 1, 2):
                    en2or[po[i + 1]].add(po[i])
                ref = '%s %d:%d' % (ABBR[b], c + 1, v + 1)
                verse_sn = set(s for s in ostr if s)
                for key, (pick, want, wsurf) in KEYS.items():
                    hit_k = [i for i, k in enumerate(kw) if pick(k)]
                    for ki in hit_k:
                        es = sorted(ko2en.get(ki, ()))
                        sns = {ostr[o] for e in es for o in en2or.get(e, ()) if o < len(ostr)}
                        surfs = [surf(ew[e]) for e in es if e < len(ew)]
                        ews = [ew[e] for e in es if e < len(ew)]
                        if sns & want:
                            verdict = 'OK'
                        elif not es:
                            verdict = '끊김' if verse_sn & want else '원문없음'
                        elif any(s in wsurf for s in surfs):
                            verdict = '영어만'        # 한국어↔영어는 맞고, 영어↔원문이 어긋났거나 KJV 보충어
                        elif any(s in REFERENT for s in surfs) or any(w[:1].isupper() and surf(w) not in FUNC
                                                                      and surf(w) not in PRON for w in ews):
                            verdict = '다른이름'      # 같은 분·같은 이름 칸 (본문 차이: 롬 14:10, 눅 3:29)
                        elif all(s in PRON or s in FUNC or s in AUX for s in surfs):
                            verdict = '대명사' if any(s in PRON for s in surfs) else '조사만'
                        else:
                            verdict = '어긋남'
                        st[key][verdict] += 1
                        if verdict != 'OK':
                            ex[key][verdict].append((ref, kw[ki], [ew[e] for e in es if e < len(ew)],
                                                     ko[c][v], en[c][v]))
                    # 반대쪽: 기대한 번호의 영어 낱말이 한국어에 안 걸렸나
                    for ei, w in enumerate(ew):
                        os_ = {ostr[o] for o in en2or.get(ei, ()) if o < len(ostr)}
                        # 관사·호격 O 처럼 열쇠 낱말 자체가 아닌 것은 세지 않는다
                        if os_ & want and not en2ko.get(ei) and surf(w) in wsurf:
                            # 같은 절의 열쇠 한국어 낱말이 따로 있는데 안 걸렸으면 진짜 끊김
                            has_k = any(pick(k) for k in kw)
                            orph[key] += 1
                            orph_ex[key].append((ref, w, has_k, ko[c][v], en[c][v]))
    return st, ex, orph, orph_ex


def main():
    books = [int(x) for x in sys.argv[1].split(',')] if len(sys.argv) > 1 else list(BK)
    st, ex, orph, orph_ex = audit(books)
    order = ['OK', '끊김', '어긋남', '조사만', '영어만', '다른이름', '대명사', '원문없음']
    print('%-6s %6s ' % ('낱말', '합계') + ' '.join('%6s' % o for o in order) + '  영어고아')
    for key in KEYS:
        t = sum(st[key].values())
        print('%-6s %6d ' % (key, t) + ' '.join('%6d' % st[key][o] for o in order) + '  %6d' % orph[key])
    out = {'stat': {k: dict(v) for k, v in st.items()},
           'ex': {k: {vv: x for vv, x in d.items()} for k, d in ex.items()},
           'orph': {k: v for k, v in orph_ex.items()}}
    json.dump(out, io.open('/tmp/keyword_audit.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)


if __name__ == '__main__':
    main()
