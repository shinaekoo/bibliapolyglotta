# -*- coding: utf-8 -*-
"""신약 원어 본문을 공인본문(Textus Receptus, 스크리브너 1894) 낱말로 바로잡는다.

  python3 tools/fix_tr.py STEP_DIR [--dry]
  STEP_DIR 는 github.com/STEPBible/STEPBible-Data 저장소 꼭대기 (안의 폴더를 모두 뒤진다)

왜 필요한가
-----------
build_original.py 는 TAGNT 에서 유형 표시에 K/k 가 들어 있는 낱말을 공인본문으로 보고 담는다.
그런데 'N(K)O'·'N(k)O' 처럼 **괄호 속 K** 는 "공인본문은 이 자리에 다른 낱말(또는 다른 꼴)을
쓴다"는 뜻이다. 그 다른 낱말은 '뜻 이문(Meaning variants)' 칸에 'in: …TR…' 로 적혀 있는데,
build_original.py 는 철자 이문 칸만 보고 이 칸은 보지 않아서 NA28 낱말이 그대로 들어갔다.
대표적인 예가 요 1:18 — 공인본문은 μονογενὴς υἱὸς(아들)인데 앱에는 θεὸς(하나님)가 들어 있었다.

이 도구는 정렬 전체를 다시 만들지 않고, 그런 낱말이 있는 절만 고친다.
  - al{책}.json 의 or(원어 본문)·ow(낱말 정보)를 공인본문 낱말로 바꾸고
  - og(간이 사전)에 새로 생긴 Strong 번호를 더하고
  - v[장][절].or (원어 ↔ KJV 연결)의 번호를 낱말 수 변화에 맞춰 옮긴다.
    Strong 번호가 같으면(꼴만 다름) 원래 연결을 그대로 두고, 번호가 다르면 옛 연결을 지운 뒤
    이문의 영어 풀이와 KJV 낱말이 맞는 것이 하나뿐일 때만 새로 잇는다.

공인본문의 어순 차이(편집본 칸의 'TR»1' 같은 것)는 이 도구가 다루지 않는다.
절의 현재 원어 본문이 TAGNT 로 다시 만든 것과 다르면 그 절은 건드리지 않고 알린다.

al*.json 의 v·ow 는 0 부터 센다 (v[0][0] 이 1장 1절).
"""
import json, os, re, sys, glob, unicodedata
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, '..')
D = os.path.join(R, 'web', 'data') + '/'
STEP = sys.argv[1]
DRY = '--dry' in sys.argv

SC = 'Gen Exo Lev Num Deu Jos Jdg Rut 1Sa 2Sa 1Ki 2Ki 1Ch 2Ch Ezr Neh Est Job Psa Pro Ecc Sng Isa Jer Lam Ezk Dan Hos Jol Amo Oba Jon Mic Nam Hab Zep Hag Zec Mal Mat Mrk Luk Jhn Act Rom 1Co 2Co Gal Eph Php Col 1Th 2Th 1Ti 2Ti Tit Phm Heb Jas 1Pe 2Pe 1Jn 2Jn 3Jn Jud Rev'.split()
BI = {c: i for i, c in enumerate(SC)}
REF = re.compile(r'^([1-3]?[A-Z][a-z]{1,2})\.(\d+)\.(\d+)(?:\(([\d.]+)\))?(?:\[([\d.]+)\])?(?:\{([\d.]+)\})?#(\d+)=([^\t]+)\t')
# 뜻 이문 한 덩어리: 그리스어 (t=음역) 영어풀이 - G번호=문법 [+ G번호=문법 …] in: 편집본들
VAR = re.compile(r'\s*(.+?)\s+\([Tt]=([^)]*)\)\s+(.*?)\s+-\s+((?:G\d+[A-Za-z]?=\S+)(?:\s*\+\s*G\d+[A-Za-z]?=\S+)*)\s+in:\s*([^;]+)')
ARTICLE = {'ο', 'η', 'το', 'του', 'της', 'τω', 'τη', 'τον', 'την', 'οι', 'αι', 'τα', 'των', 'τοις', 'ταις', 'τους', 'τας'}


