#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""사용법 안내(guide/{언어}.html) — 카드 11장. 화면 전체가 아니라 '볼 곳만' 잘라 크게 보여 준다.

  python3 tools/build_help.py                 # 찍고 만든다 (앱판 휴대폰 · 웹판 데스크톱, 메뉴 언어 전부)
  python3 tools/build_help.py --lang ko       # 한 언어만 찍기
  python3 tools/build_help.py --html          # 찍지 않고 HTML 만

한 카드 = 그림 1~2장 + 큰 제목 + 한두 줄 설명.
  - 그림은 지금 앱을 띄워 그 부분(절 한 줄, 팝업, 단추 둘레)만 잘라 찍는다.
  - 누를 곳·가리킬 곳은 찍는 순간 요소의 실제 자리를 재어 테두리와 번호표로 덧그린다(그림에 굽지 않는다).
  - 밑줄의 뜻은 그림이 아니라 앱과 같은 글꼴·색으로 직접 그린다.
글은 tools/guide/help_i18n.py, 모양은 tools/guide/help.css·help.js.
결과: 앱판 web/guide/, 웹판 tools/webassets/guide/ (make_web.py 가 dist-web/guide 로 옮긴다).
찍은 원본은 tools/guide/shots_help/ (저장소에 올리지 않는다).
"""
import argparse, html, json, os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.dirname(HERE)
G = os.path.join(HERE, 'guide')
SH = os.path.join(G, 'shots_help')
sys.path.insert(0, HERE)
sys.path.insert(0, G)
import build_guide as bg   # serve, nav, to_verse, mark, wc, tap, open_set, check_lang, W04·W07·W08

# 판: (웹 자료, 화면 크기, 배율)
ED = {'app': ('app', (390, 844), 3), 'web': ('web', (1280, 820), 2)}


def clip_of(pg, sel, pad=10, maxh=None, top=None):
    """sel 의 자리(화면에 보이는 만큼)를 둘레 pad 만큼 넓혀 자를 네모로"""
    b = pg.locator(sel).first.bounding_box()
    assert b, f'자를 곳이 없음: {sel}'
    vw, vh = pg.viewport_size['width'], pg.viewport_size['height']
    x0, y0 = max(0, b['x'] - pad), max(0, b['y'] - pad)
    x1, y1 = min(vw, b['x'] + b['width'] + pad), min(vh, b['y'] + b['height'] + pad)
    if top is not None:
        y0 = max(0, top)
    if maxh and y1 - y0 > maxh:
        y1 = y0 + maxh
    return {'x': x0, 'y': y0, 'width': x1 - x0, 'height': y1 - y0}


def union(*cs):
    x0 = min(c['x'] for c in cs); y0 = min(c['y'] for c in cs)
    x1 = max(c['x'] + c['width'] for c in cs); y1 = max(c['y'] + c['height'] for c in cs)
    return {'x': x0, 'y': y0, 'width': x1 - x0, 'height': y1 - y0}


def marks_in(pg, clip, items):
    """[(선택자, 이름표, 꼴)] → 자른 그림 안의 % 자리 [x, y, w, h, 이름표, 꼴] (꼴: tap=누를 곳, ring=가리킬 곳)"""
    out = []
    for sel, label, kind in items:
        b = pg.locator(sel).first.bounding_box()
        if not b:
            continue
        p = 4
        out.append([round((b['x'] - p - clip['x']) / clip['width'] * 100, 2), round((b['y'] - p - clip['y']) / clip['height'] * 100, 2),
                    round((b['width'] + 2 * p) / clip['width'] * 100, 2), round((b['height'] + 2 * p) / clip['height'] * 100, 2),
                    label, kind])
    return out


def text_of(pg, sel):
    return (pg.locator(sel).first.inner_text() or '').strip().strip('.,;:·。、，')


def scenes(web, lang):
    """그림 열쇠 → 함수(pg) → (자를 네모, [(선택자, 이름표 열쇠 또는 글, 꼴)], {읽은 글})"""
    hide = lambda pg: pg.add_style_tag(content='#rpChip{display:none!important}')

    def parallel(pg):
        row = '.row[data-a="v1"]'
        cs = list(dict.fromkeys(('or', 'la', 'en', lang)))
        tags = [(f'{row} .cell.{c} .tag', text_of(pg, f'{row} .cell.{c} .tag') + '|@lang_' + c, 'key') for c in cs if pg.locator(f'{row} .cell.{c} .tag').count()]
        return clip_of(pg, row, 8), tags, {}

    def tap1(pg):
        bg.nav(pg, 42, 3, 16); bg.to_verse(pg, 16); hide(pg)
        sel, w = bg.mark(pg, 16, bg.wc(lang, bg.W04))
        return clip_of(pg, '.row[data-a="v16"]', 8), [(sel, '@once', 'tap')], {'w04': w}

    def tap1b(pg):
        bg.nav(pg, 42, 3, 16); bg.to_verse(pg, 16); hide(pg)
        sel, w = bg.mark(pg, 16, bg.wc(lang, bg.W04)); bg.tap(pg, sel)
        return clip_of(pg, '.row[data-a="v16"]', 8), [(sel, '@once', 'tap')], {'w04': w}

    def dict2(pg):
        bg.nav(pg, 42, 1, 1); hide(pg)
        sel, w = bg.mark(pg, 1, [('or', 'λόγος', None)]); bg.tap(pg, sel, 2)
        return clip_of(pg, '#lxp', 0, maxh=pg.viewport_size['height'] * (0.62 if not web else 0.9)), [], {}

    def place(pg):
        bg.nav(pg, 39, 2, 1); hide(pg)
        sel, w = bg.mark(pg, 1, bg.wc(lang, bg.W07, 'pl')); bg.tap(pg, sel, 2)
        pg.evaluate('()=>{const e=document.querySelector("#lxp .map, #lxp [class*=map]");if(e)e.scrollIntoView({block:"center"});}')
        pg.wait_for_timeout(1200)
        return clip_of(pg, '#lxp', 0), [], {'w07': w}

    def person(pg):
        bg.nav(pg, 39, 2, 1); hide(pg)
        sel, w = bg.mark(pg, 1, bg.wc(lang, bg.W08, 'pn')); bg.tap(pg, sel, 2)
        return clip_of(pg, '#lxp', 0, maxh=pg.viewport_size['height'] * (0.66 if not web else 0.9)), [], {'w08': w}

    def atlas(pg):
        bg.nav(pg, 1, 25, 10); bg.to_verse(pg, 10); hide(pg)
        sel, w = bg.mark(pg, 10, [(lang, '궤를' if lang == 'ko' else None, 'tm'), ('en', None, 'tm'), ('or', None, 'tm')]); bg.tap(pg, sel, 2)
        pg.evaluate('()=>{const e=document.querySelector("#lxp figure.axp");if(e)e.scrollIntoView({block:"center"});}')
        pg.wait_for_timeout(1200)
        return clip_of(pg, '#lxp', 0), [], {'w09': w}

    def langs_btn(pg):
        hide(pg)
        if web:
            c = clip_of(pg, '#webSet', 0)
            c = {'x': c['x'] - 260, 'y': 0, 'width': c['width'] + 270, 'height': c['y'] + c['height'] + 14}
            return c, [('#webSet', '@open_set', 'tap')], {}
        c = clip_of(pg, '#cols', 10)
        return c, [('.lt-add', '@open_langs', 'tap')], {}

    def langs_list(pg):
        bg.open_set(pg, web)
        add = 'fr' if lang == 'de' else 'de'
        sel, name = bg.check_lang(pg, add, click=False)
        pg.evaluate('()=>{const b=document.querySelector("[data-gt=\\"1\\"]");b&&b.closest("ul,ol,#stCols")&&b.closest("ul,ol,#stCols").scrollIntoView({block:"center"});}')
        pg.wait_for_timeout(600)
        c = clip_of(pg, '#stCols', 6, maxh=pg.viewport_size['height'] * 0.55)
        return c, [(sel, '@tick', 'tap')], {'lang': name}

    def bulb(pg):
        hide(pg)
        c = clip_of(pg, 'main .head', 4)
        return c, [('#bkb', '@book_info', 'tap')], {}

    def book(pg):
        bg.tap(pg, '#bkb')
        return clip_of(pg, '#lxp', 0, maxh=pg.viewport_size['height'] * (0.62 if not web else 0.9)), [], {}

    def quote(pg):
        bg.nav(pg, 22, 7, 14); bg.to_verse(pg, 14); hide(pg)
        return clip_of(pg, '.row[data-a="v14"]', 8), [('.row[data-a="v14"] .xr-btn', '@quoted', 'tap')], {}

    def memo(pg):
        hide(pg)
        c = clip_of(pg, '.row[data-a="v1"]', 8)
        return c, [('.row[data-a="v1"] .memo-btn', '@write', 'tap')], {}

    def report(pg):
        sel, w = bg.mark(pg, 1, [('en', None, None)]); bg.tap(pg, sel)
        pg.wait_for_timeout(600)
        c = union(clip_of(pg, '#rpChip', 12), clip_of(pg, '.row[data-a="v1"]', 4))
        return c, [('#rpChip', '@report', 'tap')], {}

    def appdl(pg):
        pg.locator('#webDl').click(); pg.wait_for_timeout(900)
        return clip_of(pg, '#appDlg .ad-card', 0), [], {}

    S = dict(parallel=parallel, tap1=tap1, tap1b=tap1b, dict2=dict2, place=place, person=person, atlas=atlas,
             langs_btn=langs_btn, langs_list=langs_list, bulb=bulb, book=book, quote=quote, report=report)
    if not web:
        S['memo'] = memo
    else:
        S['appdl'] = appdl
    return S


def capture(eds, langs):
    from playwright.sync_api import sync_playwright
    tmp = f'/tmp/_help_web_{os.getpid()}'
    if 'web' in eds:
        subprocess.run([sys.executable, os.path.join(HERE, 'make_web.py'), tmp], check=True, stdout=subprocess.DEVNULL)
    roots = {'app': os.path.join(R, 'web'), 'web': tmp}
    os.makedirs(SH, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=shutil.which('google-chrome') or None, args=['--no-sandbox', '--hide-scrollbars'])
        for e in eds:
            src, (w, h), dsf = ED[e]
            srv, port = bg.serve(roots[src])
            for lang in langs:
                meta = {'marks': {}, 'read': {}, 'size': {}}
                for key, f in scenes(e == 'web', lang).items():
                    for attempt in range(2):
                        ctx = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=dsf, is_mobile=e == 'app', has_touch=e == 'app')
                        pg = ctx.new_page()
                        try:
                            pg.goto(f'http://127.0.0.1:{port}/index.html?lang={lang}&ob=0')
                            pg.wait_for_timeout(3500)
                            if 'books' not in meta:
                                meta['books'] = pg.evaluate('[...document.querySelectorAll("#book option")].map(o=>o.text)')
                                meta['go'] = text_of(pg, '#go')
                            clip, items, read = f(pg)
                            pg.wait_for_timeout(500)
                            meta['marks'][key] = marks_in(pg, clip, items)
                            meta['read'].update(read)
                            meta['size'][key] = [round(clip['width']), round(clip['height'])]
                            pg.screenshot(path=os.path.join(SH, f'{lang}-{e}-{key}.png'), clip=clip)
                            ctx.close()
                            break
                        except Exception as x:
                            ctx.close()
                            if attempt:
                                raise
                            print('다시', lang, e, key, str(x)[:160], flush=True)
                json.dump(meta, open(os.path.join(SH, f'{lang}-{e}.json'), 'w'), ensure_ascii=False)
                print(e, lang, '끝', flush=True)
            srv.shutdown()
        b.close()


# ── HTML ────────────────────────────────────────────────────────────────
# 카드: (열쇠, [그림 열쇠…]) — 글은 help_i18n.py 의 cards[열쇠]
CARDS_APP = [('parallel', ['parallel']), ('tap1', ['tap1b']), ('tap2', ['dict2']), ('lines', []),
             ('place', ['place']), ('person', ['person']), ('atlas', ['atlas']), ('langs', ['langs_btn', 'langs_list']),
             ('deeper', ['bulb', 'quote']), ('memo', ['memo']), ('help', ['report'])]
CARDS_WEB = [c if c[0] != 'memo' else ('more', ['appdl']) for c in CARDS_APP]


def build(ed, langs):
    from PIL import Image
    from help_i18n import L
    web = ed == 'web'
    out = os.path.join(R, 'tools', 'webassets', 'guide') if web else os.path.join(R, 'web', 'guide')
    if os.path.isdir(out):
        shutil.rmtree(out)
    os.makedirs(os.path.join(out, 'img'))
    css = open(os.path.join(G, 'help.css'), encoding='utf-8').read()
    js = open(os.path.join(G, 'help.js'), encoding='utf-8').read()
    e_ = html.escape
    for lang in langs:
        X = L[lang]
        meta = json.load(open(os.path.join(SH, f'{lang}-{ed}.json')))
        rd = dict(meta['read'])
        # 낱말 꼬리 다듬기: 일본어 조사(で·の…), 중국어 앞 '的'
        for k in ('w07', 'w08', 'w09'):
            v = rd.get(k, '')
            if lang == 'ja':
                v = re.sub(r'[でのにをはがへと]+$', '', v)
            if lang == 'zh':
                v = re.sub(r'^的', '', v)
            rd[k] = v
        books = meta['books']
        sub = {'go': meta['go'], 'lang': rd.get('lang', ''), 'w04': rd.get('w04', ''), 'w07': rd.get('w07', ''),
               'w08': rd.get('w08', ''), 'w09': rd.get('w09', ''),
               'jn316': f'{books[42]} 3:16', 'isa714': f'{books[22]} 7:14'}
        T = X['tap_web' if web else 'tap']
        cards = []
        for key, imgs in (CARDS_WEB if web else CARDS_APP):
            c = X['cards'][key]
            title, body = c[0], c[1]
            if isinstance(body, dict):
                body = body['web' if web else 'app']
            for k, v in sub.items():
                title, body = title.replace('{' + k + '}', v), body.replace('{' + k + '}', v)
            body = body.replace('{T}', T)
            if lang not in ('ko', 'zh', 'ja'):   # 문장 첫 글자는 대문자로
                body = re.sub(r'(^|[.!?]\s+)([a-zà-ÿ])', lambda m: m.group(1) + m.group(2).upper(), body)
            panels = []
            for n, ik in enumerate(imgs):
                im = Image.open(os.path.join(SH, f'{lang}-{ed}-{ik}.png')).convert('RGB')
                mw = 1100 if web else 900
                if im.width > mw:
                    im = im.resize((mw, round(im.height * mw / im.width)), Image.LANCZOS)
                rel = f'img/{lang}-{ed}-{ik}.webp'
                im.save(os.path.join(out, rel), 'WEBP', quality=80, method=6)
                ms = []
                for x, y, w, h, lab, kind in meta['marks'].get(ik, []):
                    pre = ''
                    if '|' in lab:
                        pre, lab = lab.split('|', 1)
                    if lab.startswith('@'):
                        lab = X['labels'].get(lab[1:], '').replace('{lang}', sub['lang'])
                    if pre:
                        lab = pre + '|' + lab
                    ms.append([x, y, w, h, lab, kind])
                cap = c[2][n] if len(c) > 2 and n < len(c[2]) else ''
                panels.append({'src': rel, 'w': im.width, 'h': im.height, 'marks': ms, 'cap': cap})
            cards.append({'key': key, 'title': title, 'body': body, 'panels': panels})
        # 밑줄 카드에 쓰는 보기 낱말 (메뉴 언어 본문에 있는 것)
        legend = [['pn', rd.get('w08') or X['ex']['pn'], X['legend']['pn']], ['pl', rd.get('w07') or X['ex']['pl'], X['legend']['pl']],
                  ['tm', rd.get('w09') or X['ex']['tm'], X['legend']['tm']], ['la', 'Verbum', X['legend']['la']],
                  ['ot', 'Ἄρτεμις', X['legend']['ot']]]
        data = json.dumps({'cards': cards, 'legend': legend, 'ui': {k: X[k] for k in ('prev', 'next', 'of', 'done', 'twice')}},
                          ensure_ascii=False)
        hl = {'zh': 'zh-Hant'}.get(lang, lang)
        doc = (f'<!doctype html><html lang="{hl}"><head><meta charset="utf-8">'
               '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
               f'<title>Connect Bible · {e_(X["title"])}</title>'
               '<script>if(/[?&]inapp=1/.test(location.search))document.documentElement.classList.add("inapp")</script>'
               f'<style>\n{css}</style></head><body class="{"web" if web else "app"}">'
               f'<main class="deck" aria-roledescription="carousel" aria-label="{e_(X["title"])}"></main>'
               f'<nav class="ctl"><button type="button" class="prev" aria-label="{e_(X["prev"])}">‹</button>'
               '<div class="dots" role="tablist"></div>'
               f'<button type="button" class="next" aria-label="{e_(X["next"])}">›</button></nav>'
               f'<div class="zoom" hidden><button type="button" aria-label="{e_(X["close"])}">×</button><img alt=""></div>'
               f'<script>const D={data};\n{js}</script></body></html>')
        open(os.path.join(out, f'{lang}.html'), 'w', encoding='utf-8').write(doc)
    langs_all = sorted({f.split('.')[0] for f in os.listdir(out) if f.endswith('.html')})
    open(os.path.join(out, 'index.html'), 'w', encoding='utf-8').write(
        '<!doctype html><meta charset="utf-8"><title>Connect Bible</title><script>'
        f'const L={json.dumps(langs_all)};let l=(new URLSearchParams(location.search).get("lang")||'
        '(()=>{try{return localStorage.getItem("bp_lang")}catch(e){return null}})()||navigator.language||"en").slice(0,2).toLowerCase();'
        'if(l==="in")l="id";if(!L.includes(l))l=L.includes("en")?"en":L[0];location.replace(l+".html"+location.search+location.hash);</script>')
    tot = sum(os.path.getsize(os.path.join(out, 'img', f)) for f in os.listdir(os.path.join(out, 'img')))
    print(f'{out}: {len(langs)}개 언어, 그림 {len(os.listdir(os.path.join(out, "img")))}장 {tot / 1e6:.1f}MB')


if __name__ == '__main__':
    from help_i18n import L as _L
    ap = argparse.ArgumentParser()
    ap.add_argument('--lang', default='')
    ap.add_argument('--ed', default='app,web')
    ap.add_argument('--html', action='store_true')
    a = ap.parse_args()
    langs = a.lang.split(',') if a.lang else list(_L)
    eds = a.ed.split(',')
    if not a.html:
        capture(eds, langs)
    for e in eds:
        build(e, [l for l in langs if os.path.exists(os.path.join(SH, f'{l}-{e}.json'))] if not a.html else
              [l for l in _L if os.path.exists(os.path.join(SH, f'{l}-{e}.json'))])
