// Connect Bible 사용법 — 카드 넘겨 보기. 자료 D(cards·legend·ui)는 tools/build_help.py 가 앞에 넣는다.
const deck=document.querySelector('.deck'),dots=document.querySelector('.dots'),prev=document.querySelector('.prev'),next=document.querySelector('.next');
const N=D.cards.length;let cur=0;
function el(t,c,txt){const e=document.createElement(t);if(c)e.className=c;if(txt!=null)e.textContent=txt;return e;}
function mark(m,r){const [x,y,w,h,lab,kind]=m;const s=el('span','mk '+kind);
  s.style.cssText=`left:${x}%;top:${y}%;width:${w}%;height:${h}%`;
  if(lab&&kind!=='key'){const i=el('i',null,lab);s.append(i);
    if(r>3.2)s.classList.add(x+w/2>50?'left':'right');   // 납작한 그림: 이름표를 옆에
    else{if(y<16)s.classList.add('below');            // 위쪽 끝이면 이름표를 아래로
      if(x+w/2>80)s.classList.add('edgeR');else if(x+w/2<20)s.classList.add('edgeL');}}
  return s;}
D.cards.forEach((c,ci)=>{const card=el('section','card');card.setAttribute('role','group');card.setAttribute('aria-label',`${ci+1} / ${N}`);
  const vis=el('div','vis');
  if(c.key==='lines'){const ul=el('ul','legend');D.legend.forEach(([k,w,t])=>{const li=el('li');li.append(el('span','ex '+k,w),el('span',null,t));ul.append(li);});vis.append(ul);}
  // 그림이 둘이면 옆으로 놓을지 위아래로 놓을지는 fit() 이 더 크게 보이는 쪽으로 고른다
  c.panels.forEach((p,pi)=>{if(pi)vis.append(el('span','arrow','→'));
    const pane=el('div','pane'),fig=el('div','fig'),img=el('img');img.src=p.src;img.alt=p.cap||c.title;img.width=p.w;img.height=p.h;
    img.loading=ci<2?'eager':'lazy';img.onclick=()=>zoom(p.src);fig.append(img);p.marks.forEach(m=>fig.append(mark(m,p.w/p.h)));pane.append(fig);
    // 꼬리표 범례: 'HE 원문 · LA 라틴어 …'
    const keys=p.marks.filter(m=>m[5]==='key');
    if(keys.length){const k=el('div','keys');keys.forEach(m=>{const [t,n]=m[4].split('|');const it=el('span');it.append(el('b',null,t),n);k.append(it);});pane.append(k);}
    if(p.cap){const cap=el('div','cap');if(c.panels.length>1)cap.append(el('b',null,String(pi+1)));cap.append(p.cap);pane.append(cap);}
    pane.dataset.r=p.w/p.h;vis.append(pane);});
  const t=el('div','txt');t.append(el('div','n',`${ci+1} ${D.ui.of} ${N}`),el('h2',null,c.title),el('p',null,c.body));
  card.append(vis,t);deck.append(card);
  const d=el('button');d.type='button';d.setAttribute('role','tab');d.setAttribute('aria-label',`${ci+1}`);d.onclick=()=>go(ci);dots.append(d);});
// 그림 크기: 카드의 그림 자리에 꼭 맞게. 둘이면 옆으로·위아래로 중 더 크게 보이는 쪽.
function fit(){document.querySelectorAll('.card').forEach(card=>{const vis=card.querySelector('.vis'),panes=[...vis.querySelectorAll('.pane')];if(!panes.length)return;
  const W=vis.clientWidth,H=vis.clientHeight,rs=panes.map(p=>+p.dataset.r);
  const extra=p=>(p.querySelector('.cap')?28:0)+(p.querySelector('.keys')?34:0);
  const ex=Math.max(...panes.map(extra)),n=panes.length;
  // 옆으로: 높이 h 를 함께 쓴다
  const hRow=Math.min(H-ex,(W-(n-1)*40)/rs.reduce((a,b)=>a+b,0));
  // 위아래로: 너비를 꽉 채우고 높이를 나눈다
  const exs=panes.map(extra).reduce((a,b)=>a+b,0),hCol=(H-exs-(n-1)*34)/rs.reduce((a,r)=>a+1/r,0);
  const wCol=Math.min(W,hCol);           // 위아래로 놓을 때 각 그림 너비(=높이×비율 의 공통 크기)
  const areaRow=rs.reduce((a,r)=>a+hRow*hRow*r,0),areaCol=rs.reduce((a,r)=>a+wCol*wCol/r,0);
  const stack=n>1&&areaCol>areaRow;vis.classList.toggle('stack',stack);
  vis.querySelectorAll('.arrow').forEach(a=>a.textContent=stack?'↓':'→');
  panes.forEach((p,k)=>{const w=stack?wCol:hRow*rs[k];p.querySelector('img').style.width=Math.max(60,Math.floor(w))+'px';});});}
function go(i,smooth=true){i=Math.max(0,Math.min(N-1,i));deck.scrollTo({left:i*deck.clientWidth,behavior:smooth?'smooth':'auto'});show(i);}
function show(i){cur=i;[...dots.children].forEach((d,k)=>d.setAttribute('aria-selected',String(k===i)));prev.disabled=i===0;
  const last=i===N-1;next.classList.toggle('done',last);next.textContent=last?D.ui.done:'›';next.setAttribute('aria-label',last?D.ui.done:D.ui.next);}
let st=0;deck.addEventListener('scroll',()=>{clearTimeout(st);st=setTimeout(()=>{const i=Math.round(deck.scrollLeft/deck.clientWidth);if(i!==cur)show(i);},60);},{passive:true});
prev.onclick=()=>go(cur-1);
// 마지막 장의 '시작하기' — 앱 안이면 창을 닫아 달라고 알린다
next.onclick=()=>{if(cur<N-1)return go(cur+1);try{parent.postMessage('bp-guide-close','*');}catch(e){}if(parent===window)go(0);};
document.addEventListener('keydown',e=>{const z=document.querySelector('.zoom');if(!z.hidden){if(e.key==='Escape')z.hidden=true;return;}
  if(e.key==='ArrowRight')go(cur+1);else if(e.key==='ArrowLeft')go(cur-1);});
const Z=document.querySelector('.zoom');function zoom(src){Z.querySelector('img').src=src;Z.hidden=false;Z.querySelector('button').focus();}
Z.addEventListener('click',e=>{if(e.target===Z||e.target.tagName==='BUTTON')Z.hidden=true;});
addEventListener('resize',()=>{fit();deck.scrollLeft=cur*deck.clientWidth;});
fit();show(0);
