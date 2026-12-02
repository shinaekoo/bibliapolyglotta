# -*- coding: utf-8 -*-
"""헤롯 집안의 가계와 '이 헤롯은 누구인가' 안내를 만든다.

    python3 tools/people_notes.py            → people_editor.html (고르는 검토기)
    python3 tools/people_notes.py --build    → web/data/px.json (고른 것만)

원본 web/data/pp.json 은 STEPBible 에서 만든 것이라 건드리지 않는다. 덧씌우는
파일(px.json)을 따로 두고 앱이 겹쳐 읽는다. 그래야 인물 자료를 다시 만들어도
여기서 더한 것이 살아남는다.

담는 것은 둘이다.

  REL   가계 — 자료에 비어 있는 부모·형제자매·자녀·배우자를 잇는다
  NOTE  안내 — 복음서의 '헤롯'이 저마다 다른 사람이라는 것을 밝힌다

**고른 것만 들어간다.** 연대와 영토는 사용자가 준 가계도에서 가져왔다.
"""
import base64
import io
import json
import os
import sys

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from i18n_content import PX

# ① 가계 — 자료가 스스로 말하면서도 잇지 않은 것들
REL = {
    'G0959': {'par': ['G2264I'], 'sib': ['G0067', 'G1409']},   # 베레니스
    'G1409': {'par': ['G2264I'], 'sib': ['G0067', 'G0959']},   # 드루실라
    'G0067': {'sib': ['G0959', 'G1409']},                      # 아그립바 2세
    'G2264I': {'off': ['G0067', 'G0959', 'G1409']},            # 아그립바 1세
}

# ② 안내 — 복음서의 '헤롯'은 한 사람이 아니다
NOTE = {
    'G2264G': '헤롯 집안의 첫 왕. 로마가 세운 유대 왕으로 기원전 40년부터 4년까지 다스렸다. '
              '동방 박사에게 새로 태어난 왕을 물은 사람이고, 이어 베들레헴 아이들을 죽이라 명했다.',
    'G2264H': '헤롯 대왕의 아들 안티파스. 갈릴리와 베레아의 분봉왕으로 기원전 4년부터 기원후 39년까지 '
              '다스렸다. 세례 요한을 죽였고, 빌라도가 보낸 예수를 심문했다.',
    'G2264I': '헤롯 대왕의 손자 아그립바 1세. 기원후 41년부터 44년까지 유대와 사마리아를 다스렸다. '
              '야고보를 죽이고 베드로를 가두었다.',
    'G0067': '아그립바 1세의 아들 아그립바 2세. 기원후 50년 이후 갈릴리를 중심으로 일부 지역을 '
             '다스렸고, 로마–유대 전쟁에서 로마 편에 섰다. 바울의 변론을 들었다.',
    'G0745': '헤롯 대왕의 아들 아켈라오. 유대·사마리아·이두매를 다스렸으나(기원전 4~기원후 6) '
             '가울로 추방되었다. 요셉이 그를 두려워해 갈릴리로 간다.',
    'G5376H': '헤롯 대왕의 아들 빌립 1세. 헤로디아의 첫 남편이다. 사도 빌립·집사 빌립과는 다른 사람이다.',
    'G5376I': '헤롯 대왕의 아들 빌립 2세. 이두래·드라고닛·아우라니티스의 분봉왕으로 기원전 4년부터 '
              '기원후 33/34년까지 다스렸다.',
    'G2266G': '헤롯 대왕의 손녀이자 아그립바 1세의 누이. 빌립 1세와 혼인했다가 안티파스에게 갔다.',
    'G0959': '아그립바 1세의 딸이자 아그립바 2세의 누이. 바울의 변론 자리에 함께 있었다.',
    'G1409': '아그립바 1세의 딸. 총독 벨릭스와 혼인했고, 바울이 벨릭스에게 말할 때 함께 있었다.',
}

LAB = {'par': '부모', 'sib': '형제자매', 'off': '자녀', 'pt': '배우자'}

