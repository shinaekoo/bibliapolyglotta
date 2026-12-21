# -*- coding: utf-8 -*-
"""검색 엔진용 장·절 자료를 만든다 — connectbible.app/{언어}/{책}/{장}[/{절}].

앱은 자바스크립트로 본문을 그리지만, 검색 엔진에는 처음 받는 HTML 안에 본문이 글자로 들어 있어야 한다.
여기서는 장마다 JSON 조각 하나를 만들고(seo/{언어}/{책}/{장}.json), Cloudflare Worker(worker/index.js)가
주소를 받을 때 앱의 index.html 에 제목·설명·본문을 끼워 넣어 보낸다. 파일을 3만 개 만들지 않는 까닭은
Cloudflare 정적 파일 수 제한(2만 개) 때문이다.

조각에 넣는 것 — 다른 성경 사이트에 없는 것을 글자로:
  * 그 언어 번역 · KJV · 원어(히브리어/헬라어) · 라틴어 불가타를 한 절씩 나란히
  * 낱말 대응: 그 언어 낱말 ↔ 원어 낱말(사전형·음역·Strong·뜻) ↔ 영어(또는 라틴어) 낱말
  * 같은 원어가 쓰인 다른 구절(드문 낱말 두 개까지, 그 언어 주소로 이어짐)
그리고 sitemap.xml(언어별 sitemap-{언어}.xml 묶음 — 장·책·언어 첫 페이지만, 절 주소는 빼고)과 robots.txt.

usage: python3 tools/make_seo.py 출력폴더(dist-web)
"""
import html, json, os, re, sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, '..')
D = os.path.join(R, 'web', 'data')
sys.path.insert(0, HERE)
from wordrule import toks

SITE = 'https://connectbible.app'
# 화면 언어이면서 번역 본문이 있는 언어(인도네시아어는 본문이 없어 뺀다)
LANGS = ['ko', 'en', 'de', 'fr', 'es', 'pt', 'it', 'zh', 'ja']
GRP = [0, 2, 5, 10, 14, 18, 19, 22, 25, 39, 43]
grp = lambda b: max(g for g, first in enumerate(GRP) if b >= first)
NTB = 39

# ---- 책 이름: 앱(index.html)의 B·BN·BA 를 그대로 읽는다 ----
def read_books():
    s = open(os.path.join(R, 'web', 'index.html'), encoding='utf-8').read()
    i = s.index('const B=['); j = s.index('];', i)
    body = re.sub(r'//[^\n]*', '', s[i + 8:j + 1]).strip()
    B = json.loads(re.sub(r',\s*\]$', ']', body))[:66]
    out = {}
    for nm in ('BN', 'BA'):
        i = s.index('const %s={' % nm); j = s.index('};', i)
        body = re.sub(r'//[^\n]*', '', s[i + len('const %s=' % nm):j + 1])
        body = re.sub(r'(^|\n|,|\{)\s*([a-z]{2}):', lambda m: m.group(1) + '"' + m.group(2) + '":', body)
        out[nm] = json.loads(body)
    return B, out['BN'], out['BA']

B, BN, BA = read_books()
SLUG = [re.sub(r'[^a-z0-9]+', '-', b[2].lower()).strip('-') for b in B]
def bname(l, b): return B[b][0] if l == 'ko' else BN[l][b]
def babbr(l, b): return B[b][1] if l == 'ko' else BA[l][b]

# ---- 언어별 글 ----
VER = {'ko': '개역한글', 'en': 'KJV', 'de': 'Luther 1912', 'fr': 'Segond 1910', 'es': 'Reina-Valera 1909',
       'pt': 'Almeida', 'it': 'Riveduta 1927', 'zh': '和合本', 'ja': '口語訳'}
