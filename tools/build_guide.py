#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""사용법 안내(guide/index.html)를 실제 화면으로 만든다.

  python3 tools/build_guide.py            # 화면을 새로 찍고(오래 걸림) 안내 HTML 을 만든다
  python3 tools/build_guide.py --only app # 한 판만 다시 찍기 (app·tablet·web·mweb)
  python3 tools/build_guide.py --html     # 찍어 둔 그림으로 HTML 만 다시

처음 안을 Connect Bible 사용자 안내 v2(ChatGPT 로 만든 독립 HTML)에서 받아, 모양(tools/guide/guide.css)과
움직임(tools/guide/guide.js)은 그대로 쓰고 다음을 바꿨다.
  - 그림은 이 도구가 지금 앱을 띄워 찍는다. 반짝이는 표시(누를 곳)의 좌표도 손으로 적지 않고
    그 순간 요소의 실제 자리에서 잰다 → 화면이 바뀌면 이 도구만 다시 돌리면 맞는다.
  - 모바일 웹(800px 이하)은 앱 화면을 빌려 쓰지 않고 웹페이지판을 휴대폰 크기로 찍는다.
  - 모든 '결과' 단계 앞에 '누를 곳' 단계를 둔다(책 정보·구약 인용·설정도).
결과
  앱판  web/guide/            (휴대폰 app-*, 태블릿 tablet-*) — 앱에 들어간다
  웹판  tools/webassets/guide/ (데스크톱 web-*, 모바일 웹 mweb-*) — make_web.py 가 guide/ 로 옮긴다
  찍은 원본은 tools/guide/shots/ (저장소에는 안 올린다)