HTML = """<!doctype html><html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>인물 검토기</title><style>
:root{--ink:#1a1a1a;--muted:#6b6b6b;--line:#e2e0da;--paper:#fff;--bg:#faf8f3;--navy:#16355c}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.6 system-ui,-apple-system,"Noto Sans KR",sans-serif}
header{position:sticky;top:0;z-index:5;background:var(--paper);border-bottom:1px solid var(--line);
  padding:12px 16px;display:flex;gap:10px;align-items:center;flex-wrap:wrap}
h1{margin:0;font-size:16px;color:var(--navy)}.sp{flex:1}
button{font:inherit;padding:7px 13px;border:1px solid var(--line);border-radius:8px;background:var(--paper);cursor:pointer}
button.go{background:var(--navy);color:#fff;border-color:var(--navy)}
main{padding:16px;max-width:780px;margin:0 auto 70px}
.card{background:var(--paper);border:1px solid var(--line);border-radius:12px;padding:14px;margin:0 0 12px;opacity:.5}
.card.on{opacity:1;border-color:var(--navy);box-shadow:0 0 0 1px var(--navy) inset}
.hd{display:flex;align-items:baseline;gap:8px;flex-wrap:wrap;margin-bottom:6px}
.w{font-weight:700;font-size:17px}.id{font-size:11px;color:var(--muted)}
.tag{font-size:11px;color:var(--muted);border:1px solid var(--line);border-radius:999px;padding:1px 8px}
.was{font-size:12.5px;color:var(--muted);margin:2px 0 8px}
textarea{width:100%;font:inherit;font-size:14px;line-height:1.6;border:1px solid var(--line);
  border-radius:8px;padding:8px 10px;background:var(--bg);resize:vertical}
.lab{font-size:11.5px;color:var(--muted);margin:8px 0 3px}
.rel{font-size:13.5px;background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:8px 10px}
.row{margin-top:10px;font-size:13px}
label{display:flex;gap:6px;align-items:center;cursor:pointer}
#out{position:fixed;inset:auto 0 0 0;background:var(--paper);border-top:1px solid var(--line);
  padding:10px 16px;display:flex;gap:10px;align-items:center}
#msg{font-size:13px;color:var(--muted)}
</style></head><body>
<header><h1>인물 검토기 — 헤롯 집안</h1>
  <button id="allon" type="button">전부 넣기</button>
  <button id="alloff" type="button">전부 빼기</button>
  <span class="sp"></span><span id="cnt"></span></header>
<main id="list"></main>
<div id="out"><button class="go" id="copy" type="button">고른 것 복사</button>
  <span id="msg">고친 것은 이 브라우저에 저장됩니다</span></div>
<script>
const DATA=__DATA__, KEY="people_edit_v1";
let E={};try{E=JSON.parse(localStorage.getItem(KEY)||"{}")||{};}catch(e){E={};}
const $=i=>document.getElementById(i);
const esc=s=>String(s==null?"":s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const st=k=>E[k]||(E[k]={});
function count(){$("cnt").textContent=`${DATA.length}개 중 ${DATA.filter(x=>st(x.k).on).length}개 넣음`;}
function save(){localStorage.setItem(KEY,JSON.stringify(E));count();}
function draw(){
  $("list").innerHTML=DATA.map(x=>{const e=st(x.k);const n=e.n!=null?e.n:x.n;
    return `<section class="card${e.on?" on":""}" data-k="${esc(x.k)}">
      <div class="hd"><span class="w">${esc(x.w)}</span><span class="id">${esc(x.k)}</span>
        <span class="tag">${x.rel&&x.n?"가계 + 안내":x.rel?"가계":"안내"}</span></div>
      <div class="was">지금: ${esc(x.was)}</div>
      ${x.rel?`<div class="lab">더할 가계</div><div class="rel">${x.rel}</div>`:""}
      ${x.n!=null?`<div class="lab">안내 글</div><textarea rows="3" data-f="n">${esc(n)}</textarea>`:""}
      <div class="row"><label><b><input type="checkbox" data-f="on"${e.on?" checked":""}> 넣기</b></label></div>
    </section>`;}).join("");
  count();}
$("list").addEventListener("input",ev=>{const c=ev.target.closest(".card");if(!c)return;
  st(c.dataset.k).n=ev.target.value;save();});
$("list").addEventListener("change",ev=>{const t=ev.target,c=t.closest(".card");if(!c)return;
  if(t.type==="checkbox"){st(c.dataset.k).on=t.checked;c.classList.toggle("on",t.checked);save();}});
$("allon").onclick=()=>{DATA.forEach(x=>{st(x.k).on=true;});save();draw();};
$("alloff").onclick=()=>{E={};save();draw();};
$("copy").onclick=async()=>{const o={};
  for(const x of DATA){const e=E[x.k];if(!e||!e.on)continue;
    const v={on:1};if(e.n!=null&&e.n!==x.n)v.n=e.n;o[x.k]=v;}
  const s=JSON.stringify(o,null,1);
  try{await navigator.clipboard.writeText(s);$("msg").textContent="복사했습니다 — people_picks.json 에 붙여 넣으세요";}
  catch(err){const t=document.createElement("textarea");t.value=s;document.body.appendChild(t);
    t.select();document.execCommand("copy");t.remove();$("msg").textContent="복사했습니다";}};
draw();
</script></body></html>"""