L10N = {
 'ko': dict(bible='성경', heb='히브리어', grk='헬라어', lat='라틴어 불가타',
   ch='{b} {c}장', vs='{b} {c}장 {v}절', cite='{b} {c}:{v}',
   vlab='{v}절', clab='{c}장',
   tch='{n} – 개역한글·KJV·{o} 원문 대조 | Connect Bible',
   tvs='{n} – 개역한글·KJV·{o} 원문 대조 | Connect Bible',
   intro='{n}을 개역한글·KJV·{o} 원문·라틴어 불가타로 한 절씩 나란히 읽고, 낱말마다 원어 대응과 뜻을 살펴보세요.',
   words='낱말 대응 (원어 · 사전형 · 뜻)', same='같은 원어가 쓰인 다른 구절', times='{n}회',
   prev='이전', next='다음', chapters='장 목록', open='Connect Bible에서 열기', books='성경 목록', ot='구약', nt='신약',
   tbook='{b} – 장 목록 · 원어 대조 성경 | Connect Bible', thome='Connect Bible – 원어·라틴어를 포함한 12개 언어 대조 성경',
   dhome='히브리어·헬라어 원문과 라틴어 불가타, 개역한글·KJV 등 12개 언어로 성경을 나란히 읽고 낱말마다 원어를 찾아보세요.'),
 'en': dict(bible='Bible', heb='Hebrew', grk='Greek', lat='Latin Vulgate',
   ch='{b} {c}', vs='{b} {c}:{v}', cite='{b} {c}:{v}',
   vlab='Verse {v}', clab='Chapter {c}',
   tch='{n} – KJV with {o} & Latin side by side | Connect Bible',
   tvs='{n} – KJV, {o} & Latin Interlinear Comparison | Connect Bible',
   intro='Read {n} verse by verse in the KJV beside the original {o} and the Latin Vulgate, and see which original word stands behind each English word.',
   words='Word links (original · lemma · meaning)', same='Other verses with the same original word', times='{n} times',
   prev='Previous', next='Next', chapters='Chapters', open='Open in Connect Bible', books='Books of the Bible', ot='Old Testament', nt='New Testament',
   tbook='{b} – Chapters · Original-language Bible | Connect Bible', thome='Connect Bible – The Bible in 12 languages with Hebrew, Greek and Latin',
   dhome='Read the Bible in 12 languages side by side with the Hebrew and Greek originals and the Latin Vulgate, and look up the original word behind every word.'),
 'de': dict(bible='Bibel', heb='Hebräisch', grk='Griechisch', lat='Lateinische Vulgata',
   ch='{b} {c}', vs='{b} {c},{v}', cite='{b} {c},{v}',
   vlab='Vers {v}', clab='Kapitel {c}',
   tch='{n} – Luther 1912, KJV & {o} im Vergleich | Connect Bible',
   tvs='{n} – Luther 1912, KJV & {o} Urtext im Vergleich | Connect Bible',
   intro='Lies {n} Vers für Vers in Luther 1912, KJV, im {o}en Urtext und in der Vulgata – mit dem Urtextwort hinter jedem Wort.',
   words='Wortverbindungen (Urtext · Grundform · Bedeutung)', same='Weitere Verse mit demselben Urtextwort', times='{n}-mal',
   prev='Zurück', next='Weiter', chapters='Kapitel', open='In Connect Bible öffnen', books='Bücher der Bibel', ot='Altes Testament', nt='Neues Testament',
   tbook='{b} – Kapitel · Bibel mit Urtext | Connect Bible', thome='Connect Bible – Die Bibel in 12 Sprachen mit Hebräisch, Griechisch und Latein',
   dhome='Lies die Bibel in 12 Sprachen nebeneinander, mit hebräischem und griechischem Urtext und der Vulgata, und finde das Urtextwort hinter jedem Wort.'),
 'fr': dict(bible='Bible', heb='hébreu', grk='grec', lat='Vulgate latine',
   ch='{b} {c}', vs='{b} {c}:{v}', cite='{b} {c}:{v}',
   vlab='Verset {v}', clab='Chapitre {c}',
   tch='{n} – Segond 1910, KJV et texte {o} | Connect Bible',
   tvs='{n} – Segond 1910, KJV et texte {o} original | Connect Bible',
   intro='Lisez {n} verset par verset dans la Segond 1910, la KJV, le texte {o} original et la Vulgate, avec le mot original derrière chaque mot.',
   words='Liens entre les mots (original · lemme · sens)', same='Autres versets avec le même mot original', times='{n} fois',
   prev='Précédent', next='Suivant', chapters='Chapitres', open='Ouvrir dans Connect Bible', books='Livres de la Bible', ot='Ancien Testament', nt='Nouveau Testament',
   tbook='{b} – Chapitres · Bible avec texte original | Connect Bible', thome='Connect Bible – La Bible en 12 langues avec l’hébreu, le grec et le latin',
   dhome='Lisez la Bible en 12 langues côte à côte avec les textes originaux hébreu et grec et la Vulgate, et trouvez le mot original derrière chaque mot.'),
 'es': dict(bible='Biblia', heb='hebreo', grk='griego', lat='Vulgata latina',
   ch='{b} {c}', vs='{b} {c}:{v}', cite='{b} {c}:{v}',
   vlab='Versículo {v}', clab='Capítulo {c}',
   tch='{n} – Reina-Valera 1909, KJV y texto {o} | Connect Bible',
   tvs='{n} – Reina-Valera 1909, KJV y texto {o} original | Connect Bible',
   intro='Lee {n} versículo por versículo en la Reina-Valera 1909, la KJV, el texto {o} original y la Vulgata, con la palabra original detrás de cada palabra.',
   words='Palabras enlazadas (original · lema · significado)', same='Otros versículos con la misma palabra original', times='{n} veces',
   prev='Anterior', next='Siguiente', chapters='Capítulos', open='Abrir en Connect Bible', books='Libros de la Biblia', ot='Antiguo Testamento', nt='Nuevo Testamento',
   tbook='{b} – Capítulos · Biblia con texto original | Connect Bible', thome='Connect Bible – La Biblia en 12 idiomas con hebreo, griego y latín',
   dhome='Lee la Biblia en 12 idiomas lado a lado con los textos originales hebreo y griego y la Vulgata, y encuentra la palabra original detrás de cada palabra.'),
 'pt': dict(bible='Bíblia', heb='hebraico', grk='grego', lat='Vulgata latina',
   ch='{b} {c}', vs='{b} {c}:{v}', cite='{b} {c}:{v}',
   vlab='Versículo {v}', clab='Capítulo {c}',
   tch='{n} – Almeida, KJV e texto {o} | Connect Bible',
   tvs='{n} – Almeida, KJV e texto {o} original | Connect Bible',
   intro='Leia {n} versículo por versículo na Almeida, na KJV, no texto {o} original e na Vulgata, com a palavra original por trás de cada palavra.',
   words='Palavras ligadas (original · lema · sentido)', same='Outros versículos com a mesma palavra original', times='{n} vezes',
   prev='Anterior', next='Próximo', chapters='Capítulos', open='Abrir no Connect Bible', books='Livros da Bíblia', ot='Antigo Testamento', nt='Novo Testamento',
   tbook='{b} – Capítulos · Bíblia com texto original | Connect Bible', thome='Connect Bible – A Bíblia em 12 idiomas com hebraico, grego e latim',
   dhome='Leia a Bíblia em 12 idiomas lado a lado com os textos originais em hebraico e grego e a Vulgata, e encontre a palavra original por trás de cada palavra.'),
 'it': dict(bible='Bibbia', heb='ebraico', grk='greco', lat='Vulgata latina',
   ch='{b} {c}', vs='{b} {c}:{v}', cite='{b} {c}:{v}',
   vlab='Versetto {v}', clab='Capitolo {c}',
   tch='{n} – Riveduta 1927, KJV e testo {o} | Connect Bible',
   tvs='{n} – Riveduta 1927, KJV e testo {o} originale | Connect Bible',
   intro='Leggi {n} versetto per versetto nella Riveduta, nella KJV, nel testo {o} originale e nella Vulgata, con la parola originale dietro ogni parola.',
   words='Parole collegate (originale · lemma · significato)', same='Altri versetti con la stessa parola originale', times='{n} volte',
   prev='Precedente', next='Successivo', chapters='Capitoli', open='Apri in Connect Bible', books='Libri della Bibbia', ot='Antico Testamento', nt='Nuovo Testamento',
   tbook='{b} – Capitoli · Bibbia con testo originale | Connect Bible', thome='Connect Bible – La Bibbia in 12 lingue con ebraico, greco e latino',
   dhome='Leggi la Bibbia in 12 lingue affiancate con i testi originali ebraico e greco e la Vulgata, e trova la parola originale dietro ogni parola.'),
 'zh': dict(bible='圣经', heb='希伯来文', grk='希腊文', lat='拉丁文武加大译本',
   ch='{b} {c}章', vs='{b} {c}:{v}', cite='{b} {c}:{v}',
   vlab='第{v}节', clab='第{c}章',
   tch='{n} – 和合本·KJV·{o}原文对照 | Connect Bible',
   tvs='{n} – 和合本·KJV·{o}原文对照 | Connect Bible',
   intro='逐节并排阅读{n}的和合本、KJV、{o}原文与拉丁文武加大译本，看看每个字背后的原文。',
   words='字词对应（原文 · 原形 · 字义）', same='用了同一个原文字的其他经文', times='{n}次',
   prev='上一', next='下一', chapters='章目录', open='在 Connect Bible 中打开', books='圣经目录', ot='旧约', nt='新约',
   tbook='{b} – 章目录 · 原文对照圣经 | Connect Bible', thome='Connect Bible – 含希伯来文、希腊文、拉丁文的12种语言对照圣经',
   dhome='用12种语言并排阅读圣经，对照希伯来文、希腊文原文与拉丁文武加大译本，查看每个字背后的原文。'),
 'ja': dict(bible='聖書', heb='ヘブライ語', grk='ギリシア語', lat='ラテン語ウルガタ',
   ch='{b} {c}章', vs='{b} {c}章{v}節', cite='{b} {c}:{v}',
   vlab='{v}節', clab='{c}章',
   tch='{n} – 口語訳・KJV・{o}原典対照 | Connect Bible',
   tvs='{n} – 口語訳・KJV・{o}原典対照 | Connect Bible',
   intro='{n}を口語訳・KJV・{o}原典・ラテン語ウルガタで一節ずつ並べて読み、言葉ごとの原語を確かめましょう。',
   words='言葉の対応（原語・辞書形・意味）', same='同じ原語が使われたほかの箇所', times='{n}回',
   prev='前へ', next='次へ', chapters='章の一覧', open='Connect Bible で開く', books='聖書の書', ot='旧約聖書', nt='新約聖書',
   tbook='{b} – 章の一覧・原典対照聖書 | Connect Bible', thome='Connect Bible – ヘブライ語・ギリシア語・ラテン語を含む12言語対照聖書',
   dhome='ヘブライ語・ギリシア語原典とラテン語ウルガタを含む12言語で聖書を並べて読み、言葉ごとの原語を調べましょう。'),
}

