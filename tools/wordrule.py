# -*- coding: utf-8 -*-
"""낱말을 끊는 단 하나의 규칙. 앱(web/index.html 의 WORD)과 같아야 한다.

전에는 이 함수가 도구 스물네 군데에 복사돼 있었다. 그중 하나만 달라도
낱말 번호가 통째로 밀려 엉뚱한 자리에 짝이 붙는다 — 실제로 그런 일이
두 번 있었다(엔대시를 빠뜨린 fix_jehovah, 묵은 번호가 남은 손 표).
그래서 여기 하나만 두고 모두 가져다 쓴다.

규칙:
  * 글자(L)와 결합기호(M)가 이어진 덩어리가 한 낱말이다. 파이썬 re 의
    [^\\W\\d_] 는 결합기호를 빼므로 쓰지 않는다 — 그걸 쓰면 니쿠드가 찍힌
    히브리어가 글자 하나하나로 쪼개진다.
  * 글자 사이에 낀 엔대시(–)는 낱말 속 글자로 친다. KJV 가 고유명사를
    엔대시로 잇기 때문이다 (Beth–el, Beer–sheba).
  * 낱말 끝의 ’s 는 앞 낱말에 붙인다 (Pharaoh’s 는 한 낱말). 떼어 두면
    뜻 없는 's' 토막이 1765개 생기고 정렬이 거기에 짝을 쏟아붓는다.
    ’ 뒤에 s 가 아닌 글자가 오면 붙이지 않으므로, 이탈리아어 dell’Eterno
    나 프랑스어 d’Égypte 는 그대로 둘로 남는다.
"""
import unicodedata

DASH = '–'
APOS = '’'


def _letter(ch):
    return unicodedata.category(ch)[0] in ('L', 'M')


def toks(s):
    out, cur = [], []
    s = s or ''
    i, n = 0, len(s)
    while i < n:
        ch = s[i]
        if _letter(ch):
            cur.append(ch); i += 1; continue
        if ch == DASH and cur and i + 1 < n and _letter(s[i + 1]):
            cur.append(ch); i += 1; continue
        if (ch == APOS and cur and i + 1 < n and s[i + 1] in 'sS'
                and not (i + 2 < n and _letter(s[i + 2]))):
            cur.append(ch); cur.append(s[i + 1]); i += 2; continue
        if cur:
            out.append(''.join(cur)); cur = []
        i += 1
    if cur: out.append(''.join(cur))
    return out