def load_pp():
    return json.load(io.open(os.path.join(D, 'web/data/pp.json'), encoding='utf-8'))


def konm(P, k):
    PI = json.load(io.open(os.path.join(D, 'web/data/pi.json'), encoding='utf-8'))
    v = PI['n'].get(k)
    return (v[1] if v and len(v) > 1 and v[1] else (P.get(k, {}).get('nm') or [['?']])[0][0])


def main(build):
    P = load_pp()
    PI = json.load(io.open(os.path.join(D, 'web/data/pi.json'), encoding='utf-8'))

    def nm(k):
        v = PI['n'].get(k)
        if v and len(v) > 1 and v[1]:
            return v[1]
        return (P.get(k, {}).get('nm') or [['?']])[0][0]

    if build:
        f = os.path.join(D, 'tools/people_picks.json')
        picks = json.load(io.open(f, encoding='utf-8')) if os.path.exists(f) else {}
        out = {}
        for k, o in picks.items():
            if not o.get('on'):
                continue
            e = {}
            for fld in ('par', 'sib', 'off', 'pt'):
                if fld in REL.get(k, {}):
                    e[fld] = REL[k][fld]
            n = o.get('n', NOTE.get(k))
            if n:
                e['n'] = n
                # 다른 메뉴 언어 번역 (tools/i18n_content.py). 한국어 글을 고쳤으면 그쪽도 고칠 것
                if k in PX:
                    e['ni'] = PX[k]
            if e:
                out[k] = e
        io.open(os.path.join(D, 'web/data/px.json'), 'w', encoding='utf-8').write(
            json.dumps(out, ensure_ascii=False, separators=(',', ':')))
        print('px.json — 고른 인물 %d명' % len(out))
        return 0

    rows = []
    for k in sorted(set(REL) | set(NOTE), key=lambda x: nm(x)):
        cur = P.get(k, {})
        was = (cur.get('b') or '').strip() or '풀이 없음'
        have = []
        for fld in ('par', 'sib', 'off', 'pt'):
            if cur.get(fld):
                have.append('%s %s' % (LAB[fld], '·'.join(nm(i) for i in cur[fld])))
        if have:
            was += ' / ' + ' · '.join(have)
        rel = ''
        if k in REL:
            parts = []
            for fld, ids in REL[k].items():
                add = [i for i in ids if i not in (cur.get(fld) or [])]
                if add:
                    parts.append('%s +%s' % (LAB[fld], '·'.join(nm(i) for i in add)))
            rel = ' · '.join(parts)
        rows.append({'k': k, 'w': nm(k), 'was': was, 'rel': rel,
                     'n': NOTE.get(k)})
    rows = [r for r in rows if r['rel'] or r['n']]
    html = HTML.replace('__DATA__', json.dumps(rows, ensure_ascii=False))
    io.open(os.path.join(D, 'people_editor.html'), 'w', encoding='utf-8').write(html)
    print('%d명 — people_editor.html 을 만들었습니다' % len(rows))
    return 0


if __name__ == '__main__':
    sys.exit(main('--build' in sys.argv))