def pairs(a):
    return [(a[i], a[i + 1]) for i in range(0, len(a or []) - 1, 2)]

def content_word(morph):
    """명사·동사·형용사만 (관사·접속사·전치사 같은 기능어는 뺀다)"""
    if not morph: return False
    if '-' in morph or morph in ('CONJ', 'PREP', 'ADV', 'PRT', 'COND', 'INJ', 'ARAM', 'HEB'):
        return morph.split('-')[0] in ('N', 'V', 'A')     # 헬라어: N-NSM, V-AAI-3S, A-ASM
    segs = morph.split('/')
    segs[0] = segs[0][1:]                                 # 히브리어: 첫 글자는 언어(H/A)
    return any(sg[:1] in ('N', 'V', 'A') for sg in segs if sg)

def dump(path, d):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, separators=(',', ':'))

MAXK = 10      # 한 절에서 보일 낱말 대응 수(원어 기준)

def main(out):
    T = {}                 # 언어 → 책 → [장][절] 본문
    for l in set(LANGS) | {'en', 'la'}:
        T[l] = {}
        for g in range(11):
            p = os.path.join(D, f'{l}_{g}.json')
            if os.path.exists(p):
                for k, v in json.load(open(p, encoding='utf-8')).items():
                    T[l][int(k)] = v
    def tx(l, b, c, v):
        try:
            return T[l][B[b][4] if l == 'la' else b][c - 1][v - 1] or ''
        except (KeyError, IndexError, TypeError):
            return ''
    AL = {b: json.load(open(os.path.join(D, 'al%02d.json' % b), encoding='utf-8')) for b in range(66)}
    print('본문·정렬 읽음', flush=True)
    occ = defaultdict(list)          # 원어(Strong) → 쓰인 절
    for b in range(66):
        for c, ch in enumerate(AL[b].get('ow') or []):
            for v, ow in enumerate(ch or []):
                seen = set()
                for tk in (ow or '').split():
                    st = tk.split('|')[0]
                    if st and st not in seen:
                        seen.add(st); occ[st].append((b, c + 1, v + 1))
    print('원어 용례', len(occ), flush=True)
    S = os.path.join(out, 'seo')
    sm = {l: [] for l in LANGS}
    nfile = 0
    for b in range(66):
        al = AL[b]; og = al.get('og') or {}
        for c in range(1, B[b][5] + 1):
            try: nv = len(T['en'][b][c - 1])
            except (KeyError, IndexError): nv = 0
            if not nv: continue
            base = {'b': b, 'c': c, 'nv': nv, 'en': [], 'or': [], 'la': [], 'k': [], 'x': []}
            lw = {l: {'t': [], 'w': []} for l in LANGS if l != 'en'}
            for v in range(1, nv + 1):
                en, la = tx('en', b, c, v), tx('la', b, c, v)
                def g_(key):
                    try: return al[key][c - 1][v - 1] or ''
                    except (KeyError, IndexError, TypeError): return ''
                orr, ow = g_('or'), g_('ow')
                try: rec = al['v'][c - 1][v - 1] or {}
                except (KeyError, IndexError, TypeError): rec = {}
                O = ow.split(); ot = toks(orr); et = toks(en); lt = toks(la)
                o2e = defaultdict(set)
                for o, e in pairs(rec.get('or')): o2e[o].add(e)
                e2 = {}
                for k in ['la'] + [l for l in LANGS if l != 'en']:
                    m = defaultdict(set)
                    for x, e in pairs(rec.get(k)): m[e].add(x)
                    e2[k] = m
                ks, xs_l, keys = [], {l: [] for l in lw}, []
                for o, tk in enumerate(O):
                    f = tk.split('|'); strong = f[0]; morph = f[1] if len(f) > 1 else ''
                    if not content_word(morph) or o >= len(ot): continue
                    es = sorted(o2e.get(o, ()))
                    ew = ' '.join(et[e] for e in es if e < len(et))
                    if not ew: continue
                    g = og.get(strong) or ['', '', '', '']
                    law = ' '.join(lt[x] for x in sorted({x for e in es for x in e2['la'].get(e, ())}) if x < len(lt))
                    ks.append([ot[o], g[0], g[1], re.sub(r'[A-Z]$', '', strong), g[2], ew, law])
                    n = len(occ.get(strong, ()))
                    if 2 <= n <= 400: keys.append((n, strong, ot[o], g))
                    if len(ks) >= MAXK: break
                # 같은 원어가 쓰인 다른 구절: 드문 낱말 두 개, 여러 책에서 고루 다섯 곳
                same = []
                for n, strong, word, g in sorted(keys)[:2]:
                    refs, seenb = [], set()
                    for r in occ[strong]:
                        if r == (b, c, v) or r[0] in seenb: continue
                        seenb.add(r[0]); refs.append(list(r))
                        if len(refs) >= 5: break
                    for r in occ[strong]:
                        if len(refs) >= 5: break
                        if r != (b, c, v) and list(r) not in refs: refs.append(list(r))
                    if refs: same.append([g[0] or word, g[2], n, refs])
                base['en'].append(en); base['or'].append(orr); base['la'].append(la)
                base['k'].append(ks); base['x'].append(same)
                # 언어마다: 본문과, 위 낱말 대응 각각에 맞는 그 언어 낱말
                for l in lw:
                    t = tx(l, b, c, v); tt = toks(t)
                    lw[l]['t'].append(t)
                    row = []
                    kept = 0
                    for o, tk in enumerate(O):
                        f = tk.split('|'); morph = f[1] if len(f) > 1 else ''
                        if not content_word(morph) or o >= len(ot): continue
                        es = sorted(o2e.get(o, ()))
                        if not ' '.join(et[e] for e in es if e < len(et)): continue
                        row.append(' '.join(tt[x] for x in sorted({x for e in es for x in e2[l].get(e, ())}) if x < len(tt)))
                        kept += 1
                        if kept >= MAXK: break
                    lw[l]['w'].append(row)
                # 절 주소는 사이트맵에 넣지 않는다 — 9개 언어 합쳐 29만 개를 올렸더니 새 도메인이라 구글이 330개쯤만
                # 둘러보고 대부분 '크롤링됨 - 색인 안 됨'으로 뺐다. 절 페이지는 그 장 페이지 내용과 거의 겹친다.
                # 사이트맵은 장·책·언어 첫 페이지(약 1만 1천 개)만 — 절 페이지는 장 페이지의 절 제목 링크로 찾아간다.
            dump(os.path.join(S, 'base', SLUG[b], f'{c}.json'), base); nfile += 1
            for l in lw:
                dump(os.path.join(S, l, SLUG[b], f'{c}.json'), lw[l]); nfile += 1
            for l in LANGS: sm[l].append(f'/{l}/{SLUG[b]}/{c}')
        for l in LANGS: sm[l].append(f'/{l}/{SLUG[b]}')
    # 언어별 틀과 책 이름
    for l in LANGS:
        idx = dict(L10N[l]); idx['l'] = l; idx['ver'] = VER[l]
        idx['books_h'] = L10N[l]['books']
        idx['books'] = [[SLUG[b], bname(l, b), babbr(l, b), B[b][5]] for b in range(66)]
        dump(os.path.join(S, l, 'index.json'), idx); nfile += 1
    # 사이트맵 · robots
    for l in LANGS:
        with open(os.path.join(out, f'sitemap-{l}.xml'), 'w', encoding='utf-8') as f:
            f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
            for u in [f'/{l}/'] + sorted(set(sm[l]), key=sm[l].index):
                f.write(f'<url><loc>{SITE}{u}</loc></url>\n')
            f.write('</urlset>\n')
    with open(os.path.join(out, 'sitemap.xml'), 'w', encoding='utf-8') as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
        for l in LANGS: f.write(f'<sitemap><loc>{SITE}/sitemap-{l}.xml</loc></sitemap>\n')
        f.write('</sitemapindex>\n')
    with open(os.path.join(out, 'robots.txt'), 'w', encoding='utf-8') as f:
        f.write(f'User-agent: *\nAllow: /\nDisallow: /seo/\nSitemap: {SITE}/sitemap.xml\n')
    print('SEO 조각', nfile, '개 ·', sum(len(v) + 1 for v in sm.values()), '주소', flush=True)

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(R, 'dist-web'))
