# -*- coding: utf-8 -*-
"""소유격 어포스트로피가 만든 'Pharaoh’s → Pharaoh + s' 를 바로잡는다.

  python3 tools/fix_apostrophe.py --drop   (가) 홀로 남은 s 에 걸린 짝을 뗀다
  python3 tools/fix_apostrophe.py --merge  (나) s 를 앞 낱말에 합치고 번호를 옮긴다
  --dry 를 붙이면 세기만 한다.

앱의 낱말 끊기는 엔대시만 낱말 속 글자로 친다(Beth–el). 어포스트로피는
빠져 있어서 KJV 의 소유격마다 뜻 없는 's' 토막이 하나씩 생겼다 — 1765개다.
정렬은 갈 곳 없는 짝을 그 토막에 쏟아부었고(99% 가 무언가를 쥐고 있었다),
그 탓에 '여호와의' 를 누르면 라틴어 Dominus 가 Lord 가 아니라 그 s 에
걸려 같이 켜졌다 (출 7:22).

(나) 를 돌린 뒤에는 web/index.html 의 WORD 규칙에도 어포스트로피를 넣어야
한다. 둘 중 하나만 하면 번호가 어긋난다.
"""
import json, io, os, sys, unicodedata, collections

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, '..', 'web', 'data') + '/'
TX = os.path.join(HERE, '..', 'text') + '/'
DRY = '--dry' in sys.argv
APOS = '’'


def toks(s, apos=False):
    """apos=False 면 지금 앱과 같게, True 면 어포스트로피도 낱말 속 글자로."""
    out, cur = [], []
    s = s or ''
    for i, ch in enumerate(s):
        if unicodedata.category(ch)[0] in ('L', 'M'):
            cur.append(ch)
        elif (ch in ('–',) + ((APOS,) if apos else ())
              and cur and i + 1 < len(s)
              and unicodedata.category(s[i + 1])[0] in ('L', 'M')):
            cur.append(ch)
        elif cur:
            out.append(''.join(cur)); cur = []
    if cur: out.append(''.join(cur))
    return out


def each_verse():
    for b in range(66):
        f = '%sal%02d.json' % (D, b)
        p = '%sen%02d.json' % (TX, b)
        if not (os.path.exists(f) and os.path.exists(p)): continue
        al = json.load(io.open(f, encoding='utf-8'))
        en = json.load(io.open(p, encoding='utf-8'))
        yield b, f, al, en


def drop():
    """(가) 홀로 남은 s 에 걸린 짝을 모두 뗀다."""
    tally = collections.Counter()
    for b, f, al, en in each_verse():
        touched = False
        V = al['v']
        for c in range(len(V)):
            for v in range(len(V[c] or [])):
                rec = V[c][v]
                if not rec: continue
                try: ew = toks(en[c][v])
                except Exception: continue
                si = {i for i, w in enumerate(ew) if w == 's'}
                if not si: continue
                for lang, p in list(rec.items()):
                    if not isinstance(p, list): continue
                    keep = [(x, y) for x, y in zip(p[0::2], p[1::2]) if y not in si]
                    if len(keep) * 2 == len(p): continue
                    tally[lang] += len(p) // 2 - len(keep)
                    rec[lang] = [n for pr in keep for n in pr]
                    touched = True
        if touched and not DRY:
            json.dump(al, io.open(f, 'w', encoding='utf-8'),
                      ensure_ascii=False, separators=(',', ':'))
    print('홀로 남은 s 에서 뗀 짝' + (' (세기만 함)' if DRY else ''))
    for l, n in tally.most_common(): print('   %-4s %5d' % (l, n))
    print('   합계 %d' % sum(tally.values()))


def merge():
    """(나) s 토막을 앞 낱말에 합치고 영어 낱말 번호를 옮긴다.

    홀로 남은 's' 는 모두 ’s 에서 왔다(1765 개로 수가 정확히 같다). 그러니
    옛 번호 i 의 낱말이 's' 면 i-1 과 한 자리가 되고, 그 뒤는 하나씩 당겨진다.
    옮긴 뒤 옛 낱말 목록에 지도를 적용한 것이 새 낱말 목록과 맞는지 절마다
    확인한다 — 하나라도 어긋나면 멈춘다.
    """
    moved = pairs_merged = verses = 0
    for b, f, al, en in each_verse():
        touched = False
        V = al['v']
        for c in range(len(V)):
            for v in range(len(V[c] or [])):
                try: raw = en[c][v]
                except Exception: continue
                if not raw or APOS not in raw: continue
                O, N = toks(raw, False), toks(raw, True)
                if len(O) == len(N): continue
                m, k = {}, 0
                for i, w in enumerate(O):
                    if w == 's' and i:
                        m[i] = k - 1
                    else:
                        m[i] = k; k += 1
                if k != len(N):
                    raise SystemExit('멈춤: %d권 %d:%d 지도가 안 맞음' % (b, c+1, v+1))
                # 지도대로 합친 것이 새 낱말 목록과 같은지 본다
                chk = []
                for i, w in enumerate(O):
                    if m[i] == len(chk) - 1: chk[-1] += APOS + w
                    else: chk.append(w)
                if chk != N:
                    raise SystemExit('멈춤: %d권 %d:%d 낱말이 안 맞음' % (b, c+1, v+1))
                verses += 1
                rec = V[c][v]
                if not rec: continue
                for lang, p2 in list(rec.items()):
                    if not isinstance(p2, list): continue
                    new = sorted({(x, m[y]) for x, y in zip(p2[0::2], p2[1::2])
                                  if y in m})
                    if len(new) * 2 != len(p2): pairs_merged += len(p2)//2 - len(new)
                    moved += 1
                    rec[lang] = [n for pr in new for n in pr]
                    touched = True
        if touched and not DRY:
            json.dump(al, io.open(f, 'w', encoding='utf-8'),
                      ensure_ascii=False, separators=(',', ':'))
    print('번호를 옮김' + (' (세기만 함)' if DRY else ''))
    print('   고친 절 %d개 · 짝 목록 %d개 · 합쳐져 하나가 된 짝 %d개'
          % (verses, moved, pairs_merged))


if '--drop' in sys.argv:
    drop()
elif '--merge' in sys.argv:
    merge()
else:
    print('무엇을 할지 고르세요: --drop 또는 --merge')