필요: playwright(python), google-chrome
"""
import argparse, functools, html, http.server, json, os, re, shutil, socketserver, subprocess, sys, threading

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.dirname(HERE)
G = os.path.join(HERE, 'guide')
SHOTS = os.path.join(G, 'shots')
# 판: (웹 자료, 화면 크기, 배율, 모바일)
DEV = {'app': ('app', (430, 932), 2, True), 'tablet': ('app', (1024, 1366), 1.5, True),
       'web': ('web', (1440, 900), 1.5, False), 'mweb': ('web', (390, 844), 2, True)}

# ── 화면 찍기 ────────────────────────────────────────────────────────────
class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


def serve(root):
    s = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(_Q, directory=root))
    s.daemon_threads = True
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s, s.server_address[1]


def nav(pg, b, c, v=1):
    pg.evaluate('''([b,c,v])=>{const B=document.getElementById("book");B.value=String(b);B.dispatchEvent(new Event("change"));
      const C=document.getElementById("chap");C.value=String(c);C.dispatchEvent(new Event("change"));
      document.getElementById("verse").value=String(v);document.getElementById("go").click();}''', [b, c, v])
    pg.wait_for_timeout(2500)


def to_verse(pg, v):
    pg.evaluate('''(v)=>{const r=document.querySelector(`.row[data-a="v${v}"]`);if(!r)return;
      const top=r.getBoundingClientRect().top+scrollY-(document.querySelector("main .head")?.getBoundingClientRect().bottom||150)-8;
      window.scrollTo(0,Math.max(0,top));window.dispatchEvent(new Event("scroll"));}''', v)
    pg.wait_for_timeout(800)


# 단계: (단계 열쇠(i18n.py 의 steps), 그림 열쇠, 누를 곳 이름). 판마다 다른 단계는 '_app'/'_web' 을 붙여 고른다.
STEPS = [
 ('01', [('read', '01', 'go'), ('next', '01', 'next')]),
 ('02', [('langs*', '01', 'langs'), ('pick', '02a', 'pick'), ('added', '02b', None)]),
 ('03', [('para*', '03', None)]),
 ('04', [('w_pick', '04a', 'w04'), ('w_res', '04b', None)]),
 ('05', [('or_pick', '05a', 'w05'), ('or_res', '05b', None)]),
 ('06', [('la_pick', '06a', 'w06'), ('la_res', '06b', None)]),
 ('07', [('pl_pick', '07a', 'w07'), ('pl_res', '07b', None)]),
 ('08', [('pn_pick', '08a', 'w08'), ('pn_res', '08b', None)]),
 ('09', [('tm_pick', '09a', 'w09'), ('tm_res', '09b', None), ('tm_pic', '09c', None)]),
 ('10', [('bulb', '01', 'bulb'), ('book', '10a', None), ('quote', '10c0', 'quote'), ('quoted', '10c', None)]),
 ('11', [('set*', '01', 'set'), ('setting', '10b', None)]),
]
# 누를 낱말: 메뉴 언어 본문에 있으면 그 낱말, 없으면 영어 본문의 낱말 (본문 열쇠, 찾을 글, 있어야 할 꼴)
W04 = {'ko': '사랑하사', 'en': 'loved', 'de': 'geliebt', 'fr': 'aimé', 'zh': '愛', 'ja': '愛', 'es': 'amó', 'pt': 'amou', 'it': 'amato'}
W07 = {'ko': '베들레헴', 'en': 'Bethlehem', 'de': 'Bethlehem', 'fr': 'Bethléhem', 'zh': '伯利恆', 'ja': 'ベツレヘム', 'es': 'Belén', 'pt': 'Belém', 'it': 'Betleem'}
W08 = {'ko': '헤롯', 'en': 'Herod', 'de': 'Herodes', 'fr': 'Hérode', 'zh': '希律', 'ja': 'ヘロデ', 'es': 'Herodes', 'pt': 'Herodes', 'it': 'Erode'}


def mark(pg, v, cands):
    """후보 [(본문 열쇠, 글 또는 None, 꼴 또는 None)] 가운데 처음 찾은 낱말에 표시(data-gt)를 단다 → (선택자, 낱말)"""
    for l, t, cls in cands:
        w = pg.evaluate('''([v,l,t,c])=>{document.querySelectorAll('[data-gt]').forEach(x=>x.removeAttribute('data-gt'));
          const w=[...document.querySelectorAll(`.row[data-a="v${v}"] .cell .w[data-l="${l}"]`)]
            .find(x=>(!t||x.textContent.normalize('NFC').includes(t.normalize('NFC')))&&(!c||x.classList.contains(c)));
          if(!w)return null;w.setAttribute('data-gt','1');return w.textContent;}''', [v, l, t, cls])
        if w:
            return '[data-gt="1"]', w
    raise AssertionError(f'낱말을 못 찾음 {v} {cands}')


def wc(lang, table, cls=None):
    c = []
    if lang in table:
        c.append((lang, table[lang], cls))
    c.append(('en', table['en'], cls))
    return c


def tap(pg, sel, n=1):
    for i in range(n):
        pg.locator(sel).first.click()
        pg.wait_for_timeout(900 if i < n - 1 else 2500)


def open_set(pg, web):
    pg.locator('#webSet' if web else '.lt-add').first.click()
    pg.wait_for_timeout(1500)


def check_lang(pg, k, click=True):
    """설정 › 본문 언어에서 k 언어의 체크 상자(보이게 굴린다) → (선택자, 언어 이름)"""
    name = pg.evaluate('''([k,c])=>{document.querySelectorAll('[data-gt]').forEach(x=>x.removeAttribute('data-gt'));
      const b=document.querySelector(`#stCols input[data-k="${k}"]`);if(!b)return null;b.setAttribute('data-gt','1');
      b.scrollIntoView({block:"center"});if(c&&!b.checked)b.click();
      const li=b.closest("li");return li&&li.querySelector("b")?li.querySelector("b").textContent:k;}''', [k, click])
    assert name, f'언어 상자를 못 찾음 {k}'
    pg.wait_for_timeout(800)
    return '[data-gt="1"]', name


def lx_scroll(pg, sel):
    pg.evaluate('(s)=>{const e=document.querySelector("#lxp "+s);if(e)e.scrollIntoView({block:"center"});}', sel)
    pg.wait_for_timeout(1200)


def scenes(web, lang):
    """그림 열쇠 → 함수(pg). 함수는 찍기 직전 상태를 만들고, 누를 곳이 있으면 {이름: (선택자, 이름표 또는 None)}"""
    add = 'fr' if lang == 'de' else 'de'
    more = [k for k in ['de', 'zh', 'ja', 'fr', 'es'] if k != lang][:4 if lang in W04 else 5]

    def s01(pg):
        go = pg.locator('#go').inner_text().strip()
        st = (pg.locator('#webSet').get_attribute('aria-label') if web else pg.locator('#tabs button').nth(2).inner_text()).strip()
        return {'go': ('#go', go), 'next': ('#cnext', None), 'bulb': ('#bkb', None), 'langs': ('#webSet' if web else '.lt-add', None),
                'set': ('#webSet' if web else '#tabs button >> nth=2', st)}
    def s02a(pg):
        open_set(pg, web); return {'pick': check_lang(pg, add, click=False)}
    def s02b(pg):
        open_set(pg, web); check_lang(pg, add); pg.keyboard.press('Escape'); pg.wait_for_timeout(2000)
        pg.evaluate('window.scrollTo(0,0)')
    def s03(pg):
        open_set(pg, web)
        for k in more: check_lang(pg, k)
        pg.keyboard.press('Escape'); pg.wait_for_timeout(2000); nav(pg, 42, 1, 1)
    def s04a(pg):
        nav(pg, 42, 3, 16); to_verse(pg, 16); return {'w04': mark(pg, 16, wc(lang, W04))}
    def s04b(pg):
        nav(pg, 42, 3, 16); to_verse(pg, 16); tap(pg, mark(pg, 16, wc(lang, W04))[0])
    def s05a(pg):
        nav(pg, 42, 1, 1); m = mark(pg, 1, [('or', 'λόγος', None)]); tap(pg, m[0]); return {'w05': m}
    def s05b(pg):
        nav(pg, 42, 1, 1); tap(pg, mark(pg, 1, [('or', 'λόγος', None)])[0], 2)
    def s06a(pg):
        m = mark(pg, 1, [('la', 'creavit', None)]); tap(pg, m[0]); return {'w06': m}
    def s06b(pg):
        tap(pg, mark(pg, 1, [('la', 'creavit', None)])[0], 2)
    def s07a(pg):
        nav(pg, 39, 2, 1); m = mark(pg, 1, wc(lang, W07, 'pl')); tap(pg, m[0]); return {'w07': m}
    def s07b(pg):
        nav(pg, 39, 2, 1); tap(pg, mark(pg, 1, wc(lang, W07, 'pl'))[0], 2); lx_scroll(pg, '.map, [class*=map]')
    def s08a(pg):
        nav(pg, 39, 2, 1); m = mark(pg, 1, wc(lang, W08, 'pn')); tap(pg, m[0]); return {'w08': m}
    def s08b(pg):
        nav(pg, 39, 2, 1); tap(pg, mark(pg, 1, wc(lang, W08, 'pn'))[0], 2)
    T09 = [(lang, '궤를' if lang == 'ko' else None, 'tm'), ('en', None, 'tm'), ('or', None, 'tm')]
    def s09a(pg):
        nav(pg, 1, 25, 10); to_verse(pg, 10); return {'w09': mark(pg, 10, T09)}
    def s09b(pg):
        nav(pg, 1, 25, 10); to_verse(pg, 10); tap(pg, mark(pg, 10, T09)[0], 2)
    def s09c(pg):
        s09b(pg); lx_scroll(pg, 'figure.axp')
    def s10a(pg):
        tap(pg, '#bkb')
    def s10b(pg):
        if web: pg.locator('#webSet').click()
        else: pg.locator('#tabs button').nth(2).click()
        pg.wait_for_timeout(1500)
    def s10c0(pg):
        nav(pg, 22, 7, 14); to_verse(pg, 14); return {'quote': ('.row[data-a="v14"] .xr-btn', None)}
    def s10c(pg):
        s10c0(pg); tap(pg, '.row[data-a="v14"] .xr-btn')
    return {k[1:]: f for k, f in locals().items() if k.startswith('s') and k[1:2].isdigit()}


def rect(pg, sel, vp):
    """선택자의 자리를 화면에 대한 % 로: [가운데 x, 가운데 y, 너비, 높이]"""
    b = pg.locator(sel).first.bounding_box()
    assert b, f'자리를 못 잼: {sel}'
    W, H = vp
    pad = 6
    return [round((b['x'] + b['width'] / 2) / W * 100, 1), round((b['y'] + b['height'] / 2) / H * 100, 1),
            round((b['width'] + pad * 2) / W * 100, 1), round((b['height'] + pad * 2) / H * 100, 1)]


def capture(devs, langs):
    from playwright.sync_api import sync_playwright
    tmp = '/tmp/_guide_web'
    if not os.path.isdir(tmp) or any(DEV[d][0] == 'web' for d in devs):
        subprocess.run([sys.executable, os.path.join(HERE, 'make_web.py'), tmp + '_' + '_'.join(devs)], check=True, stdout=subprocess.DEVNULL)
    roots = {'app': os.path.join(R, 'web'), 'web': tmp + '_' + '_'.join(devs)}
    os.makedirs(SHOTS, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=shutil.which('google-chrome') or None, args=['--no-sandbox', '--hide-scrollbars'])
        for d in devs:
            ed, vp, dsf, mob = DEV[d]
            srv, port = serve(roots[ed])
            for lang in langs:
                T, meta = {}, {}
                for key, f in scenes(ed == 'web', lang).items():
                    for attempt in range(2):
                        ctx = b.new_context(viewport={'width': vp[0], 'height': vp[1]}, device_scale_factor=dsf, is_mobile=mob,
                                            has_touch=mob, locale='ko-KR')
                        pg = ctx.new_page()
                        try:
                            pg.goto(f'http://127.0.0.1:{port}/index.html?lang={lang}&ob=0')
                            pg.wait_for_timeout(3500)
                            if not meta:
                                meta['books'] = pg.evaluate('[...document.querySelectorAll("#book option")].map(o=>o.text)')
                            tg = f(pg) or {}
                            pg.wait_for_timeout(600)
                            for name, (sel, label) in tg.items():
                                T[f'{key}|{name}'] = rect(pg, sel, vp) + [label]
                            pg.screenshot(path=os.path.join(SHOTS, f'{lang}-{d}-{key}.png'))
                            ctx.close()
                            break
                        except Exception as e:
                            ctx.close()
                            if attempt:
                                raise
                            print('다시', lang, d, key, str(e)[:120])
                json.dump({'targets': T, **meta}, open(os.path.join(SHOTS, f'{lang}-{d}.json'), 'w'), ensure_ascii=False)
                print(d, lang, '끝', flush=True)
            srv.shutdown()
        b.close()


# ── HTML 만들기 ──────────────────────────────────────────────────────────
def ref(lang, books, b, c, v=None):
    bk = books[b]
    if v is not None:
        return f'{bk} {c}:{v}'
    return {'ko': f'{bk} {c}장', 'zh': f'{bk} 第{c}章', 'ja': f'{bk} {c}章'}.get(lang, f'{bk} {c}')


def fill(lang, s, sub):
    s = re.sub(r'\{ref:([\d,]+)\}', lambda m: ref(lang, sub['books'], *map(int, m.group(1).split(','))), s)
    for k, v in sub.items():
        if isinstance(v, str):
            s = s.replace('{' + k + '}', v)
    if lang not in ('ko', 'zh', 'ja'):   # 문장 첫 글자를 대문자로
        s = re.sub(r'(^|[.!?]\s+)([a-zà-ÿ])', lambda m: m.group(1) + m.group(2).upper(), s)
    return s


def build(ed):
    from PIL import Image
    sys.path.insert(0, G)
    from i18n import L, LANGS
    web = ed == 'web'
    devs = ['web', 'mweb'] if web else ['app', 'tablet']
    out = os.path.join(R, 'tools', 'webassets', 'guide') if web else os.path.join(R, 'web', 'guide')
    if os.path.isdir(out):
        shutil.rmtree(out)
    os.makedirs(os.path.join(out, 'img'))
    shutil.copy(os.path.join(R, 'web', 'wordmark.png'), os.path.join(out, 'img', 'wordmark.png'))
    css = open(os.path.join(G, 'guide.css'), encoding='utf-8').read()
    js = open(os.path.join(G, 'guide.js'), encoding='utf-8').read()
    keys = sorted({s[1] for _, ss in STEPS for s in ss} | {'03', '04b', '07b'})
    for lang in LANGS:
        X = L[lang]
        images, targets, tops = {}, {}, {}
        for d in devs:
            jd = {'mweb': 'app'}.get(d, d)   # 안내 JS 는 좁은 웹 화면도 'app' 이라 부른다
            meta = json.load(open(os.path.join(SHOTS, f'{lang}-{d}.json')))
            TG = meta['targets']
            images[jd] = {}
            for k in keys:
                im = Image.open(os.path.join(SHOTS, f'{lang}-{d}-{k}.png')).convert('RGB')
                w = {'app': 640, 'mweb': 640, 'tablet': 960, 'web': 1600}[d]
                if im.width > w:
                    im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
                rel = f'img/{lang}-{d}-{k}.webp'
                im.save(os.path.join(out, rel), 'WEBP', quality=68 if not web else 74, method=6)
                images[jd][k] = rel
            mob = d != 'web'   # 앱·태블릿·모바일 웹은 '누르기', 데스크톱 웹은 '클릭'
            sub = {'books': meta['books'], 'T': X['T_app' if mob else 'T_web'], 't': X['t_app' if mob else 't_web']}
            for k, name in (('01|go', 'go'), ('01|set', 'set'), ('02a|pick', 'lang')):
                sub[name] = TG[k][4]
            targets[jd], tl = {}, []
            for no, ss in STEPS:
                steps = []
                for n, (sk, img, tname) in enumerate(ss):
                    sk = sk.replace('*', '_web' if web else '_app')
                    nm, tx = X['steps'][sk]
                    wsub = dict(sub)
                    if tname and tname.startswith('w'):
                        wsub['w'] = TG[f'{img}|{tname}'][4].strip('.,;:·。、，')
                    steps.append([nm, fill(lang, tx, wsub), img])
                    if tname:
                        r = TG.get(f'{img}|{tname}')
                        assert r, f'좌표 없음 {lang} {d} {img} {tname}'
                        lab = {'go': sub.get('go'), 'set': sub.get('set'), 'pick': r[4]}.get(tname) or \
                              (r[4].strip('.,;:·。、，') if tname.startswith('w') else X['lb_' + tname])
                        if tname == 'langs' and web:
                            lab = X['lb_set']
                        targets[jd][f'{no}:{n}'] = r[:4] + [lab]
                t = X['topics'][no]
                tl.append({'no': no, 'name': t[0], 'title': t[1], 'desc': t[2], 'steps': steps})
            tops[d] = tl
        main = tops['web' if web else 'app']
        e = html.escape
        nav_ = ''.join(f'<a href="#t{t["no"]}"><span>{t["no"]}</span>{e(t["name"])}</a>' for t in main)
        secs = ''.join(
            f'<section class="topic" id="t{t["no"]}" data-topic="{t["no"]}"><div class="topic-head"><span class="eyebrow">{t["no"]} / {e(t["name"])}</span>'
            f'<h2>{e(t["title"])}</h2><p>{e(t["desc"])}</p></div><div class="stepbar" aria-label="{e(X["steps_aria"])}"></div><div class="stage"><div class="shot">'
            f'<img data-key="{t["steps"][0][2]}" alt="{e(t["name"])}" loading="lazy" tabindex="0" role="button" aria-label="{e(X["zoom_aria"])}">'
            f'<button type="button" class="zoom">{e(X["zoom"])}</button></div><div class="instruction" aria-live="polite"><span class="num">1</span>'
            f'<div><strong></strong><p></p></div></div></div></section>' for t in main)
        kind = 'Web' if web else 'App'
        hero = (f'<section class="hero" id="top"><div><span class="eyebrow">Connect Bible / {kind} User Guide</span><h1>{X["h1"]}</h1>'
                f'<p>{e(X["hero_web" if web else "hero_app"])}</p><a class="primary" href="#guide">{e(X["cta"])}</a></div>'
                + ('<div class="hero-visual"><img data-key="04b" alt=""></div>' if web else '') + '</section>')
        extra = '' if web else (f'<div class="device" aria-label="{e(X["device_aria"])}"><button class="on" data-device="app" aria-pressed="true">{e(X["phone"])}</button>'
                                f'<button data-device="tablet" aria-pressed="false">{e(X["tablet"])}</button></div><p class="note">{e(X["note"])}</p>')
        G_ = {k: X[k] for k in ('tryit', 'hint_next', 'hint_last', 'done', 'practice')}
        data = (f'const G={json.dumps(G_, ensure_ascii=False)},topics={json.dumps(main, ensure_ascii=False)},'
                + (f'topicsM={json.dumps(tops["mweb"], ensure_ascii=False)},' if web else '')
                + f'images={json.dumps(images)},targets={json.dumps(targets, ensure_ascii=False)};\n')
        hl = {'zh': 'zh-Hant'}.get(lang, lang)
        doc = (f'<!doctype html><html lang="{hl}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
               f'<title>Connect Bible | {e(X["title_web" if web else "title_app"])}</title>'
               '<script>if(/[?&]inapp=1/.test(location.search))document.documentElement.classList.add("inapp")</script>'
               f'<style>\n{css}</style></head><body class="{"desktop" if web else "mobile"}">'
               f'<header class="top"><img src="img/wordmark.png" alt="Connect Bible" style="width:156px;height:auto;display:block"><small>{X["small_web" if web else "small_app"]}</small></header>'
               f'{hero}{extra}<main class="layout" id="guide"><nav class="nav"><p class="nav-title">{e(X["index"])}</p>{nav_}</nav>'
               f'<div class="guide">{secs}</div></main><footer class="foot">{e(X["foot"])}<br>{e(X["foot_web" if web else "foot_app"])}<br><a href="#top">{e(X["top"])}</a></footer>'
               f'<div class="lightbox" role="dialog" aria-label="{e(X["lb"])}" aria-hidden="true"><button aria-label="{e(X["close"])}">×</button><img alt=""></div>'
               f'<script>\n{data}{js}'
               'if(document.documentElement.classList.contains("inapp")&&innerWidth>=700){const b=document.querySelector(\'[data-device="tablet"]\');if(b)b.click();}\n'
               '</script></body></html>')
        open(os.path.join(out, f'{lang}.html'), 'w', encoding='utf-8').write(doc)
    # guide/index.html → 메뉴 언어(또는 ?lang, 브라우저 언어)의 안내로 넘긴다
    open(os.path.join(out, 'index.html'), 'w', encoding='utf-8').write(
        '<!doctype html><meta charset="utf-8"><title>Connect Bible</title><script>'
        f'const L={json.dumps(LANGS)};let l=(new URLSearchParams(location.search).get("lang")||'
        '(()=>{try{return localStorage.getItem("bp_lang")}catch(e){return null}})()||navigator.language||"en").slice(0,2).toLowerCase();'
        'if(l==="in")l="id";if(!L.includes(l))l="en";location.replace(l+".html"+location.search+location.hash);</script>')
    tot = sum(os.path.getsize(os.path.join(out, 'img', f)) for f in os.listdir(os.path.join(out, 'img')))
    print(f'{out}: 언어 {len(LANGS)}개, 그림 {len(os.listdir(os.path.join(out, "img")))}장 {tot / 1e6:.1f}MB')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', default='', help='찍을 판 (app,tablet,web,mweb)')
    ap.add_argument('--lang', default='', help='찍을 메뉴 언어 (ko,en,…)')
    ap.add_argument('--html', action='store_true', help='찍지 않고 HTML 만')
    a = ap.parse_args()
    sys.path.insert(0, G)
    from i18n import LANGS
    if not a.html:
        capture(a.only.split(',') if a.only else list(DEV), a.lang.split(',') if a.lang else LANGS)
    if a.html or not (a.only or a.lang):
        build('app'); build('web')
