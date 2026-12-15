"""Meanings in the app's languages (ko, en, de, fr, zh, ja, es, pt, it, id), from how the translations render a word.

Input: for one word (a Hebrew/Greek dStrong or a Latin lemma), the words of each translation linked to it
across the Bible, with counts. Output: up to three headwords per language, in dictionary form where it can
be found, pronouns and little words left out:
  ko  verb forms grouped under their stem + 다 (사랑하는, 사랑하면 -> 사랑하다); nouns without particles
  en  WordNet base forms (loved, love -> love; received, receive -> receive)
  de, fr, es, pt, it  the infinitive when the translation uses it (nehmen, aimer, amar), else the commonest form
  ja  UniDic dictionary forms (愛して -> 愛する, done before this); zh, id  the commonest form
Used by tools/build_orig_lex.py (data/ox*.json "m") and tools/build_latin.py (data/lxL.json, 6th column).
"""
import re
from collections import Counter, defaultdict
import lexres

UI = ('ko', 'en', 'de', 'fr', 'zh', 'ja', 'es', 'pt', 'it', 'id')
SKIP = {
 'zh': set('之 的 了 和 與 并 並 就 也 在 於 以 而 其 我 你 他 她 它 我們 你們 他們 這 那 是 有 為 所 者 乃 又 都 將 從 向 對 使 叫 要 必 不 無 一'.split()),
 'ja': set('その この あの それ これ わたし あなた 彼 彼ら こと もの ため よう する ある いる なる 為る 居る 有る 成る 言う 私 我 汝 それら と に を は が の'.split()),
 'es': set('el la los las lo un una unos y e o u de del a al en que se su sus mi mis tu tus por para con no es fué fue como mas pero le les nos os él ella ellos todo todos yo tú me te nosotros vosotros este esta estos estas ese esa aquel'.split()),
 'pt': set('o a os as um uma e de do da dos das em no na nos nas que se seu sua seus suas por para com não é como mas lhe lhes ele ela eles todo todos ao aos eu tu me te nós vós este esta isto esse essa aquele'.split()),
 'it': set('il lo la i gli le l un una uno e ed o di del della dei delle degli da dal dalla a al alla ai in nel nella che si suo sua suoi sue mio mia tuo tua per con non è come ma egli essi tutto tutti io tu mi ti noi voi questo questa quello quella'.split()),
 'id': set('yang dan di ke dari itu ini dengan untuk dalam pada kepada akan tidak dia mereka kamu aku kami kita ia oleh juga engkau kalian ada adalah'.split()),
 'en': set('i me my mine we us our you ye thee thou thy thine your he him his she her it its they them their this that these those '
           'the a an of and to in for with on at by from as be is was were are am art been shall will not but or so all one also there here then when'.split()),
 'de': set('ich mich mir mein du dich dir dein er ihn ihm sein sie ihr es wir uns unser euch euer ihnen der die das des dem den ein eine einen '
           'und zu in von mit auf an für ist war sind nicht auch so da denn wie aber oder sich soweit gegen'.split()),
 'fr': set('je me moi mon ma mes tu te toi ton ta tes il lui son sa ses elle nous notre vous votre ils leur leurs eux le la les l un une des du de '
           'et à au aux en dans pour par sur ne pas que qui est était sont ce cette ces y se'.split()),
 'ko': set('그 이 저 그들 너희 우리 네 내 나 너 저희 자기 것 자 때 곳 중 및 또 곧 하 되 있 없 아니 '
           '내가 네가 내게 네게 나를 너를 나의 너의 우리가 우리를 우리의 그가 그를 그의 그들이 그들을 그들의 너희가 너희를 너희의 저희가 저희를 저희의 자기의 이것 저것 그것'.split()),
}
# Korean endings that only a verb or adjective takes (not a noun with a particle)
KO_VERB_END = ('로되', '르되', '하되', '한', '할', '서', '러', '하다', '하고', '하며', '하여', '하니', '하시', '하신', '하는', '하면', '하지', '하라', '하리', '한다', '했', '하였',
               '고', '며', '니라', '리라', '도다', '더라', '거늘', '거든', '려고', '러', '면', '지', '어', '아', '여', '았', '었', '였', '시니', '시고', '시며', '심',
               '매', '으라', '으니', '으며', '으면', '지어다', '셨다', '었다', '았다', '였다', '소서', '으신', '시는', '리로다')
