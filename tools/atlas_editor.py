# -*- coding: utf-8 -*-
"""도감 풀이와 그림을 눈으로 보고 고르는 검토기를 만든다.

    python3 tools/atlas_editor.py          → atlas_editor.html

PDF 에서 자동으로 뽑은 글은 쪽 맨 아래 주석까지 딸려 들어오는 일이 있다
('분봉' 풀이에 "두 그림은 … 초상 자료로 쓰기 어렵다"가 붙었다). 무엇을 넣고
뺄지는 사람이 정해야 한다.

**고른 것만 들어간다.** 기본은 '안 넣음'이다 — 자동으로 뽑은 글에는 쪽 맨
아래 주석까지 섞여 들어오므로, 하나씩 보고 넣는 편이 안전하다.

쓰는 법 — 만들어진 html 을 열어 '넣기'를 켜고 필요하면 글을 고친 뒤, 맨 아래
'고른 것 복사'로 받은 글을 tools/atlas_edits.json 에 붙여 넣는다. 그다음
build_atlas.py 를 다시 돌리면 그대로 반영된다.

그림은 html 안에 넣으므로 파일 하나만 있으면 어디서든 열린다.

고친 내용은 브라우저에도 저장되므로 닫았다 열어도 남는다.
"""
import io
import json
import os
import sys

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')

HTML = """<!doctype html><html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>도감 검토기</title><style>
:root{--ink:#1a1a1a;--muted:#6b6b6b;--line:#e2e0da;--paper:#fff;--bg:#faf8f3;--navy:#16355c}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.6 system-ui,-apple-system,"Noto Sans KR",sans-serif}
header{position:sticky;top:0;z-index:5;background:var(--paper);border-bottom:1px solid var(--line);
  padding:12px 16px;display:flex;gap:12px;align-items:center;flex-wrap:wrap}
h1{margin:0;font-size:16px;color:var(--navy)}
.sp{flex:1}
button{font:inherit;padding:7px 13px;border:1px solid var(--line);border-radius:8px;background:var(--paper);cursor:pointer}
button.go{background:var(--navy);color:#fff;border-color:var(--navy)}
#q{font-size:16px;padding:6px 10px;border:1px solid var(--line);border-radius:8px;min-width:150px}
main{padding:16px;max-width:860px;margin:0 auto}
.card{background:var(--paper);border:1px solid var(--line);border-radius:12px;padding:14px;margin:0 0 12px;
  display:grid;grid-template-columns:150px 1fr;gap:14px}
.card{opacity:.5}
.card.on{opacity:1;border-color:var(--navy);box-shadow:0 0 0 1px var(--navy) inset}
.card .pic img{width:100%;border-radius:8px;border:1px solid var(--line);display:block}
.card .pic .none{font-size:12px;color:var(--muted);text-align:center;padding:24px 6px;border:1px dashed var(--line);border-radius:8px}
.hd{display:flex;align-items:baseline;gap:8px;flex-wrap:wrap;margin-bottom:8px}
.w{font-weight:700;font-size:17px}
.tag{font-size:11px;color:var(--muted);border:1px solid var(--line);border-radius:999px;padding:1px 8px}
textarea{width:100%;font:inherit;font-size:14px;line-height:1.6;border:1px solid var(--line);
  border-radius:8px;padding:8px 10px;background:var(--bg);resize:vertical}
.lab{font-size:11.5px;color:var(--muted);margin:6px 0 3px}
.row{display:flex;gap:14px;align-items:center;flex-wrap:wrap;margin-top:8px;font-size:13px}
label{display:flex;gap:5px;align-items:center;cursor:pointer}
.cap{font-size:12px;color:var(--muted);margin-top:5px}
.cap a{color:var(--muted)}
#out{position:fixed;inset:auto 0 0 0;background:var(--paper);border-top:1px solid var(--line);
  padding:10px 16px;display:flex;gap:10px;align-items:center}
#msg{font-size:13px;color:var(--muted)}
@media(max-width:620px){.card{grid-template-columns:1fr}}
</style></head><body>
<header><h1>도감 검토기</h1>
  <input id="q" placeholder="낱말 찾기">
  <button id="allon" type="button">보이는 것 전부 넣기</button>
  <button id="alloff" type="button">전부 빼기</button>
  <span class="sp"></span><span id="cnt"></span></header>
<main id="list"></main>
<div id="out"><button class="go" id="copy" type="button">고른 것 복사</button>
  <span id="msg">고친 것은 이 브라우저에 저장됩니다</span></div>
<script>
const DATA=__DATA__, IMG=__IMG__, KEY="atlas_edit_v2";
let E={};try{E=JSON.parse(localStorage.getItem(KEY)||"{}")||{};}catch(e){E={};}
const $=i=>document.getElementById(i);
const esc=s=>String(s==null?"":s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
function st(k){return E[k]||(E[k]={});}
function save(){localStorage.setItem(KEY,JSON.stringify(E));count();}
function count(){const on=DATA.filter(x=>st(x.k).on).length;
  $("cnt").textContent=`${DATA.length}개 중 ${on}개 넣음`;}
function draw(){
  const f=$("q").value.trim();
  $("list").innerHTML=DATA.filter(x=>!f||x.w.includes(f)||(x.d||"").includes(f)).map(x=>{
    const e=st(x.k), d=e.d!=null?e.d:x.d, r=e.r!=null?e.r:x.r;
    const pic=x.p?`<img src="${IMG[x.p.i]||""}" alt=""><div class="cap">${esc(x.p.cap)}`
      +(x.p.by?`<br><a href="${esc(x.p.u)}" target="_blank">${esc(x.p.by)} · ${esc(x.p.lic)}</a>`:"")+`</div>`
      :`<div class="none">그림 없음</div>`;
    return `<section class="card${e.on?" on":""}" data-k="${esc(x.k)}">
      <div class="pic">${pic}</div>
      <div><div class="hd"><span class="w">${esc(x.w)}</span>
        <span class="tag">${x.g==="pn"?"인물":"용어"}</span></div>
        <div class="lab">풀이</div><textarea rows="3" data-f="d">${esc(d)}</textarea>
        <div class="lab">구절</div><textarea rows="1" data-f="r">${esc(r)}</textarea>
        <div class="row">
          <label><b><input type="checkbox" data-f="on"${e.on?" checked":""}> 넣기</b></label>
          <button type="button" data-f="reset">처음대로</button>
        </div></div></section>`;}).join("");
  count();
}
$("list").addEventListener("input",ev=>{
  const t=ev.target,c=t.closest(".card");if(!c)return;const e=st(c.dataset.k);
  if(t.dataset.f==="d"||t.dataset.f==="r")e[t.dataset.f]=t.value;save();});
$("list").addEventListener("change",ev=>{
  const t=ev.target,c=t.closest(".card");if(!c)return;const e=st(c.dataset.k);
  if(t.type==="checkbox"){e[t.dataset.f]=t.checked;c.classList.toggle("off",!!e.off);save();}});
$("list").addEventListener("click",ev=>{
  if(ev.target.dataset&&ev.target.dataset.f==="reset"){
    const c=ev.target.closest(".card");delete E[c.dataset.k];save();draw();}});
$("q").addEventListener("input",draw);
$("allon").onclick=()=>{const f=$("q").value.trim();
  DATA.filter(x=>!f||x.w.includes(f)||(x.d||"").includes(f)).forEach(x=>{st(x.k).on=true;});save();draw();};
$("alloff").onclick=()=>{E={};save();draw();};
$("copy").onclick=async()=>{
  const out={};
  for(const x of DATA){const e=E[x.k];if(!e)continue;
    const o={};if(e.on)o.on=1;
    if(e.d!=null&&e.d!==x.d)o.d=e.d;
    if(e.r!=null&&e.r!==x.r)o.r=e.r;
    if(Object.keys(o).length)out[x.k]=o;}
  const s=JSON.stringify(out,null,1);
  try{await navigator.clipboard.writeText(s);$("msg").textContent="복사했습니다 — atlas_edits.json 에 붙여 넣으세요";}
  catch(e){const t=document.createElement("textarea");t.value=s;document.body.appendChild(t);
    t.select();document.execCommand("copy");t.remove();$("msg").textContent="복사했습니다";}};
draw();
</script></body></html>"""


