#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""신약이 구약을 인용한 자리 — 바깥 자료를 모아 검증하고 web/data/xref.json 을 만든다.

  python3 tools/build_quotes.py            # 저장소에 넣어 둔 원자료로 다시 만든다 (오프라인)
  python3 tools/build_quotes.py --fetch    # 고정한 커밋에서 원자료를 다시 받아 넣어 두고 만든다

원자료 (tools/data/quotes/SOURCES.json 에 주소·커밋·라이선스·받은 날짜)
  A  Bible Quotation Database (spookylukey) — 코드·DB 모두 퍼블릭 도메인 선언
     · 그 안의 두 갈래: kalvesmaki.com 표(명백한 인용 위주), bible-researcher.com 표(폭넓음)
       두 갈래는 서로 다른 원자료이므로 따로 센다. 다만 A 하나에서 왔다는 점은 보고서에 적는다.
  B  World English Bible (퍼블릭 도메인) USFX — 신약 본문의 <x> 교차참조(인용 출처)
     open-bibles 저장소에 든 판을 쓴다. ebible.org 는 작업 환경에서 닿지 않았다.
  손  tools/build_xref.py 의 Q — 히브리서 인용 36곳. 사람이 본문을 대조해 적은 것(칠십인역 설명 포함).

이 도구가 하는 일 (요구 명세의 단계 번호)
  3 파싱 · 4 책 이름 정규화 · 5 장절 범위 · 6 앱의 번호(책 0~65, 장·절 1부터, KJV 절 체계)
  7 앱 본문(text/en*.json, KJV 체계)에 그 장·절이 있는지 · 8 같은 인용 합치기
  9 출처 교차 비교 · 10 유형 나누기 · 11 어긋남 뽑기 · 12 검증된 것만 앱에 · 13 xref.json
  14 검토용 CSV 와 보고서(tools/data/quotes/report.md)

AI 의 뜻 추론으로 인용 관계를 만들지 않는다. 모든 관계는 원자료 중 하나 이상에 있어야 하고,
'verified' 는 원자료 + KJV 본문 낱말 대조(자동)를 함께 통과한 것만이다. 자동 대조를 통과했다는
것과 사람이 확인했다는 것은 따로 적는다(human_reviewed).