# endings after the stem; a 하-verb keeps its 하 (사랑하는 -> 사랑하 -> 사랑하다)
KO_END = sorted(('셨더라 였더라 였으니 였느니라 였고 였다 '
                 '시니라 셨더라 였더라 었더라 았더라 였으니 었으니 니라 리라 더라 느니라 도다 로다 시니 시고 시며 시매 시되 시라 시는 신 실 심 '
                 '었고 았고 었다 았다 셨다 셨고 셨으니 았으니 겠다 지어다 소서 리로다 되 고 며 매 니 면 지 기 는 은 을 어 아 여 라 사 매 아서 어서 여서 서 러 도다 로다 다').split(), key=len, reverse=True)
KO_IRR = {'가라사대': '가로', '와': '오', '봐': '보', '줘': '주', '해': '하', '돼': '되', '가라사': '가로', '이르러': '이르'}
KO_FIX = {'하': '하'}
KO_PART = sorted('께서는 께서 에게서 에게는 에게 한테 으로써 으로서 으로는 으로 로써 로서 로는 에서는 에서 에는 에도 이여 이시여 이니라 이라 이요 이며 이니 은 는 이 가 을 를 의 도 만 에 로 과 와 여'.split(), key=len, reverse=True)

# ---- 용언의 기본형: 형태소 분석(mecab-ko-dic)을 먼저, 모르는 어형은 접미사 떼기 + 어간 사전으로 ----
# KO_PARSE 가 가리키는 ko_parse.json(.gz)은 lexdata 워크플로가 만든다 ({어형: [[형태소, 품사], …]}).
# 없으면 예전처럼 접미사 떼기만 쓴다. 접미사 떼기만으로는 불규칙 활용을 못 풀어
# '지음을 → 지음다', '부으매 → 부으다', '깨달아 → 깨달다' 같은 없는 말이 나왔다.
_KO = None
def _ko():
    global _KO
    if _KO is None:
        import gzip, json, os
        f = os.environ.get('KO_PARSE'); raw = {}
        if f and os.path.exists(f):
            raw = json.load((gzip.open if f.endswith('.gz') else open)(f, 'rt', encoding='utf-8'))
        voc = Counter(m for rows in raw.values() for m, t in rows if t in ('VV', 'VA'))
        # 어간이 바뀌지 않는 어미 앞에서만 센 수 — '알고·살고·사고·나고'. 'ㄹ' 탈락 꼴('아는')과
        # 본디 꼴('알')을 가를 때 쓴다. 분석기의 '아는 → 아/VV' 같은 갈래는 여기서 세지 않는다.
        clean = Counter()
        for rows in raw.values():
            for i, (m, t) in enumerate(rows[:-1]):
                if t in ('VV', 'VA') and rows[i + 1][0][:1] in ('고', '지', '게', '기', '도', '던', '더', '겠'):
                    clean[m] += 1
        va = Counter(m for rows in raw.values() for m, t in rows if t == 'VA')
        _KO = (raw, voc, clean, va)
    return _KO

def _jong(ch):
    o = ord(ch) - 0xAC00
    return o % 28 if 0 <= o < 11172 else -1
