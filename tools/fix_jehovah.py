"""Jehovah 합성 이름(여호와이레·여호와닛시·여호와살롬)을 번역마다 직접 잇는다.
tools/align_original.py로 정렬을 다시 만든 뒤에 이어서 실행한다.  usage: python3 tools/fix_jehovah.py"""
import json, os
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'web', 'data') + '/'
# (책, 장, 절): {언어: (지울 연결, 더할 연결)}  연결 = (그 번역 낱말 위치, KJV 낱말 위치)
FIX = {
 (0, 22, 14): {'ko': ([], [(4, 8), (4, 9)]), 'zh': ([], [(5, 8), (5, 9)]), 'la': ([], [(4, 8), (5, 9)]),
               'de': ([], [(5, 8), (6, 8), (7, 9)]), 'fr': ([], [(8, 8), (9, 9)])},
 (1, 17, 15): {'ko': ([(3, 5)], [(5, 11), (6, 12)]), 'zh': ([], [(5, 11), (5, 12)]),
               'la': ([(7, 7), (8, 11)], [(7, 11), (8, 12), (9, 12)]),
               'de': ([], [(8, 11), (9, 11), (10, 12), (11, 12), (12, 12)]), 'fr': ([], [(9, 11), (10, 11), (11, 12), (12, 12)])},
 (6, 6, 24): {'ko': ([(7, 8)], [(7, 12), (8, 13)]), 'zh': ([], [(7, 12), (7, 13)]),
              'la': ([(8, 8)], [(8, 12), (9, 13)]),
              'de': ([(11, 7), (12, 8)], [(11, 12), (12, 12), (13, 13), (14, 13), (15, 13)]),
              'fr': ([(13, 8), (13, 11), (14, 8)], [(13, 12), (14, 12), (15, 13)])},
}
# 스페인어·이탈리아어·러시아어·일본어: 이 KJV 낱말들에 걸린 연결을 지우고 아래 연결만 남긴다
NEW = {
 (0, 22, 14): {'es': [(8, 8), (9, 9)], 'it': [(7, 8), (8, 9)], 'ru': [(6, 8), (7, 9)], 'ja': [(4, 8), (5, 9)]},
 (1, 17, 15): {'es': [(9, 11), (10, 12)], 'it': [(9, 11), (10, 11), (13, 12), (14, 12)], 'ru': [(8, 11), (9, 12)], 'ja': [(6, 11), (7, 12), (8, 12)]},
 (6, 6, 24): {'es': [(10, 12), (11, 13)], 'it': [(11, 12), (12, 12), (13, 13)], 'ru': [(9, 12), (10, 13)], 'ja': [(7, 12), (8, 13)]},
}
for k, langs in NEW.items():
    for l, add in langs.items():
        FIX.setdefault(k, {})[l] = (('en', {j for _, j in add}), add)
# 합성 이름이 KJV 에서 엔대시로 이어진 한 낱말이 되면서(Jehovah–jireh,
# JEHOVAH–nissi, Jehovah–shalom) 위 표의 두 번째 번호가 갈 곳을 잃었다.
# 창 22:14 의 9 는 'as', 삿 6:24 의 13 은 'unto' 를 가리키고, 출 17:15 의
# 12 는 아예 낱말 수를 넘는다. 번호를 합성 이름 한 자리로 모은다.
REMAP = {(0, 22, 14): {9: 8}, (1, 17, 15): {12: 11}, (6, 6, 24): {13: 12}}
for key, mp in REMAP.items():
    for l, (rm, add) in FIX.get(key, {}).items():
        add = sorted({(i, mp.get(j, j)) for i, j in add})
        if isinstance(rm, tuple):
            rm = (rm[0], {mp.get(j, j) for j in rm[1]})
        else:
            rm = [(i, mp.get(j, j)) for i, j in rm]
        FIX[key][l] = (rm, add)

for b in sorted({k[0] for k in FIX}):
    f = f'{D}al{b:02d}.json'; al = json.load(open(f))
    for (bb, c, v), langs in FIX.items():
        if bb != b: continue
        rec = al['v'][c-1][v-1]
        for l, (rm, add) in langs.items():
            p = rec.get(l, []); s = {(p[i], p[i+1]) for i in range(0, len(p), 2)}
            if isinstance(rm, tuple): rm = {x for x in s if x[1] in rm[1] or x[0] in {i for i, _ in add}}
            s = (s - set(rm)) | set(add)
            rec[l] = [n for x in sorted(s) for n in x]
    json.dump(al, open(f, 'w'), separators=(',', ':'))
