// 사용법 안내 — 그림 넘겨 보기. 자료(G·topics·topicsM·images·targets)는 tools/build_guide.py 가 앞에 넣는다.
// 화면은 옆으로만 넘어가고(손가락으로 밀기·‹ ›·키보드 ←→), 위아래로 뛰지 않는다.
const isWeb=document.body.classList.contains('desktop');const narrow=matchMedia('(max-width: 800px)');
let device=isWeb?(narrow.matches?'app':'web'):'app';
const track=document.querySelector('.track'),chips=document.querySelector('.chips');
const $c=s=>document.querySelector('.cap '+s);
let slides=[],cur=0;
function list(){const T=(isWeb&&device==='app'&&typeof topicsM!=='undefined')?topicsM:topics;const out=[];
  T.forEach(t=>t.steps.forEach((s,n)=>out.push({t,n,name:s[0],text:s[1],key:s[2],tg:targets[device]&&targets[device][t.no+':'+n]})));return out;}
function fit(){const h=track.clientHeight-22;document.documentElement.style.setProperty('--ih',Math.max(160,h)+'px');}
function build(){slides=list();track.innerHTML='';
  slides.forEach((s,i)=>{const d=document.createElement('div');d.className='slide';d.setAttribute('role','group');
    d.setAttribute('aria-label',`${i+1} / ${slides.length}`);
    const f=document.createElement('div');f.className='frame';const img=document.createElement('img');
    img.src=images[device][s.key];img.alt=s.t.name+' — '+s.name;img.loading=Math.abs(i-cur)<3?'eager':'lazy';img.onclick=()=>zoom(img);f.append(img);
    if(s.tg){const [x,y,w,h,label]=s.tg;const m=document.createElement('span');m.className='mark'+(y>78?' up':'')+(x>82?' r':x<18?' l':'');
      m.style.cssText=`left:${x}%;top:${y}%;width:${w}%;height:${h}%`;const tag=document.createElement('i');tag.textContent=label;m.append(tag);f.append(m);}
    d.append(f);track.append(d);});
  chips.innerHTML='';const T=(isWeb&&device==='app'&&typeof topicsM!=='undefined')?topicsM:topics;
  T.forEach(t=>{const b=document.createElement('button');b.type='button';b.dataset.no=t.no;b.innerHTML=`<span>${t.no}</span>`;
    b.append(document.createTextNode(t.name));b.onclick=()=>go(slides.findIndex(s=>s.t.no===t.no));chips.append(b);});
  fit();track.scrollLeft=cur*track.clientWidth;show(cur);}
function go(i,smooth=true){i=Math.max(0,Math.min(slides.length-1,i));track.scrollTo({left:i*track.clientWidth,behavior:smooth?'smooth':'auto'});show(i);}
function show(i){cur=i;const s=slides[i];if(!s)return;
  $c('.where').textContent=`${s.t.no} · ${s.t.name}`+(s.t.steps.length>1?` · ${s.n+1}/${s.t.steps.length}`:'');
  $c('h2').textContent=s.name;const p=$c('p');p.textContent='';
  const lab=s.tg&&s.tg[4],k=lab?s.text.indexOf(lab):-1;
  if(k>=0){p.append(s.text.slice(0,k));const m=document.createElement('mark');m.textContent=lab;p.append(m,s.text.slice(k+lab.length));}else p.textContent=s.text;
  document.querySelector('.nav .n').textContent=`${i+1} / ${slides.length}`;
  document.querySelector('.nav .bar b').style.width=((i+1)/slides.length*100)+'%';
  document.querySelector('.prev').disabled=i===0;document.querySelector('.next').disabled=i===slides.length-1;
  chips.querySelectorAll('button').forEach(b=>{const on=b.dataset.no===s.t.no;b.classList.toggle('on',on);
    if(on){const L=b.offsetLeft-chips.clientWidth/2+b.offsetWidth/2;chips.scrollTo({left:L,behavior:'smooth'});}});   // 줄만 옆으로
  track.querySelectorAll('img').forEach((im,j)=>{if(Math.abs(j-i)<3)im.loading='eager';});}
let st=0;track.addEventListener('scroll',()=>{clearTimeout(st);st=setTimeout(()=>{const i=Math.round(track.scrollLeft/track.clientWidth);if(i!==cur)show(i);},60);},{passive:true});
document.querySelector('.prev').onclick=()=>go(cur-1);document.querySelector('.next').onclick=()=>go(cur+1);
document.addEventListener('keydown',e=>{if(document.querySelector('.lightbox.open')){if(e.key==='Escape')unzoom();return;}
  if(e.key==='ArrowRight')go(cur+1);else if(e.key==='ArrowLeft')go(cur-1);});
addEventListener('resize',()=>{fit();track.scrollLeft=cur*track.clientWidth;});
const lb=document.querySelector('.lightbox');
function zoom(img){lb.querySelector('img').src=img.src;lb.querySelector('img').alt=img.alt;lb.classList.add('open');lb.setAttribute('aria-hidden','false');lb.querySelector('button').focus();}
function unzoom(){lb.classList.remove('open');lb.setAttribute('aria-hidden','true');}
lb.addEventListener('click',e=>{if(e.target===lb||e.target.tagName==='BUTTON')unzoom();});
document.querySelectorAll('[data-device]').forEach(b=>b.addEventListener('click',()=>{device=b.dataset.device;
  document.querySelectorAll('[data-device]').forEach(x=>{x.classList.toggle('on',x===b);x.setAttribute('aria-pressed',String(x===b));});build();}));
if(isWeb)narrow.addEventListener('change',e=>{const no=slides[cur]&&slides[cur].t.no;device=e.matches?'app':'web';build();});
build();