# 낱말 끊기는 tools/wordrule.py 하나만 쓴다 (앱의 WORD 와 같다). 원어 낱말 번호와
# KJV 낱말 번호 모두 이것으로 센다 — KJV 의 Pharaoh’s 는 한 낱말이다.
sys.path.insert(0, HERE)
from wordrule import toks as tokens


def plain(w):
    # 악센트를 뗀 소문자 — 관사인지 알아볼 때만 쓴다
    return ''.join(ch for ch in unicodedata.normalize('NFD', w.lower()) if unicodedata.category(ch) != 'Mn')


def snum(s):
    m = re.match(r'([HG])0*(\d+)', s or '')
    return f'{m.group(1)}{m.group(2)}' if m else None


# ---- 간이 사전 (build_original.py 와 같은 방식) ----
LEX = {}
_lx = [f for f in glob.glob(os.path.join(STEP, '**', 'TBESG*.txt'), recursive=True) if 'Older' not in f]
if not _lx: raise SystemExit('TBESG 사전 파일을 찾지 못했다 — STEP_DIR 에 STEPBible-Data 저장소 꼭대기를 주세요')
for f in _lx[:1]:
    for line in open(f, encoding='utf-8-sig'):
        x = line.rstrip('\n').split('\t')
        if len(x) < 8 or not re.match(r'^G\d{4}', x[0]): continue
        ds = x[1].split('=')[0].strip()
        if not re.match(r'^G\d', ds): continue
        d = re.sub(r'<[^>]+>', ' ', x[7]); d = re.sub(r'\s+', ' ', d).strip()
        if len(d) > 220: d = d[:220].rsplit(' ', 1)[0] + '…'
        LEX[ds] = [x[3], x[4], x[6], d]


def lex(ds):
    if ds in LEX: return LEX[ds]
    b = re.match(r'G\d+', ds)
    if b:
        base = b.group(0)
        if base in LEX: return LEX[base]
        for k in LEX:
            if k.startswith(base) and not k[len(base):len(base) + 1].isdigit(): return LEX[k]
    return None


# ---- TAGNT 읽기: build_original.py 와 똑같이 담되, 공인본문 이문도 함께 챙긴다 ----
files = sorted(glob.glob(os.path.join(STEP, '**', 'TAGNT*.txt'), recursive=True))
files = [f for f in files if 'Older' not in f] or files
verses = defaultdict(list)   # (책, 장, 절) -> [낱말]  낱말 = dict(g, ds, gram, tr, var)
for f in files:
    for line in open(f, encoding='utf-8-sig'):
        m = REF.match(line)
        if not m or not re.search('[Kk]', m.group(8)): continue
        x = line.rstrip('\n').split('\t')
        g, tr = (re.match(r'(.*?)\s*\((.*)\)\s*$', x[1]) or re.match(r'(.*)()', x[1])).groups()
        ds, gram = (x[3].split('=') + [''])[:2]
        for seg in (x[7] if len(x) > 7 else '').split(';'):
            if ':' in seg and re.search(r'(^|[+\s])TR([+\s:]|$)', seg.split(':')[0]):
                tw = seg.split(':', 1)[1].strip()
                if tw: g = tw + re.sub(r'^[^\W\d_]*', '', g.strip()) if re.match(r'[^\W\d_]', tw) else g
        var = None
        if re.search(r'\([Kk]\)', m.group(8)):
            for vm in VAR.finditer(x[6] if len(x) > 6 else ''):
                if re.search(r'(^|\+)TR(»\d+)?(\+|$)', vm.group(5).strip()):
                    var = vm.groups(); break
        c, v = m.group(2), m.group(3)
        if m.group(5): c, v = m.group(5).split('.')
        if m.group(1) in BI:
            verses[(BI[m.group(1)], int(c), int(v))].append(dict(
                g=re.sub(r'[¶¬\[\]]', '', g).strip(), ds=ds.strip(), gram=gram.strip(),
                tr=tr.replace(' ', ''), var=var, en=x[2]))


def ow_entry(ds, gram, tr):
    return '|'.join([ds.replace(' ', ''), gram.replace(' ', ''), tr.replace('|', '').replace(' ', '')])