앱은 이 파일의 결과만 읽는다. 앱이 실행될 때 바깥에 접속하지 않는다.
"""
import csv, json, os, re, subprocess, sys, datetime
from collections import defaultdict, Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from wordrule import toks          # 낱말 끊기는 한 곳에서만
import build_xref as HAND          # 손으로 대조한 히브리서 목록과 그 설명 번역

DATA = os.path.join(HERE, 'data', 'quotes')
OUT = os.path.join(ROOT, 'web', 'data', 'xref.json')
CSV_OUT = os.path.join(DATA, 'review.csv')
REPORT = os.path.join(DATA, 'report.md')
TX = os.path.join(ROOT, 'text')

# 원자료를 받는 곳. 결과가 매번 같도록 커밋을 고정한다.
SRC_A = dict(repo='https://github.com/spookylukey/bible-quotation-database.git',
             commit='4ef8a134be76284c7b17f1bfd4f79379c50b3d1a',
             files=['quotations_range.json', 'quotations_single.json', 'LICENSE.txt', 'README.md'])
SRC_B = dict(repo='https://github.com/seven1m/open-bibles.git',
             commit='3c3298f0e12b14f279c3080851e07745d8403d0a', file='eng-web.usfx.xml')

BK = HAND.BK
NO = HAND.NO
KO_ABBR = HAND.KO
KO_NAME = ('창세기 출애굽기 레위기 민수기 신명기 여호수아 사사기 룻기 사무엘상 사무엘하 열왕기상 열왕기하 역대상 역대하 '
           '에스라 느헤미야 에스더 욥기 시편 잠언 전도서 아가 이사야 예레미야 예레미야애가 에스겔 다니엘 호세아 요엘 아모스 '
           '오바댜 요나 미가 나훔 하박국 스바냐 학개 스가랴 말라기 마태복음 마가복음 누가복음 요한복음 사도행전 로마서 '
           '고린도전서 고린도후서 갈라디아서 에베소서 빌립보서 골로새서 데살로니가전서 데살로니가후서 디모데전서 디모데후서 '
           '디도서 빌레몬서 히브리서 야고보서 베드로전서 베드로후서 요한일서 요한이서 요한삼서 유다서 요한계시록').split()
EN_NAME = ['Genesis', 'Exodus', 'Leviticus', 'Numbers', 'Deuteronomy', 'Joshua', 'Judges', 'Ruth', '1 Samuel', '2 Samuel',
           '1 Kings', '2 Kings', '1 Chronicles', '2 Chronicles', 'Ezra', 'Nehemiah', 'Esther', 'Job', 'Psalm', 'Proverbs',
           'Ecclesiastes', 'Song of Solomon', 'Isaiah', 'Jeremiah', 'Lamentations', 'Ezekiel', 'Daniel', 'Hosea', 'Joel',
           'Amos', 'Obadiah', 'Jonah', 'Micah', 'Nahum', 'Habakkuk', 'Zephaniah', 'Haggai', 'Zechariah', 'Malachi',
           'Matthew', 'Mark', 'Luke', 'John', 'Acts', 'Romans', '1 Corinthians', '2 Corinthians', 'Galatians', 'Ephesians',
           'Philippians', 'Colossians', '1 Thessalonians', '2 Thessalonians', '1 Timothy', '2 Timothy', 'Titus', 'Philemon',
           'Hebrews', 'James', '1 Peter', '2 Peter', '1 John', '2 John', '3 John', 'Jude', 'Revelation']
EN_NO = {n: i for i, n in enumerate(EN_NAME)}
EN_NO.update({'Psalms': 18, 'Song of Songs': 21})
NT0 = 39   # 39번(마태복음)부터 신약

# 출처 표시 (앱으로 갈 때 비트로 줄인다)
HAND_ORD = {(HAND.parse(nt), HAND.parse(ot)): i for i, (nt, ot, *_r) in enumerate(HAND.Q)}
SRC_BITS = {'kalvesmaki': 1, 'bible_researcher': 2, 'WEB': 4, 'hand': 8}
SRC_LABEL = {'kalvesmaki': 'kalvesmaki.com', 'bible_researcher': 'bible-researcher.com',
             'WEB': 'World English Bible', 'hand': '손 검토(tools/build_xref.py)'}


# ─────────────────────────── 1·2 원자료 받기 ───────────────────────────
def git_fetch(repo, commit, paths, dest_names):
    tmp = os.path.join('/tmp', 'quotes_fetch', os.path.basename(repo).replace('.git', ''))
    if not os.path.isdir(os.path.join(tmp, '.git')):
        os.makedirs(tmp, exist_ok=True)
        subprocess.run(['git', 'init', '-q', tmp], check=True)
        subprocess.run(['git', '-C', tmp, 'remote', 'add', 'origin', repo], check=True)
    subprocess.run(['git', '-C', tmp, 'fetch', '-q', '--depth', '1', '--filter=blob:none', 'origin', commit], check=True)
    for p, d in zip(paths, dest_names):
        blob = subprocess.run(['git', '-C', tmp, 'show', f'{commit}:{p}'], check=True, capture_output=True).stdout
        open(os.path.join(DATA, d), 'wb').write(blob)
    return tmp


def extract_web_xrefs(usfx_path):
    """WEB USFX 에서 신약 절에 붙은 <x>(구약 출처) 를 뽑는다. WEB 은 인용이 끝나는 절에 붙인다."""
    s = open(usfx_path, encoding='utf-8').read()
    out = []
    for bm in re.finditer(r'<book id="([A-Z0-9]{3})">(.*?)</book>', s, re.S):
        bid, body = bm.groups()
        c = v = 0
        for m in re.finditer(r'<c id="(\d+)"\s*/?>|<v id="(\d+)"\s*/?>|<x\b[^>]*>(.*?)</x>', body, re.S):
            if m.group(1):
                c, v = int(m.group(1)), 0
            elif m.group(2):
                v = int(m.group(2))
            else:
                for r in re.finditer(r'<ref tgt="([A-Z0-9]{3})\.(\d+)\.(\d+)">([^<]*)</ref>', m.group(3)):
                    b2, c2, v2, txt = r.groups()
                    e = re.search(r'-(?:(\d+):)?(\d+)\s*$', txt)
                    out.append([bid, c, v, b2, int(c2), int(v2),
                                int(e.group(1) or c2) if e else int(c2), int(e.group(2)) if e else int(v2)])
    return out


def fetch():
    os.makedirs(DATA, exist_ok=True)
    git_fetch(SRC_A['repo'], SRC_A['commit'], SRC_A['files'], ['bqdb_' + f for f in SRC_A['files']])
    tmp = git_fetch(SRC_B['repo'], SRC_B['commit'], [SRC_B['file']], ['_web.usfx.xml'])
    p = os.path.join(DATA, '_web.usfx.xml')
    xs = extract_web_xrefs(p)
    os.remove(p)   # 6MB 본문 전체는 두지 않는다. 쓰는 것은 교차참조뿐
    json.dump({'from': f"{SRC_B['repo']} @ {SRC_B['commit']} : {SRC_B['file']}",
               'note': '[신약책, 장, 절(인용이 끝나는 절), 구약책, 장, 절, 끝 장, 끝 절]', 'x': xs},
              open(os.path.join(DATA, 'web_xrefs.json'), 'w'), separators=(',', ':'))
    print(f'받음: A {SRC_A["commit"][:10]}, B {SRC_B["commit"][:10]} (WEB 교차참조 {len(xs)}개)')


# ─────────────────────────── 본문 대조 (KJV) ───────────────────────────
TXC = {}


def text(b):
    if b not in TXC:
        TXC[b] = json.load(open(os.path.join(TX, f'en{b:02d}.json'), encoding='utf-8'))
    return TXC[b]


def exists(b, c, v1, v2):
    t = text(b)
    return 1 <= c <= len(t) and 1 <= v1 <= v2 <= len(t[c - 1])


STOP = set('''a an the and or but if of to in into on unto upon for from by with without at as is are was were be been being am art
he him his she her it its they them their we us our you ye your thou thee thy thine i me my mine who whom whose which that this these
those there here then than so not no nor shall shalt will wilt should would may might must can could do doth did done hath have has had
all any every some one also even yea let saith said say says o lo behold what when where why how because therefore wherefore'''.split())


def stem(w):
    w = w.lower().replace('’s', '').replace('’', '')
    for suf in ('eth', 'est', 'ing', 'ed', 'es', 's'):
        if len(w) > 4 and w.endswith(suf):
            return w[:-len(suf)]
    return w


def words(s):
    return [stem(w) for w in toks(s)]


def content(ws):
    return {w for w in ws if w not in STOP and len(w) > 2}


def longest_run(a, b):
    best, pos, prev = 0, defaultdict(list), {}
    for j, w in enumerate(b):
        pos[w].append(j)
    for w in a:
        cur = {}
        for j in pos.get(w, ()):
            cur[j] = prev.get(j - 1, 0) + 1
            best = max(best, cur[j])
        prev = cur
    return best


def verse_scores(nt, ot):
    """구약 범위의 절마다 (절, 겹친 내용어 수, 그 절의 내용어 수, 가장 긴 공통 연속 낱말 수)."""
    nb, nc, n1, n2 = nt
    ob, oc, o1, o2 = ot
    nw = words(' '.join(text(nb)[nc - 1][n1 - 1:n2]))
    ncs = content(nw)
    res = []
    for k, v in enumerate(text(ob)[oc - 1][o1 - 1:o2]):
        ow = words(v)
        ocs = content(ow)
        res.append((o1 + k, len(ncs & ocs), len(ocs), longest_run(nw, ow)))
    return res


def strong(sc):     # 이 구약 절의 말이 신약 쪽에 분명히 들어 있다
    # "of the LORD" 같은 세 낱말은 흔해서 연속 길이는 4 부터 친다 (마 3:3 이 사 40:5 의 "glory of the LORD" 와 겹치는 것 같은)
    _, sh, tot, run = sc
    return run >= 4 or sh >= 3 or (sh >= 2 and tot and sh / tot >= 0.3)


def text_pass(scores):   # 인용으로 볼 만큼 말이 겹친다 (암시·주제 연결은 대개 여기서 떨어진다)
    return any(run >= 4 or (run >= 3 and sh >= 3) for _, sh, _, run in scores)


# ─────────────────────────── 3~6 파싱·정규화 ───────────────────────────
REF = re.compile(r'^((?:\d )?[A-Za-z ]+?) (\d+):(\d+)(?:-(?:(\d+):)?(\d+))?$')


def parse_en(ref):
    m = REF.match(ref.strip())
    if not m:
        return None, f'참조 꼴을 읽지 못함: {ref}'
    name, c, v1, c2, v2 = m.groups()
    if name not in EN_NO:
        return None, f'책 이름을 모름: {name}'
    if c2 and int(c2) != int(c):
        return None, f'장을 넘는 범위: {ref}'
    return (EN_NO[name], int(c), int(v1), int(v2 or v1)), None


def load_sources():
    recs, rejected = [], []
    A = json.load(open(os.path.join(DATA, 'bqdb_quotations_range.json'), encoding='utf-8'))
    for i, x in enumerate(A):
        src = {'kalvesmaki.com': 'kalvesmaki', 'bible-researcher.com': 'bible_researcher'}[x['source']]
        nt, e1 = parse_en(x['scripture_reference'])
        ot, e2 = parse_en(x['quoted_from'])
        raw = f"{x['scripture_reference']} ← {x['quoted_from']}"
        if e1 or e2:
            rejected.append((src, raw, e1 or e2))
            continue
        recs.append(dict(src=src, nt=nt, ot=ot, raw=raw))
    W = json.load(open(os.path.join(DATA, 'web_xrefs.json')))['x']
    for bid, c, v, b2, c2, v2, ce, ve in W:
        if bid not in NO or b2 not in NO:
            continue
        if ce != c2:
            ve = len(text(NO[b2])[c2 - 1]) if c2 <= len(text(NO[b2])) else v2
        # WEB 은 인용이 끝나는 절에 붙인다 → 신약 범위의 끝 자리만 안다
        recs.append(dict(src='WEB', nt=(NO[bid], c, v, v), ot=(NO[b2], c2, v2, ve),
                         raw=f'{bid} {c}:{v} ← {b2} {c2}:{v2}' + (f'-{ve}' if ve != v2 else ''), web_end=True))
    for nt, ot, kind, anchors, note in HAND.Q:
        recs.append(dict(src='hand', nt=HAND.parse(nt), ot=HAND.parse(ot), raw=f'{nt} ← {ot}',
                         kind=kind, note=note))
    return A, W, recs, rejected


# ─────────────────────────── 7~11 검증·합치기·나누기 ───────────────────────────
def overlap(a1, a2, b1, b2, slack=0):
    return a1 <= b2 + slack and b1 <= a2 + slack


def build(rows_a, rows_w, recs, rejected0):
    review = []        # 검토용 CSV 행
    rejected = list(rejected0)
    good = []
    for r in recs:
        nb, nc, n1, n2 = r['nt']
        ob, oc, o1, o2 = r['ot']
        why = None
        if nb < NT0 and ob < NT0:
            why = '구약 → 구약 (이번 기능 범위 밖)'
        elif nb >= NT0 and ob >= NT0:
            why = '신약 → 신약 (이번 기능 범위 밖)'
        elif nb < NT0 <= ob:
            why = '방향이 거꾸로(구약이 신약을 인용)'
        elif not exists(nb, nc, n1, n2):
            why = f'신약 자리가 앱 본문(KJV 체계)에 없음'
        elif not exists(ob, oc, o1, o2):
            why = f'구약 자리가 앱 본문(KJV 체계)에 없음'
        if why:
            rejected.append((r['src'], r['raw'], why))
        else:
            good.append(r)

    # 8 같은 인용 합치기: 신약 범위가 겹치거나 맞닿고(WEB 은 끝 절만 알므로 범위 안에 들면) 구약이 같은 장에서 겹치는 기록
    clusters = []
    for r in good:
        nb, nc, n1, n2 = r['nt']
        ob, oc, o1, o2 = r['ot']
        hit = None
        for cl in clusters:
            if cl['nb'] != nb or cl['nc'] != nc or cl['ob'] != ob or cl['oc'] != oc:
                continue
            # 구약도 맞닿으면 같은 인용으로 본다 (행 8:32→사 53:7, 행 8:33→사 53:8 을 절마다 적은 자료)
            if not overlap(cl['o1'], cl['o2'], o1, o2, slack=1):
                continue
            if r.get('web_end'):
                ok = cl['n1'] <= n2 <= cl['n2'] + 0
            else:
                ok = overlap(cl['n1'], cl['n2'], n1, n2, slack=1)
            if ok:
                hit = cl
                break
        if hit is None:
            hit = dict(nb=nb, nc=nc, ob=ob, oc=oc, n1=n1, n2=n2, o1=o1, o2=o2, recs=[])
            clusters.append(hit)
        if not r.get('web_end'):
            hit['n1'], hit['n2'] = min(hit['n1'], n1), max(hit['n2'], n2)
        hit['o1'], hit['o2'] = min(hit['o1'], o1), max(hit['o2'], o2)
        hit['recs'].append(r)
    # WEB 기록만으로 시작된 묶음(신약 범위가 끝 절 하나)은 뒤늦게 다른 기록과 겹칠 수 있다 → 한 번 더 합친다
    merged = []
    for cl in clusters:
        tgt = None
        for m in merged:
            if (m['nb'], m['nc'], m['ob'], m['oc']) == (cl['nb'], cl['nc'], cl['ob'], cl['oc']) and \
               overlap(m['o1'], m['o2'], cl['o1'], cl['o2'], slack=1) and overlap(m['n1'], m['n2'], cl['n1'], cl['n2'], slack=1):
                tgt = m
                break
        if tgt:
            tgt['recs'] += cl['recs']
            tgt['n1'], tgt['n2'] = min(tgt['n1'], cl['n1']), max(tgt['n2'], cl['n2'])
            tgt['o1'], tgt['o2'] = min(tgt['o1'], cl['o1']), max(tgt['o2'], cl['o2'])
        else:
            merged.append(cl)
    clusters = merged

    # 9~10 출처 비교·범위 정하기·상태
    for cl in clusters:
        srcs = sorted({r['src'] for r in cl['recs']})
        cl['srcs'] = srcs
        hand = [r for r in cl['recs'] if r['src'] == 'hand']
        nt = (cl['nb'], cl['nc'], cl['n1'], cl['n2'])
        # 구약 범위 후보: 각 출처가 말한 범위 + 합친 범위. 본문 대조에서 분명한 절을 모두 담는 가장 좁은 것을 고른다.
        if hand:
            h = hand[0]
            cl['n1'], cl['n2'] = h['nt'][2], h['nt'][3]
            cl['o1'], cl['o2'] = h['ot'][2], h['ot'][3]
            nt = (cl['nb'], cl['nc'], cl['n1'], cl['n2'])
        cand = sorted({(r['ot'][2], r['ot'][3]) for r in cl['recs'] if r['src'] != 'WEB' or True} |
                      {(cl['o1'], cl['o2'])}, key=lambda x: (x[1] - x[0], x))
        full = verse_scores(nt, (cl['ob'], cl['oc'], cl['o1'], cl['o2']))
        strong_vs = [s[0] for s in full if strong(s)]
        ranges_said = {(r['ot'][2], r['ot'][3]) for r in cl['recs'] if r['src'] != 'hand'}
        cl['range_note'] = ''
        if not hand and len(ranges_said) > 1:
            pick = None
            if strong_vs:
                for a, b in cand:
                    if a <= min(strong_vs) and max(strong_vs) <= b:
                        pick = (a, b)
                        break
            if pick and pick != (cl['o1'], cl['o2']):
                cl['range_note'] = (f"출처마다 구약 범위가 달라({', '.join(f'{a}-{b}' if a != b else str(a) for a, b in sorted(ranges_said))}) "
                                    f"본문 대조로 {pick[0]}" + (f'-{pick[1]}' if pick[1] != pick[0] else '') + ' 로 정함')
                cl['o1'], cl['o2'] = pick
            elif pick:
                cl['range_note'] = '출처마다 구약 범위가 달랐으나 본문 대조로 넓은 쪽이 맞음'
            else:
                cl['range_disputed'] = True
        cl['scores'] = verse_scores(nt, (cl['ob'], cl['oc'], cl['o1'], cl['o2']))
        cl['text_ok'] = text_pass(cl['scores'])
        quote_src = {'kalvesmaki', 'WEB'} & set(srcs)
        if hand:
            st, method, human, why = 'verified', 'human', True, ''
        elif cl.get('range_disputed'):
            st, method, human, why = 'disputed', 'source_compare', False, '출처마다 범위가 다르고 본문 대조로도 정하지 못함'
        elif cl['text_ok'] and quote_src:
            st, method, human, why = 'verified', 'text_comparison', False, ''
        elif len(srcs) >= 2 and not cl['text_ok']:
            st, method, human, why = 'corroborated', 'source_compare', False, \
                '두 출처 이상이지만 KJV 본문끼리 말이 충분히 겹치지 않음(칠십인역 인용·의역일 수 있음)'
        elif cl['text_ok']:
            st, method, human, why = 'needs_review', 'text_comparison', False, \
                'bible-researcher.com 하나뿐(그 표는 암시까지 담는다) — 본문은 겹침'
        else:
            st, method, human, why = 'needs_review', 'source_only', False, '출처 하나뿐이고 본문끼리 말이 겹치지 않음 — 암시 후보'
        cl.update(status=st, method=method, human=human, why=why)
        cl['type'] = 'allusion' if (st == 'needs_review' and method == 'source_only') else 'direct_quote'
        if hand:   # 손 목록에 적은 차례(히 1:5 는 시편을 먼저, 사무엘을 나중에 인용한다)를 지킨다
            cl['hand_ord'] = min(HAND_ORD.get((r['nt'], r['ot']), 999) for r in hand)
        k = hand[0]['kind'] if hand else 'd'
        cl['kind'] = k
        cl['note'] = hand[0]['note'] if hand else ''

    # 같은 신약 단락(범위가 겹침)에 검증된 구약 출처가 여럿이면 복합 인용으로 묶는다.
    # 단, 출처 하나에서만 온 것이 다른 출처 여럿이 받치는 것과 같은 단락에 있으면 검토로 돌린다
    # (예: 마 22:37 에 kalvesmaki 만 신 10:12·30:6 을 더 적었다 — 같은 말이 되풀이된 평행 구절일 수 있다).
    ver = [cl for cl in clusters if cl['status'] == 'verified']
    groups = []
    for cl in sorted(ver, key=lambda c: (c['nb'], c['nc'], c['n1'])):
        g = None
        for gg in groups:
            if any(o['nb'] == cl['nb'] and o['nc'] == cl['nc'] and overlap(o['n1'], o['n2'], cl['n1'], cl['n2']) for o in gg):
                g = gg
                break
        if g is None:
            groups.append([cl])
        else:
            g.append(cl)
    for g in groups:
        if len(g) > 1:
            best = max(len(c['srcs']) for c in g)
            if best >= 2:
                for c in g:
                    if len(c['srcs']) == 1 and not c['human']:
                        c.update(status='needs_review', why='같은 신약 구절에 더 많은 출처가 받치는 구약 본문이 있음 — 보조 출처 하나뿐')
    # 다시 묶기
    ver = [cl for cl in clusters if cl['status'] == 'verified']
    unit = 0
    groups = []
    for cl in sorted(ver, key=lambda c: (c['nb'], c['nc'], c['n1'], c['ob'], c['oc'], c['o1'])):
        g = None
        for gg in groups:
            if any(o['nb'] == cl['nb'] and o['nc'] == cl['nc'] and overlap(o['n1'], o['n2'], cl['n1'], cl['n2']) for o in gg):
                g = gg
                break
        if g is None:
            groups.append([cl])
        else:
            g.append(cl)
    for g in groups:
        unit += 1
        for c in g:
            c['unit'] = unit
            if len(g) > 1:
                c['type'] = 'composite_quote'
    return clusters, rejected, groups


# ─────────────────────────── 12~14 결과 ───────────────────────────
def ref_s(b, c, v1, v2, ko=False):
    nm = KO_ABBR[b] if ko else BK[b]
    return f'{nm} {c}:{v1}' + (f'-{v2}' if v2 != v1 else '')


def main():
    if '--fetch' in sys.argv:
        fetch()
    srcmeta = json.load(open(os.path.join(DATA, 'SOURCES.json'), encoding='utf-8'))
    A, W, recs, rej0 = load_sources()
    clusters, rejected, groups = build(A, W, recs, rej0)

    # 앱 자료: 검증된 것만. 기록 = [신약책,장,절1,절2, 구약책,장,절1,절2, 성격, 설명, 설명 번역, 단락 번호, 출처 비트, 사람 확인]
    order = sorted([c for c in clusters if c['status'] == 'verified'],
                   key=lambda c: (c['nb'], c['nc'], c['n1'], c['unit'], c.get('hand_ord', 999), c['ob'], c['oc'], c['o1']))
    q = []
    for c in order:
        bits = sum(SRC_BITS[s] for s in c['srcs'])
        note = c['note'] or ''
        q.append([c['nb'], c['nc'], c['n1'], c['n2'], c['ob'], c['oc'], c['o1'], c['o2'], c['kind'],
                  note, HAND.XRN.get(note) if note else None, c['unit'], bits, 1 if c['human'] else 0])
    meta = {'v': 2, 'built': 'tools/build_quotes.py',
            'sources': {k: SRC_LABEL[k] for k in SRC_BITS},
            'bits': SRC_BITS}
    json.dump({'meta': meta, 'q': q}, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))

    # 검토용 CSV — 모든 관계
    os.makedirs(DATA, exist_ok=True)
    with open(CSV_OUT, 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f)
        w.writerow(['인용ID', '신약 책(ID)', '신약 책', '신약 장절', '구약 책(ID)', '구약 책', '구약 장절', '인용 유형', '단락',
                    '데이터 출처', '출처 수', '출처 간 일치', '본문 대조(겹친 내용어/가장 긴 연속)', '검증 상태', '검증 방법',
                    '사람 확인', '앱 탑재', '부분 강조 가능', '범위 메모', '검토 필요 사유'])
        for i, c in enumerate(sorted(clusters, key=lambda c: (c['nb'], c['nc'], c['n1'], c['ob'], c['oc'], c['o1'])), 1):
            c['id'] = f'Q{i:05d}'
            ranges = {(r['nt'][2], r['nt'][3], r['ot'][2], r['ot'][3]) for r in c['recs'] if r['src'] != 'WEB'}
            agree = '일치' if len({(a, b) for _, _, a, b in ranges}) <= 1 else '범위 다름'
            sc = ' '.join(f'{v}:{sh}/{run}' for v, sh, _, run in c['scores'])
            w.writerow([c['id'], BK[c['nb']], KO_NAME[c['nb']], f"{c['nc']}:{c['n1']}" + (f"-{c['n2']}" if c['n2'] != c['n1'] else ''),
                        BK[c['ob']], KO_NAME[c['ob']], f"{c['oc']}:{c['o1']}" + (f"-{c['o2']}" if c['o2'] != c['o1'] else ''),
                        c['type'], c.get('unit', ''), ' · '.join(c['srcs']), len(c['srcs']), agree, sc, c['status'],
                        c['method'], '예' if c['human'] else '아니오', '예' if c['status'] == 'verified' else '아니오',
                        '아니오(절 단위)', c['range_note'], c['why']])
    write_report(srcmeta, A, W, recs, clusters, rejected, groups, q)
    st = Counter(c['status'] for c in clusters)
    print(f'인용 관계 {len(clusters)}개 → 앱에 {len(q)}개 (단락 {len(groups)}, 복합 {sum(1 for g in groups if len(g) > 1)}) · '
          + ' '.join(f'{k} {v}' for k, v in sorted(st.items())) + f' · 제외 {len(rejected)}')
    print(f'  {OUT} {os.path.getsize(OUT):,} 바이트 · {CSV_OUT} · {REPORT}')


def write_report(srcmeta, A, W, recs, clusters, rejected, groups, q):
    st = Counter(c['status'] for c in clusters)
    ver = [c for c in clusters if c['status'] == 'verified']
    comp = [g for g in groups if len(g) > 1]
    by_src = Counter(r['src'] for r in recs)
    nt_books = Counter(KO_NAME[c['nb']] for c in ver)
    ot_books = Counter(KO_NAME[c['ob']] for c in ver)
    nt_units_by_book = Counter(KO_NAME[g[0]['nb']] for g in groups)
    ot_verse = Counter()
    for c in ver:
        for v in range(c['o1'], c['o2'] + 1):
            ot_verse[(c['ob'], c['oc'], v)] += 1
    links = sum((c['n2'] - c['n1'] + 1) * (c['o2'] - c['o1'] + 1) for c in ver)
    rej_why = Counter(w for _, _, w in rejected)
    L = []
    a = L.append
    a('# 구약 인용 성구 — 데이터 검증 보고서\n')
    a(f'만든 날: {datetime.date.today().isoformat()} · 도구: `tools/build_quotes.py` (같은 원자료로 다시 돌리면 같은 결과)\n')
    a('## 원자료와 라이선스\n')
    a('| 자료 | 받은 판 | 라이선스 | 앱 탑재 |\n|---|---|---|---|')
    for s in srcmeta['sources']:
        a(f"| {s['name']} | {s.get('version','')} | {s['license']} | {s['use']} |")
    a('')
    for s in srcmeta['sources']:
        if s.get('caveat'):
            a(f"- **{s['name']}**: {s['caveat']}")
    a('\n## 결과\n')
    a('| 항목 | 결과 |\n|---|---|')
    a(f"| 원본 데이터 수 | A {len(A)}행(range) · WEB 교차참조 {len(W)}개 · 손 검토 {by_src['hand']}개 |")
    a(f"| 출처별 데이터 수 | kalvesmaki {by_src['kalvesmaki']} · bible-researcher {by_src['bible_researcher']} · WEB {by_src['WEB']}(정경 66권 안, 모든 방향. 외경 27개 뺌) · 손 {by_src['hand']} |")
    a(f"| 중복 제거 후 관계 수 | {len(clusters)} (신약 범위·구약 범위가 겹치는 기록을 하나로) |")
    a(f"| 직접 인용 수 (앱) | {sum(1 for c in ver if c['type']=='direct_quote')} |")
    a(f"| 복합 인용 단락 수 (앱) | {len(comp)} (구약 출처 {sum(len(g) for g in comp)}곳) |")
    a(f"| 간접 인용 후보 수 | {sum(1 for c in clusters if c['type']=='allusion')} (앱에 넣지 않음) |")
    a(f"| 검증 완료 수 | {st['verified']} (사람 확인 {sum(1 for c in ver if c['human'])} · 자동 본문 대조 {sum(1 for c in ver if not c['human'])}) |")
    a(f"| 검토 필요 수 | needs_review {st['needs_review']} · corroborated {st['corroborated']} · disputed {st['disputed']} |")
    a(f"| 오류 제외 수 | {len(rejected)} — " + ', '.join(f'{k} {v}' for k, v in rej_why.most_common()) + ' |')
    a(f"| 실제 앱 탑재 수 | 관계 {len(q)} · 인용 단락 {len(groups)} · 개별 장절 연결 {links} |")
    a(f"| 인용에 사용된 구약 책 수 | {len(ot_books)} |")
    a(f"| 구약을 인용한 신약 책 수 | {len(nt_books)} |")
    a('| 언어별 부분 강조 지원 범위 | 없음 — 모든 언어에서 절 단위로만 강조한다(아래 「부분 강조」 참고) |')
    a(f"| 추가 DB 용량 | xref.json {os.path.getsize(OUT):,} 바이트 (이전 손 목록만일 때 2,948) |")
    a('| 앱 용량 증가량 | 위 파일 증가분과 같음. 코드 증가는 커밋 차이 참고 |')
    a('| 검색 성능 | 장을 열 때 한 번 읽어 신약→기록, 구약→기록 두 찾기표를 만든다. 절마다는 표 한 번 찾기 |')
    a('| 라이선스 미확인 자료 | kalvesmaki.com·bible-researcher.com 원 표(A 를 거쳐서만 씀), CrossWire QuotingPassages(받지 못함) |')
    a('\n## 가장 많이 인용한 신약 책 (인용 단락 / 관계)\n')
    a('| 책 | 단락 | 관계 |\n|---|---|---|')
    for b, n in nt_units_by_book.most_common(10):
        a(f'| {b} | {n} | {nt_books[b]} |')
    a('\n## 신약에서 가장 많이 인용된 구약 책 (관계)\n')
    a('| 책 | 관계 |\n|---|---|')
    for b, n in ot_books.most_common(10):
        a(f'| {b} | {n} |')
    a('\n## 신약에서 가장 많이 인용된 구약 구절 (그 절을 담은 관계 수)\n')
    a('| 구절 | 관계 |\n|---|---|')
    for (b, c, v), n in ot_verse.most_common(12):
        a(f'| {KO_NAME[b]} {c}:{v} | {n} |')
    a('\n## 필수 사례\n')
    a('| 신약 | 구약 | 앱 | 상태 | 출처 | 메모 |\n|---|---|---|---|---|---|')
    for nt, ot in MUST:
        nb, nc, n1, n2 = HAND.parse(nt)
        ob, oc, o1, o2 = HAND.parse(ot)
        hit = [c for c in clusters if c['nb'] == nb and c['nc'] == nc and overlap(c['n1'], c['n2'], n1, n2)
               and c['ob'] == ob and c['oc'] == oc and overlap(c['o1'], c['o2'], o1, o2)]
        if not hit:
            a(f'| {nt} | {ot} | — | 원자료에 없음 | | |')
            continue
        c = hit[0]
        a(f"| {nt} | {ot} | {ref_s(c['nb'],c['nc'],c['n1'],c['n2'])} ← {ref_s(c['ob'],c['oc'],c['o1'],c['o2'])} | {c['status']} ({c['type']}) | "
          f"{' · '.join(c['srcs'])} | {c['range_note'] or c['why']} |")
    a('\n## 복합 인용 단락\n')
    a('평행 본문 표시(=)는 구약 출처끼리 KJV 에서 6낱말 이상 이어서 같은 경우 — 서로 다른 말을 엮은 것이 아니라 같은 말이 두 곳에 있는 것(십계명 등)일 수 있다.\n')
    def otw(c):
        return words(' '.join(text(c['ob'])[c['oc'] - 1][c['o1'] - 1:c['o2']]))
    npar = 0
    for g in comp:
        par = any(longest_run(otw(x), otw(y)) >= 6 for i, x in enumerate(g) for y in g[i + 1:])
        npar += par
        a(f"- {ref_s(g[0]['nb'],g[0]['nc'],min(c['n1'] for c in g),max(c['n2'] for c in g),True)}: "
          + ', '.join(ref_s(c['ob'], c['oc'], c['o1'], c['o2'], True) for c in g) + (' (=)' if par else ''))
    a(f'\n복합 단락 {len(comp)}개 중 평행 본문이 섞인 것 {npar}개.')
    a('\n## 사람이 확인해야 할 것\n')
    a('- **라이선스**: 저장소 A 는 DB 를 퍼블릭 도메인으로 선언하고 "창작물이 아닌 사실 자료"라고 밝힌다. 그러나 그 기록을 뽑아 온 '
      'kalvesmaki.com·bible-researcher.com 의 표(어떤 구절을 인용으로 골랐는지의 선택)에 원 작성자의 권리가 남는지는 이 도구로 판단할 수 없다. '
      '앱에 넣은 것은 장·절 연결 정보뿐이고 두 사이트의 번역문·설명문·표는 하나도 옮기지 않았다. 유료 판을 내기 전에 확인을 권한다.')
    a(f"- **needs_review {st['needs_review']}개, corroborated {st['corroborated']}개, disputed {st['disputed']}개**: `review.csv` 에서 '검토 필요 사유' 로 걸러 볼 수 있다. "
      '사람이 보고 맞으면 `tools/build_xref.py` 의 손 목록(Q)에 옮겨 적으면 verified 로 들어간다.')
    a('- **자동 검증의 한계**: verified 중 사람이 보지 않은 것은 원자료(kalvesmaki 또는 WEB) + KJV 본문 낱말 대조(공통 연속 4낱말, 또는 3낱말+내용어 3개)를 '
      '통과한 것이다. 칠십인역을 따른 인용처럼 KJV 구약과 말이 다른 곳은 대조에서 떨어져 corroborated 로 남는다.')
    a('- **부분 강조**: 신약 절 안에서 인용 도입부("기록되었으되")와 인용문을 가르는 위치 자료는 원자료에 없다. '
      '영어 위치를 다른 언어에 옮겨 쓰지 않는다는 원칙에 따라, 이번에는 절 단위 강조만 넣었다. 자료 구조는 따로 둘 수 있게 비워 두었다.')
    a('- **칠십인역**: 앱에 칠십인역 본문이 없다. 손 목록의 칠십인역 설명(성격 g)은 그대로 두었고, 본문 추가는 라이선스 확인 뒤 따로 할 일이다.')
    a('- **받지 못한 자료**: CrossWire QuotingPassages, ebible.org 원본은 작업 환경의 네트워크에서 닿지 않았다(403). '
      'WEB 은 같은 퍼블릭 도메인 본문을 담은 open-bibles 저장소 판으로 대신했다. kalvesmaki.com·bible-researcher.com 원 페이지도 '
      '직접 받지 않았고 A 에 담긴 것만 썼다 — 그래서 이 둘과 A 는 독립된 검증 출처로 세지 않았다.')
    a('\n## 제외한 기록 (앞 30개)\n')
    for s, raw, why in rejected[:30]:
        a(f'- {s}: {raw} — {why}')
    open(REPORT, 'w', encoding='utf-8').write('\n'.join(L) + '\n')


MUST = [('MAT 1:23', 'ISA 7:14'), ('MAT 2:15', 'HOS 11:1'), ('MAT 3:3', 'ISA 40:3'), ('MAT 4:4', 'DEU 8:3'),
        ('MAT 4:7', 'DEU 6:16'), ('MAT 4:10', 'DEU 6:13'), ('LUK 3:4-6', 'ISA 40:3-5'), ('MAT 12:18-21', 'ISA 42:1-4'),
        ('MAT 22:37', 'DEU 6:5'), ('MAT 22:39', 'LEV 19:18'), ('ACT 8:32-33', 'ISA 53:7-8'), ('ROM 4:3', 'GEN 15:6'),
        ('GAL 3:6', 'GEN 15:6'), ('HEB 8:8-12', 'JER 31:31-34'), ('HEB 10:5-7', 'PSA 40:6-8'),
        ('MRK 1:2', 'MAL 3:1'), ('MRK 1:2', 'EXO 23:20'), ('MRK 1:3', 'ISA 40:3')]

if __name__ == '__main__':
    main()
