"""자료 목록(data/manifest.json)을 만든다.  usage: python3 tools/make_manifest.py 폴더

앱은 자료(data/*.json)를 품고 나가지만, 고친 자료를 앱을 다시 올리지 않고 받을 수 있게 한다.
앱이 가끔 https://connectbible.app/data/manifest.json 을 받아 자기 안의 목록과 견주고,
해시가 다른 파일만 받아 기기에 저장해 다음에 켤 때부터 쓴다 (web/index.html 의 '자료 따로 받기').

그래서 이 목록은 두 곳에서 만든다.
  - 웹페이지판: tools/make_web.py 가 출력 폴더에 (connectbible.app 에 올라가는 것)
  - 앱: .github/workflows/build.yml·ios.yml 이 web/ 에 (앱 안에 들어가는 것, 저장소에는 넣지 않는다)

  {"fmt": 자료 형식 번호, "id": 목록 전체의 지문, "files": {"al00.json": "해시 12자리", …}}

fmt 는 web/index.html 의 DATA_FMT 와 같다. 자료의 짜임새를 바꿔 옛 앱이 새 자료를 읽지 못하게
되면 DATA_FMT 를 올린다 — 그러면 옛 앱은 새 자료를 받지 않고 자기 안의 것을 계속 쓴다.
"""
import hashlib, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))


def data_fmt(index_html):
    m = re.search(r'const DATA_FMT=(\d+)\b', open(index_html, encoding='utf-8').read())
    if not m: raise SystemExit('web/index.html 에서 DATA_FMT 를 찾지 못했다')
    return int(m.group(1))


def main(root):
    d = os.path.join(root, 'data')
    files = {}
    for n in sorted(os.listdir(d)):
        if not n.endswith('.json') or n == 'manifest.json': continue
        files[n] = hashlib.sha1(open(os.path.join(d, n), 'rb').read()).hexdigest()[:12]
    fid = hashlib.sha1(''.join(f'{n}:{h};' for n, h in files.items()).encode()).hexdigest()[:12]
    fmt = data_fmt(os.path.join(HERE, '..', 'web', 'index.html'))
    json.dump({'fmt': fmt, 'id': fid, 'files': files}, open(os.path.join(d, 'manifest.json'), 'w'),
              separators=(',', ':'))
    print(f'자료 목록: 파일 {len(files)}개 · 형식 {fmt} · 지문 {fid}')


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', 'web'))