def replace(w):
    """공인본문 이문을 낱말 목록으로 바꾼다. 여러 낱말이면 Strong 번호를 낱말마다 나눠 준다."""
    gk, tl, eng, tags, _ed = w['var']
    # 원래 낱말 뒤에 붙은 문장부호(· , . ;)는 그대로 살린다
    # (생략 부호 ᾽ ’ 는 낱말의 일부라 옮기지 않는다 — ἐπ᾽ → ἐν 이 ἐν᾽ 이 되면 안 된다)
    punct = ''
    for ch in reversed(w['g']):
        if unicodedata.category(ch).startswith('P') and ch not in '᾽’\'': punct = ch + punct
        else: break
    parts = [t for t in gk.split() if t]
    tls = tl.split()
    tg = [t.strip().split('=') for t in tags.split('+')]
    out = []
    if len(parts) == len(tg) and len(parts) > 1:
        # 이문 칸의 번호 순서는 낱말 순서와 다를 때가 있다 (ὁμοιώσω αὐτὸν - G0846 + G3666).
        # 관사는 관사 번호(G3588)에, 나머지는 사전형과 앞글자가 가장 길게 겹치는 번호에 준다.
        def score(p, t):
            if t[0].startswith('G3588'): return 100 if plain(p) in ARTICLE else -1
            lm = plain((lex(t[0]) or [''])[0]); pw = plain(p); n = 0
            while n < min(len(lm), len(pw)) and lm[n] == pw[n]: n += 1
            return n
        cand = sorted(((score(p, t), i, j) for i, p in enumerate(parts) for j, t in enumerate(tg)), reverse=True)
        got, used = {}, set()
        for _s, i, j in cand:
            if i not in got and j not in used: got[i] = j; used.add(j)
        for k, p in enumerate(parts):
            t = tg[got[k]]
            out.append(dict(g=p, ds=t[0], gram=t[1], tr=tls[k] if k < len(tls) else tl, en=eng))
    else:
        # 낱말 수와 번호 수가 다르면(καίτοιγε = 셋을 한 낱말로) 첫 번호를 쓴다
        main = next((t for t in tg if not t[0].startswith('G3588')), tg[0])
        for k, p in enumerate(parts):
            out.append(dict(g=p, ds=main[0], gram=main[1], tr=tls[k] if k < len(tls) and len(tls) == len(parts) else tl, en=eng))
    if out and punct and not out[-1]['g'].endswith(punct):
        out[-1]['g'] += punct
    return out


def grave(w):
    """끝음절에 예음이 있고 뒤에 문장부호가 없으면 억음으로 바꾼다 (υἱός → υἱὸς)."""
    if not w or not unicodedata.category(w[-1]).startswith('L'): return w
    d = unicodedata.normalize('NFD', w)
    vow = 'αεηιουωΑΕΗΙΟΥΩ'
    last = max((i for i, ch in enumerate(d) if ch in vow), default=-1)
    if last < 0: return w
    j = last + 1
    while j < len(d) and unicodedata.category(d[j]) == 'Mn':
        if d[j] == '\u0301': return unicodedata.normalize('NFC', d[:j] + '\u0300' + d[j + 1:])
        j += 1
    return w


def stem(w):
    w = w.lower()
    for suf in ('eth', 'est', 'ed', 'es', 's'):
        if len(w) > len(suf) + 2 and w.endswith(suf): return w[:-len(suf)]
    return w


STOP = {'the', 'a', 'an', 'of', 'to', 'and', 'in', 'is', 'be', 'he', 'it', 'that', 'this'}


def gloss_match(eng, ew, taken):
    """이문의 영어 풀이와 맞는 KJV 낱말 번호. 하나뿐일 때만 돌려준다."""
    gs = {stem(t) for t in re.findall(r'[A-Za-z]+', re.sub(r'\[.*?\]|<.*?>', ' ', eng)) if t.lower() not in STOP}
    if not gs: return []
    hit = [j for j, t in enumerate(ew) if stem(t) in gs and j not in taken]
    return hit if len(hit) == 1 else []


changed, skipped, log = 0, [], []
ognew = defaultdict(set)
by_book = defaultdict(list)
for key, ws in verses.items():
    if any(w['var'] for w in ws): by_book[key[0]].append(key)