print('fixed', len(FIX))


# ──────────────────────────────────────────────────────────────────────────
# 여호와 ↔ LORD 를 기계적으로 잇는다.
#
# 히브리어 H3068 은 KJV 에서 언제나 LORD(또는 주 여호와의 GOD)다. 그런데
# 정렬이 그 자리를 자주 놓친다 — 한국어 '여호와*' 6905개 가운데 224개가
# shalt·altar·because 같은 엉뚱한 낱말에 걸려 있고 540개는 비어 있었다.
# 레위기 19:34 의 '여호와니라 → shalt' 가 그런 경우였다.
#
# 추측하지 않는다. **그 절에서 짝 없는 여호와의 수와 비어 있는 LORD 의 수가
# 정확히 같을 때만** 차례대로 잇는다. 하나도 지우지 않고 더하기만 한다 —
# 엉뚱하게 걸려 있던 것은 그대로 두고 사람이 보게 남긴다.
#
#   python3 tools/fix_jehovah.py --dry    세기만 한다
import io, sys, unicodedata, collections

TX = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'text') + '/'
NAMES = {'ko': '여호와', 'ja': 'ヱホバ'}      # 그 번역에서 여호와를 가리키는 글자
TARGET = {'lord', 'god'}
DRY = '--dry' in sys.argv


def _toks(s):
    """앱·fix_links 와 똑같이 끊는다. 글자 사이에 낀 엔대시(–)는 낱말 속
    글자로 친다 — KJV 가 Beth–el, Beer–sheba 처럼 쓰기 때문이다. 이걸
    빠뜨리면 그런 절에서 번호가 통째로 밀려 엉뚱한 자리에 짝이 붙는다."""
    out, cur = [], []
    s = s or ''
    for i, ch in enumerate(s):
        if unicodedata.category(ch)[0] in ('L', 'M'):
            cur.append(ch)
        elif (ch == '\u2013' and cur and i + 1 < len(s)
              and unicodedata.category(s[i + 1])[0] in ('L', 'M')):
            cur.append(ch)
        elif cur:
            out.append(''.join(cur)); cur = []
    if cur: out.append(''.join(cur))
    return out


def _text(lang, b):
    p = '%s%s%02d.json' % (TX, lang, b)
    return json.load(io.open(p, encoding='utf-8')) if os.path.exists(p) else None


def yhwh_pass():
    tally = collections.Counter()
    for b in range(66):
        f = '%sal%02d.json' % (D, b)
        if not os.path.exists(f): continue
        al = json.load(io.open(f, encoding='utf-8'))
        en = _text('en', b)
        if not en: continue
        touched = False
        for lang, mark in NAMES.items():
            tx = _text(lang, b)
            if not tx: continue
            V = al['v']
            for c in range(len(V)):
                for v in range(len(V[c] or [])):
                    rec = V[c][v]
                    if not rec or lang not in rec: continue
                    try: tw, ew = _toks(tx[c][v]), _toks(en[c][v])
                    except Exception: continue
                    K = [i for i, w in enumerate(tw) if w.startswith(mark)]
                    if not K: continue
                    L = [i for i, w in enumerate(ew) if w.lower() in TARGET]
                    if not L: continue
                    p = rec[lang]
                    pairs = set(zip(p[0::2], p[1::2]))
                    held = {e for k, e in pairs if k in K}
                    bad = [k for k in K
                           if not any(e in L for kk, e in pairs if kk == k)]
                    free = [e for e in L if e not in held]
                    if not bad or len(bad) != len(free):
                        tally['그냥 둠 — 개수가 안 맞음' if bad else '이미 제대로'] += 1
                        continue
                    for k, e in zip(sorted(bad), sorted(free)):
                        pairs.add((k, e)); tally['이음 (%s)' % lang] += 1
                    rec[lang] = [n for x in sorted(pairs) for n in x]
                    touched = True
        if touched and not DRY:
            json.dump(al, io.open(f, 'w', encoding='utf-8'),
                      ensure_ascii=False, separators=(',', ':'))
    for k, n in tally.most_common():
        if k.startswith('이음') or k.startswith('그냥'): print('  %-22s %d' % (k, n))
    return tally


print('여호와 ↔ LORD' + (' (세기만 함)' if DRY else ''))
yhwh_pass()