def main():
    # 거르기 전의 모든 것을 읽는다 — web/data/tx.json 은 이미 고른 것만 담고 있다
    f = os.path.join(D, 'tools/atlas_all.json')
    if not os.path.exists(f):
        print('tools/atlas_all.json 이 없습니다. 먼저 build_atlas.py 를 돌리세요.')
        return 1
    X = json.load(io.open(f, encoding='utf-8'))
    rows = []
    for g in ('t', 'pn'):
        for k, v in X[g].items():
            ps = v.get('p') or []
            rows.append({'k': g + ':' + k, 'g': g, 'w': k,
                         'd': v.get('d', ''), 'r': v.get('r', ''),
                         'p': ps[0] if ps else None})
            for n, extra in enumerate(ps[1:], 2):
                rows.append({'k': '%s:%s#%d' % (g, k, n), 'g': g, 'w': '%s (그림 %d)' % (k, n),
                             'd': '', 'r': '', 'p': extra})
    rows.sort(key=lambda r: (r['g'] != 'pn', r['w']))
    # 그림을 html 안에 넣어 파일 하나로 열리게 한다
    import base64
    img = {}
    for r in rows:
        if not r['p']:
            continue
        f = os.path.join(D, 'web/img', r['p']['i'])
        if os.path.exists(f):
            img[r['p']['i']] = 'data:image/jpeg;base64,' + base64.b64encode(
                io.open(f, 'rb').read()).decode()
    html = (HTML.replace('__DATA__', json.dumps(rows, ensure_ascii=False))
                .replace('__IMG__', json.dumps(img)))
    f = os.path.join(D, 'atlas_editor.html')
    io.open(f, 'w', encoding='utf-8').write(html)
    print('%d개 — atlas_editor.html 을 만들었습니다' % len(rows))
    return 0


if __name__ == '__main__':
    sys.exit(main())
