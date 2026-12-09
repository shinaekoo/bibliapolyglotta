#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""사용 통계가 제대로 나가는지 본다. 시험용 키를 넣고 앱을 띄워 몇 가지를 눌러 본 뒤,
PostHog 로 나가려던 이벤트를 가로채 보여 준다. 실제로는 아무 데도 보내지 않는다.

  python3 tools/stats_check.py
"""
import sys,os,io,re,json,subprocess
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import smoke
ROOT=smoke.ROOT
src=io.open(os.path.join(ROOT,'index.html'),encoding='utf-8').read()
# 진짜 키가 들어 있어도 시험 키로 바꿔 띄운다
src,n=re.subn(r'const PH_KEY="[^"]*"','const PH_KEY="phc_test"',src);assert n==1
head="""<script>window.__tr=[];Object.defineProperty(navigator,'webdriver',{get:()=>false});
const _f=window.fetch;window.fetch=function(u,o){if(String(u).includes('posthog')){JSON.parse(o.body).batch.forEach(e=>__tr.push(e));return Promise.resolve(new Response('{}'));}return _f.apply(this,arguments);};
navigator.sendBeacon=(u,b)=>{b.text().then(t=>JSON.parse(t).batch.forEach(e=>__tr.push(e)));return true;};</script>"""
src=src.replace('<head>','<head>'+head,1)
probe="""<script>(async()=>{const E=[];try{const W=m=>new Promise(r=>setTimeout(r,m));addEventListener('error',e=>E.push(e.message));
await W(2500);E.push('ws='+document.querySelectorAll('#table .w').length+' '+[...new Set([...document.querySelectorAll('#table .w')].map(x=>x.dataset.l))].join(','));
const w=document.querySelector('#table .row .w[data-l="en"]');w.click();await W(300);
const o=document.querySelector('#table .w[data-l="la"]')||document.querySelector('#table .w[data-l="en"]');E.push('o='+(o&&o.dataset.l));o.click();await W(200);o.click();await W(500);E.push('lxp hidden='+document.getElementById('lxp').hidden);document.getElementById('lxx').click();await W(300);
const mb=document.querySelector('#table .memo-btn');E.push('mb='+!!mb);if(mb){mb.click();await W(600);document.getElementById('mmTa').value='테스트 묵상 글';document.getElementById('mmSave').click();await W(400);document.querySelector('#tabs button[data-tab="read"]').click();await W(400);}
document.getElementById('q').value='사랑';document.getElementById('sform').dispatchEvent(new Event('submit',{cancelable:true}));await W(4000);
const sr=document.querySelector('.sr');if(sr)sr.click();await W(2500);
document.getElementById('q').value='뷁뷁뷁';document.getElementById('sform').dispatchEvent(new Event('submit',{cancelable:true}));await W(3000);
document.querySelector('#tabs button[data-tab="set"]').click();await W(500);
window.open=()=>null;{const g=document.getElementById('stGive')||document.getElementById('stMaker');if(g)g.click();}await W(300);
const sw=document.getElementById('stStats');sw.checked=false;sw.dispatchEvent(new Event('change'));await W(300);
document.querySelector('#tabs button[data-tab="read"]').click();await W(300);w.click();await W(500);
sw.checked=true;sw.dispatchEvent(new Event('change'));
// 오프라인: 보내지 않고 기기에 보관했다가, 연결되면 보낸다
const vis=v=>{Object.defineProperty(document,'visibilityState',{get:()=>v,configurable:true});document.dispatchEvent(new Event('visibilitychange'));};
Object.defineProperty(navigator,'onLine',{get:()=>false,configurable:true});
const n0=__tr.length;w.click();await W(200);vis('hidden');await W(500);
const kept=JSON.parse(localStorage.getItem('bp_trq')||'[]').length;E.push('offline: sent='+(__tr.length-n0)+' kept='+kept);
vis('visible');await W(200);Object.defineProperty(navigator,'onLine',{get:()=>true,configurable:true});
const n1=__tr.length;dispatchEvent(new Event('online'));await W(800);
E.push('online: sent='+(__tr.length-n1)+' left='+(localStorage.getItem('bp_trq')?'yes':'no')+' uuid='+__tr.every(e=>e.uuid));
// 보내기 실패(연결 끊김) → 보관
const _ff=window.fetch;window.fetch=(u,o)=>String(u).includes('posthog')?Promise.reject(new TypeError('net')):_ff(u,o);
w.click();await W(200);vis('hidden');await W(500);vis('visible');await W(200);
navigator.sendBeacon=()=>false;w.click();await W(200);vis('hidden');await W(800);
E.push('fail: kept='+JSON.parse(localStorage.getItem('bp_trq')||'[]').length);window.fetch=_ff;localStorage.removeItem('bp_trq');
vis('hidden');await W(500);
document.title='TR '+JSON.stringify({ev:__tr.map(e=>e.event),err:E,sample:__tr.filter(e=>['app_open','word_tap','popup_close','search','search_click','donate_tap','memo_save','screen_time','app_leave'].includes(e.event)).map(e=>e.properties)});}catch(x){document.title='TR '+JSON.stringify({ev:__tr.map(e=>e.event),err:[...E,'PROBE '+x.message],sample:[]});}})();</script>"""
tmp=os.path.join(ROOT,'_tr.html');io.open(tmp,'w',encoding='utf-8').write(src.replace('</body>',probe+'</body>'))
srv,port=smoke.serve()
try:
  out=subprocess.run(['google-chrome','--headless','--disable-gpu','--no-sandbox','--window-size=420,900','--virtual-time-budget=40000','--dump-dom','http://127.0.0.1:%d/_tr.html'%port],capture_output=True,timeout=180).stdout.decode()
finally:
  srv.shutdown();os.remove(tmp)
import html
m=re.search(r'<title>TR (.*?)</title>',out,re.S);d=json.loads(html.unescape(m.group(1)))
print(d['ev']);print('ERR',d['err'])
for p in d['sample']:
  print({k:v for k,v in p.items() if k not in('distinct_id','$session_id','$lib','$process_person_profile')})
