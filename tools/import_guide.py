#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""사용법 안내 HTML(그림을 base64 로 품은 한 파일)을 앱에 넣을 꼴로 푼다.

  python3 tools/import_guide.py 앱안내.html 웹안내.html

- 그림을 파일로 꺼낸다(base64 는 3분의 1 더 크다). 이름은 images 표의 판·열쇠대로: img/app-04b.webp
- 앱 안내 → web/guide/        (앱에 들어간다. 웹페이지판에는 tools/make_web.py 가 빼고)
  웹 안내 → tools/webassets/guide/  (웹페이지판에만. make_web.py 가 dist-web/guide/ 로 옮긴다)
  두 판 모두 같은 주소 guide/index.html 로 연다.
- 앱 안에서 열 때(?inapp=1)는 위쪽 머리줄과 안내 속 온보딩 카드를 숨긴다 — 앱의 닫기 단추와
  겹치지 않게, 앱이 따로 온보딩을 보여 주므로. 넓은 화면이면 태블릿 화면으로 바꾼다.
"""
import base64, hashlib, json, os, re, shutil, sys

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')


def split(src, out):
    s = open(src, encoding='utf-8').read()
    if os.path.isdir(out):
        shutil.rmtree(out)
    os.makedirs(os.path.join(out, 'img'))
    seen = {}

    def save(mime, b64, name):
        raw = base64.b64decode(b64)
        h = hashlib.sha1(raw).hexdigest()
        if h in seen:
            return seen[h]
        ext = {'png': 'png', 'webp': 'webp', 'jpeg': 'jpg', 'jpg': 'jpg'}[mime]
        rel = f'img/{name}.{ext}'
        open(os.path.join(out, rel), 'wb').write(raw)
        seen[h] = rel
        return rel

    # images={"app":{"01":"data:…"}, …} 의 그림은 판-열쇠 이름으로
    def per_image(m):
        dev = m.group(1)
        body = re.sub(r'"([\w]+)":\s*"data:image/(\w+);base64,([A-Za-z0-9+/=]+)"',
                      lambda k: f'"{k.group(1)}": "{save(k.group(2), k.group(3), dev + "-" + k.group(1))}"', m.group(2))
        return f'"{dev}": {{{body}}}'
    s = re.sub(r'"(app|tablet|web)": \{((?:"\w+": "data:image/[^"]+",?\s*)+)\}', per_image, s)
    # 남은 것(머리줄 상표 등)
    n = [0]

    def rest(m):
        n[0] += 1
        return save(m.group(1), m.group(2), f'misc{n[0]}')
    s = re.sub(r'data:image/(\w+);base64,([A-Za-z0-9+/=]+)', rest, s)
    assert 'base64,' not in s
    # 앱 안에서 열면 머리줄을 숨긴다
    s = s.replace('</head>', '<script>if(/[?&]inapp=1/.test(location.search))document.documentElement.classList.add("inapp")</script>'
                  '<style>.inapp .top,.inapp .onboard{display:none}.inapp .nav{top:12px}</style></head>', 1)
    # 앱 안에서 넓은 화면(태블릿)이면 태블릿 화면으로 보여 준다
    s = s.replace('</body>', '<script>if(document.documentElement.classList.contains("inapp")&&innerWidth>=700)'
                  '{const b=document.querySelector(\'[data-device="tablet"]\');if(b)b.click();}</script></body>', 1)
    open(os.path.join(out, 'index.html'), 'w', encoding='utf-8').write(s)
    tot = sum(os.path.getsize(os.path.join(out, 'img', f)) for f in os.listdir(os.path.join(out, 'img')))
    print(f'{out}: 그림 {len(seen)}개 {tot/1e6:.1f}MB, html {len(s)/1e3:.0f}KB')


if __name__ == '__main__':
    split(sys.argv[1], os.path.join(R, 'web', 'guide'))
    split(sys.argv[2], os.path.join(R, 'tools', 'webassets', 'guide'))