def _with_jong(ch, j): return chr(ord(ch) - _jong(ch) + j)
def _vowel(ch): return (ord(ch) - 0xAC00) // 28 % 21
def _with_vowel(ch, v): o = ord(ch) - 0xAC00; return chr(0xAC00 + (o // 588) * 588 + v * 28 + o % 28)
J_D, J_R, J_M, J_B, J_S, J_SS = 7, 8, 16, 17, 19, 20

def ko_verb_mecab(f):
    """형태소 분석으로 본 용언 어간 ('다' 없이). 모르거나 여러 낱말이 엮인 어형이면 None"""
    if f.startswith(('가로되', '가로대', '가라사대')): return '가로'   # 옛말 '가로다' — 분석기는 '가/VV + 로되'로 읽는다
    rows = _ko()[0].get(f)
    if not rows or len(rows) < 2 and rows[0][1] not in ('VV', 'VA'): return None
    CONT = ('VV', 'VA', 'VX', 'NNG', 'NNP', 'NNB', 'NR', 'NP', 'XR', 'VCP', 'XSV', 'XSA', 'MAG')
    # 사랑/NNG + 하/XSV, 창조/NNG + 하/XSV + 시 + 었 + 고 -> 사랑하, 창조하
    if rows[0][1] in ('NNG', 'XR') and len(rows) > 1 and rows[1][0] in ('하', '되') and rows[1][1] in ('XSV', 'XSA'):
        if any(t in CONT and t not in ('VCP', 'VX') for _, t in rows[2:]): return None   # 찬양할지어다: ㄹ지+이/VCP+어다
        return rows[0][0] + rows[1][0]
    if rows[0][1] not in ('VV', 'VA'): return None
    if len(rows) == 1 and rows[0][0] == f: return None          # 통째로 한 형태소 — 사전이 모르는 옛말('가라사대')
    if any(t in CONT for _, t in rows[1:]): return None          # 엎/VV+들/VV+지/VX 같은 합성: 접미사 떼기에 맡긴다
    s = rows[0][0]; nxt = rows[1][0] if len(rows) > 1 else ''
    # 'ㄹ' 받침 어간 뒤에는 '으'가 붙지 않는다 — '들으라'·'깨달으라'의 어간은 ㄷ-불규칙 '듣'·'깨닫'
    if _jong(s[-1]) == J_R and nxt.startswith('으'): s = s[:-1] + _with_jong(s[-1], J_D)
    # 사전에 '참으'처럼 매개모음까지 붙은 어간이 있다. 받침 뒤의 '으'는 어간이 아니다 — '참'
    if len(s) > 1 and s[-1] == '으' and _jong(s[-2]) > 0: s = s[:-1]
    # ㄹ 탈락 — 분석기는 '아는·아시고'의 어간을 '아'로 둔다. 'ㄹ'을 되살린 꼴('알')이 훨씬 흔하면 그것이다.
    clean = _ko()[2]
    if _jong(s[-1]) == 0 and (nxt[:1] in ('는', '시', '니', '오', '세', '느', '노', '나') or nxt.startswith(('ㄴ', 'ㅂ'))):
        r = s[:-1] + _with_jong(s[-1], J_R)
        if clean[r] > clean[s]: s = r
    # 받침 없는 어간 뒤에 '으'가 올 수 없다 — '나으니라'는 '나'가 아니라 ㅅ-불규칙 '낫'
    elif _jong(s[-1]) == 0 and nxt.startswith('으'):
        c = [s[:-1] + _with_jong(s[-1], j) for j in (J_S, J_D)]
        c = [x for x in c if _ko()[1][x]]
        if c: s = max(c, key=lambda x: (clean[x], _ko()[1][x]))
    return s

def ko_fix_stem(s, depth=0, end=''):
    """접미사 떼기로 얻은 어간이 어간 사전에 없으면 불규칙 활용을 되돌려 사전에 있는 꼴을 찾는다.
    end: 떼어 낸 어미 — 어간이 어떻게 바뀌었는지 알려 준다."""
    voc, clean = _ko()[1], _ko()[2]
    if s and voc and _jong(s[-1]) == 0 and end[:1] in ('는', '시', '니', '오', '세', '느', '노', '나', '신', '심', '실'):
        r = s[:-1] + _with_jong(s[-1], J_R)          # 아(는) -> 알: ㄹ 탈락 꼴이 본디 꼴보다 훨씬 드물면
        # 형용사는 '-는'을 받지 않는다 — '기는'은 '길다'가 아니라 '기다'
        adj = end[:1] == '는' and _ko()[3][r] * 2 > voc[r]
        if clean[r] > 2 * clean[s] and not adj: return r
    if s and voc and _jong(s[-1]) == 0 and end[:1] in ('어', '아', '으'):
        c = [x for x in (s[:-1] + _with_jong(s[-1], J_S), s) if voc[x]]   # 부(어) -> 붓
        if len(c) == 2 and clean[c[0]] > clean[c[1]]: return c[0]
    if not voc or not s or s in voc: return s
    last, pre = s[-1], s[:-1]
    cand = []
    if _jong(last) == J_M and pre:                   # 지음 -> 지으 (명사형 -ㅁ/-음)
        t = pre + _with_jong(last, 0)
        if t[-1] == '으': cand += [ko_fix_stem(t)]
        else: cand += [t]
    if last == '으' and pre:                         # 부으 -> 붓, 지으 -> 짓, 엷으 -> 엷, 들으 -> 듣
        p = pre[-1]
        if _jong(p) == 0: cand += [pre[:-1] + _with_jong(p, J_S), pre[:-1] + _with_jong(p, J_D)]
        if _jong(p) == J_R: cand += [pre[:-1] + _with_jong(p, J_D)]
        if _jong(p) != 0: cand += [pre]              # 받침 없는 어간 뒤에는 '으'가 오지 않는다 ('나으' 는 '나'가 아니라 '낫')
    if _jong(last) == J_R: cand += [pre + _with_jong(last, J_D)]          # 깨달 -> 깨닫
    if _jong(last) == J_SS:                          # 졌 -> 지, 쌌 -> 싸, 왔 -> 오
        b = _with_jong(last, 0); v = _vowel(b)
        cand += [pre + _with_vowel(b, {6: 20, 9: 8, 14: 13}.get(v, v)), pre + b]
    if last == '우' and pre:                         # 가까우 -> 가깝
        cand += [pre[:-1] + _with_jong(pre[-1], J_B)] if _jong(pre[-1]) == 0 else []
    if _jong(last) == 0 and _vowel(last) == 6:      # 엎드러져 -> 엎드러지, 입혀 -> 입히
        cand += [pre + _with_vowel(last, 20)]
    if last == '셨' and pre: cand += [pre]           # 갚으셨 -> 갚으 -> 갚
    ok = [c for c in cand if c and c in voc]
    if not ok and depth < 2:                         # 퍼졌으 -> 퍼졌 -> 퍼지
        ok = [d for d in (ko_fix_stem(c, depth + 1) for c in cand if c) if d in voc]
    if ok: return max(ok, key=lambda c: voc[c])
    # 받침 뒤의 '으'·'어'·'아'는 규칙 활용의 고리다 — 참으 -> 참, 끌어 -> 끌, 없어 -> 없
    if last in '으어아' and pre and _jong(pre[-1]) > 0: return pre
    # 사전에 없어도 '져·쳐·혀'로 끝나는 어간은 없다 — 'ㅣ'로 되돌린다
    if _jong(last) == 0 and _vowel(last) == 6 and last in '져쳐혀려켜펴녀' and pre: return pre + _with_vowel(last, 20)
    return s

def ko_head(forms, verbal_word=None, noun=False):
    """a group of Korean forms -> one headword (verbal_word: the whole word is mostly verb forms)"""
    tot = sum(forms.values())
    verbal = sum(n for f, n in forms.items() if f.endswith(KO_VERB_END) and len(f) >= 2)
    # 받은, 받는: 은/는 fit a verb or a noun with a particle; the rest of the word's forms decide, unless the
    # group has the bare word (말, 말을: a noun)
    bare = min(forms, key=len); ambiguous = all(f.endswith(('은', '는', '을', '를', 'ㄴ', '한', '할')) or f == bare for f in forms)
    if noun: pass
    elif verbal >= tot * 0.5 or (verbal_word and ambiguous and not any(bare + p in forms for p in ('을', '를', '이', '가', '의', '은', '는'))):
        stems = Counter()
        for f, n in forms.items():
            m = ko_verb_mecab(f)
            if m: stems[m + '다'] += n; continue
            rows = _ko()[0].get(f) or []
            if rows and (rows[0][1] in ('MAG', 'NNG') and len(rows) == 1 and not f.endswith(KO_VERB_END)
                         or rows[0][1] in ('NNG', 'NNP') and len(rows) > 1 and rows[1][1] == 'VCP'):
                stems[rows[0][0]] += n; continue          # 처음이니라, 촌락이었으니, 스스로, 비로소: 명사·부사 그대로
            if len(rows) >= 2 and rows[0][1] in ('NNG', 'NNP') and rows[1][1].startswith('J') and not _ko()[1][rows[0][0]]:
                stems[rows[0][0]] += n; continue          # 생명은 -> 생명, 지음을 -> 지음 (명사로 쓰인 자리)
            if f.endswith(('에', '에게', '에서', '에는', '에도', '으로', '에게서')) and len(f) > 2:   # 라암셋에, 양무리에게: 명사 + 조사
                for e in KO_PART:
                    if f.endswith(e) and len(f) - len(e) >= 1: stems[f[:-len(e)]] += n; break
                continue
            if rows and rows[0][1] == 'VCN':
                stems['아니다'] += n; continue
            s = f; steps = []
            for _ in range(2):        # 사랑하시는도다 -> 사랑하시는 -> 사랑하시
                for e in KO_END:
                    if s.endswith(e) and len(s) - len(e) >= 1: s = s[:-len(e)]; break
                steps.append(s)
            def tidy(s, end):
                s = KO_IRR.get(s, s)
                if s.endswith(('했', '한', '할', '함', '해')): s = s[:-1] + '하'        # 사랑한, 사랑할, 사랑해 -> 사랑하
                if s.endswith('를') and len(s) > 1: s = s[:-1] + '르'                # 부를(지어다) -> 부르
                if s.endswith('하게'): s = s[:-1]                                    # 형통하게 -> 형통하
                if s.endswith('시') and len(s) > 1: s = s[:-1]                       # 사랑하시는 -> 사랑하
                return ko_fix_stem(s, end=end)
            # 두 번째 떼기가 어간까지 먹을 수 있다 ('건지셨다' -> 건지 -> 건). 한 번만 뗀 꼴이 어간 사전에 있으면 그것을 쓴다.
            one, two = tidy(steps[0], f[len(steps[0]):]), tidy(steps[-1], f[len(steps[-1]):])
            voc = _ko()[1]
            t = one if one != two and one in voc and len(one) > len(two) else two
            stems[t + ('다' if not t.endswith('다') else '')] += n
        return stems.most_common(1)[0][0]
    nouns = Counter()
    for f, n in forms.items():
        s = f
        for e in KO_PART:
            if s.endswith(e) and len(s) - len(e) >= (2 if e in ('이', '가', '와', '여') else 1): s = s[:-len(e)]; break
        nouns[s] += n
    return nouns.most_common(1)[0][0]

KJV_BASE = {'saith': 'say', 'said': 'say', 'hath': 'have', 'hast': 'have', 'doth': 'do', 'dost': 'do', 'spake': 'speak', 'art': 'be', 'wast': 'be',
            'shalt': 'shall', 'wilt': 'will', 'begat': 'beget', 'brake': 'break', 'gat': 'get', 'sware': 'swear', 'bare': 'bear'}
def en_head(forms):
    base = Counter()
    for f, n in forms.items():
        if f.lower() in KJV_BASE: base[KJV_BASE[f.lower()]] += n; continue
        w = f.lower(); ls = lexres.lemmas(w)
        # the word itself when WordNet knows it as it is (beginning, pass), else its shortest base form (loved -> love)
        keep = w in ls and (not w.endswith(('ed', 'eth', 'est', 'ing')) or lexres.is_noun(w))     # beginning stays a noun
        base[w if keep or not ls else sorted(ls, key=len)[0]] += n
    return base.most_common(1)[0][0]

INF = {'de': r'(en|ern|eln)$', 'fr': r'(er|ir|re|oir)$', 'es': r'(ar|er|ir)$', 'pt': r'(ar|er|ir|or)$', 'it': r'(are|ere|ire|rre)$'}
def inf_head(lang, forms):
    """German/French: the infinitive if the translation has one in this group, else the commonest form"""
    pat = INF.get(lang)
    if not pat: return forms.most_common(1)[0][0]
    common = forms.most_common(1)[0][0].lower()
    infs = [(n, f) for f, n in forms.items() if re.search(pat, f) and len(f) > 3 and f.lower()[:4] == common[:4]]
    if lang == 'de' and infs:
        cap = sum(n for f, n in forms.items() if f[:1].isupper())
        if cap > sum(forms.values()) / 2: infs = []          # a noun (Erde, Himmel): keep it as written
    return max(infs)[1] if infs else forms.most_common(1)[0][0]

def case_fold(forms):
    """Dios, dios -> one form: written small when that is common (a capital only starts the verse), else as capitalized (Dios)"""
    g = defaultdict(Counter)
    for f, c in forms.items(): g[f.lower()][f] += c
    out = Counter()
    for low, vs in g.items():
        tot = sum(vs.values())
        out[low if vs.get(low, 0) >= tot / 3 else vs.most_common(1)[0][0]] += tot
    return out

def headwords(lang, groups, top=3, name=False):
    """groups: [(count, Counter of surface forms)] for one word in one language -> up to `top` headwords"""
    out = Counter()
    if lang == 'ko':
        allf = Counter()
        for n, forms in groups: allf.update(forms)
        tot = sum(allf.values())
        vw = not name and sum(c for f, c in allf.items() if f.endswith(KO_VERB_END) and len(f) >= 2) >= tot * 0.4
    else: vw = None
    for n, forms in groups:
        if lang == 'de': lowform = dict(forms)
        elif lang in ('en', 'ko', 'fr'): lowform = {f.lower(): c for f, c in forms.items()}
        else: lowform = case_fold(forms)
        if all(f.lower() in SKIP.get(lang, ()) for f in lowform): continue
        forms = Counter({f: c for f, c in lowform.items() if f.lower() not in SKIP.get(lang, ())})
        if not forms: continue
        h = ko_head(forms, vw, noun=name) if lang == 'ko' else en_head(forms) if lang == 'en' else inf_head(lang, forms)
        if h and h.lower() not in SKIP.get(lang, ()) and len(h) > (0 if lang in ('ko', 'zh', 'ja') else 1): out[h] += n
    # one headword per word: forms that start alike are the same word (lieben, liebet; aimer, aimeras; 받, 받다)
    def key(h):
        h = h.lower()
        if lang == 'de' and h.startswith('ge') and len(h) > 5: h = h[2:]
        if lang == 'ja': return re.sub(r'(?<=[\u4e00-\u9fff\u30a1-\u30fa])[にはをのがへともで]$', '', h)   # 主に, 主: one word
        if lang == 'zh': return h                    # characters: a shared first one is no sign of one word
        if lang in ('es', 'pt', 'it'): return h[:4] if len(h) >= 6 else h[:3]     # amas, amar, amada; creer, creyeron
        return h.rstrip('다')[:4] if lang == 'ko' else h[:4]
    merged, order = Counter(), {}
    for h, n in out.most_common():
        k = key(h)
        if k not in order: order[k] = h
        elif lang in ('es', 'pt', 'it') and re.search(INF[lang], h) and not re.search(INF[lang], order[k]) and n * 4 >= merged[k]: order[k] = h   # amar over amas
        elif lang == 'ko' and h.endswith('다') and not order[k].endswith('다'): order[k] = h
        merged[k] += n
    tot = sum(merged.values())
    res = [order[k] for i, (k, n) in enumerate(merged.most_common(top + 2)) if n >= (2 if i == 0 else 3) and n / max(1, tot) >= (0.06 if i == 0 else 0.08)]
    if lang == 'en': res = res[:1] + [h for h in res[1:] if h not in ('have', 'do', 'be', 'make', 'come')]   # KJV helper verbs
    return res[:top]