for b in sorted(by_book):
    alf = f'{D}al{b:02d}.json'
    al = json.load(open(alf, encoding='utf-8'))
    en = json.load(open(os.path.join(R, 'text', f'en{b:02d}.json'), encoding='utf-8'))
    for (_b, c, v) in sorted(by_book[b]):
        ws = [w for w in verses[(b, c, v)] if tokens(w['g'])]
        try:
            cur = al['or'][c - 1][v - 1]
        except IndexError:
            skipped.append(f'{SC[b]} {c}:{v} (자리가 없음)'); continue
        old_text = ' '.join(w['g'] for w in ws)
        if old_text != cur:
            if ' '.join(tokens(old_text)) != ' '.join(tokens(cur)):
                skipped.append(f'{SC[b]} {c}:{v} (현재 본문이 TAGNT 와 다름)'); continue
        # 옛 낱말 → 화면 낱말 번호
        pos, ti = [], 0
        for w in ws:
            n = len(tokens(w['g'])); pos.append(list(range(ti, ti + n))); ti += n
        # 새 낱말 목록과, 옛 화면 번호 → 새 화면 번호 표
        new_ws, remap, fresh, ti = [], {}, [], 0
        for w, p in zip(ws, pos):
            if not w['var']:
                n = len(tokens(w['g']))
                for k, t in enumerate(p): remap[t] = ti + k
                new_ws.append(w); ti += n; continue
            reps = replace(w)
            same = len(reps) == 1 and snum(reps[0]['ds']) == snum(w['ds']) and len(tokens(reps[0]['g'])) == len(p)
            for r in reps:
                n = len(tokens(r['g']))
                if same:
                    for k, t in enumerate(p): remap[t] = ti + k
                else:
                    fresh.append((list(range(ti, ti + n)), r['en']))
                new_ws.append(r); ti += n
            log.append(f"{SC[b]} {c}:{v}  {w['g']} ({w['ds']}) → {' '.join(r['g'] for r in reps)} ({' '.join(r['ds'] for r in reps)})")
        # 이문 칸은 낱말을 따로 떼어 적어서 끝음절 예음(´)이 그대로다. 문장 속에서는 뒤에
        # 낱말이 이어지고 문장부호가 없으면 억음(`)으로 쓰는 것이 인쇄본(스크리브너)의 표기다.
        for k, w in enumerate(new_ws):
            if w.get('en') is not None and 'var' not in w and k + 1 < len(new_ws):
                w['g'] = grave(w['g'])
        text = ' '.join(w['g'] for w in new_ws)
        ow = ' '.join(ow_entry(w['ds'], w['gram'], w['tr']) for w in new_ws for _ in tokens(w['g']))
        assert len(ow.split(' ')) == len(tokens(text)), (b, c, v)
        rec = al['v'][c - 1][v - 1]
        old = rec.get('or') or []
        pr = set()
        for i in range(0, len(old) - 1, 2):
            if old[i] in remap: pr.add((remap[old[i]], old[i + 1]))
        ew = tokens(en[c - 1][v - 1] or '')
        taken = {e for _o, e in pr}
        for toks, eng in fresh:
            for e in gloss_match(eng, ew, taken):
                for t in toks: pr.add((t, e))
        pr = [n for p in sorted(pr) for n in p]
        if pr: rec['or'] = pr
        else: rec.pop('or', None)
        al['or'][c - 1][v - 1] = text
        al['ow'][c - 1][v - 1] = ow
        for w in new_ws:
            if w['ds'] not in al['og'] and lex(w['ds']): al['og'][w['ds']] = lex(w['ds'])
        changed += 1
    if not DRY:
        json.dump(al, open(alf, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))

os.makedirs(os.path.join(HERE, 'data'), exist_ok=True)
open(os.path.join(HERE, 'data', 'fix_tr.log'), 'w', encoding='utf-8').write('\n'.join(log + ['', '건너뜀:'] + skipped) + '\n')
print(f'고친 절 {changed}, 바꾼 낱말 {len(log)}, 건너뛴 절 {len(skipped)}' + (' (--dry: 쓰지 않음)' if DRY else ''))
for s in skipped[:15]: print('  건너뜀', s)
