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
BK = {0: '창', 1: '출', 18: '시', 19: '잠', 39: '마', 40: '막', 41: '눅', 42: '요', 44: '롬'}

# 열쇠 낱말: (한국어 낱말을 고르는 규칙, 기대하는 스트롱 번호, 기대하는 영어 표면)
KEYS = {
    '예수':   (lambda k: k.startswith('예수'),
               {'G2424'}, {'jesus'}),
    '여호와': (lambda k: k.startswith('여호와'),
               {'H3068', 'H3069', 'H3050'}, {'lord', 'god', 'jehovah', 'jah'}),
    '하나님': (lambda k: k.startswith('하나님'),
               {'H430', 'H410', 'H433', 'G2316'}, {'god', 'gods', 'godhead'}),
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
}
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
                ref = '%s %d:%d' % (BK.get(b, b), c + 1, v + 1)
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
