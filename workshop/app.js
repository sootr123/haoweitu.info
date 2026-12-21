{
const $=id=>document.getElementById(id);
const works=[
[21,'亞細亞的孤兒','陳爾謙',2026,'圖書館石柱間的旗幟',1148,636],[22,'殺夫','韓秉庠',2026,'戶外看板',1148,636],[30,'亞細亞的孤兒','李根廣',2026,'街頭看板',1016,676],[24,'蒙馬特遺書','陳昱安',2026,'戶外看板',1018,678],[27,'殺夫','孟宣',2026,'活動看板',904,678],[23,'膜','Zoe',2026,'懸掛旗幟',1120,536],
[25,'蘋果的滋味','呂欣宜 Joie',2026,'書店海報',845,678],
[8,'寶島一村','張維庭',2025,'紙袋',1280,722],[5,'淡水小鎮','王健鑫',2025,'街頭海報',1280,721],[14,'勸世三姊妹','犬句設計工作室 林可勳',2025,'燈箱海報',1280,721],[9,'暗戀桃花源','張可欣',2025,'節目冊',1280,722],
[2,'勸世三姊妹','吳彩琪',2025,'海報',1280,722],[3,'孽子','林瑋賸',2025,'戶外看板',696,397],[6,'淡水小鎮','Jolin Siu',2025,'海報',1280,722],
[13,'孽子','郭映彤',2025,'海報',1280,721],[12,'孽子','林佳微、蘇子翔、張可臻',2025,'海報',1280,721],
[7,'孽子','蔡若瑀',2024,'海報',1280,722],[1,'淡水小鎮','張茹茵',2024,'提袋',1280,721],[15,'暗戀桃花源','張可臻',2024,'雙聯海報',1280,722],
[11,'寶島一村','丁逸',2024,'戶外看板',1280,721],[10,'莎姆雷特','蔡辰釣',2024,'海報',1280,722],[4,'暗戀桃花源','許又文',2024,'鑰匙圈',1280,722],[16,'人間條件','黃章綺',2024,'燈箱海報',1280,960]];
const stage=$('stage'),still=matchMedia('(prefers-reduced-motion:reduce)').matches;
stage.innerHTML=works.map(([n,p,,,kind,w,h],i)=>`<img ${i?'data-':''}src="img/work-${n}.webp" width="${w}" height="${h}" alt="《${p}》${kind}">`).join('');
const imgs=[...stage.children];let at=0,playing=!still,hold=false,seen=true,timer;
const load=i=>{const m=imgs[(i+imgs.length)%imgs.length];if(m.dataset.src){m.src=m.dataset.src;delete m.dataset.src}return m};
const show=async i=>{
  at=(i+imgs.length)%imgs.length;const want=at,m=load(at);
  clearTimeout(timer);await m.decode().catch(()=>{});if(want!==at)return;
  imgs.forEach((x,k)=>{x.classList.toggle('on',k===at);x.toggleAttribute('aria-hidden',k!==at);if(k!==at)x.setAttribute('aria-hidden','true')});
  const [,p,who,y]=works[at];$('cap').textContent=`《${p}》${who}，${y}`;$('num').textContent=`${at+1} / ${imgs.length}`;
  load(at+1);tick();
};
const tick=()=>{clearTimeout(timer);if(playing&&!hold&&seen&&!document.hidden)timer=setTimeout(()=>show(at+1),4000)};
const setPlay=v=>{playing=v;$('play').textContent=v?'❚❚':'▶';$('play').setAttribute('aria-label',v?'暫停播放':'自動播放');tick()};
$('play').addEventListener('click',()=>setPlay(!playing));
$('prev').addEventListener('click',()=>show(at-1));$('next').addEventListener('click',()=>show(at+1));
stage.addEventListener('mouseenter',()=>{hold=true;tick()});stage.addEventListener('mouseleave',()=>{hold=false;tick()});
let x0=null;stage.addEventListener('touchstart',e=>{x0=e.touches[0].clientX},{passive:true});
stage.addEventListener('touchend',e=>{const d=e.changedTouches[0].clientX-x0;if(Math.abs(d)>40)show(at+(d<0?1:-1))},{passive:true});
document.addEventListener('visibilitychange',tick);
new IntersectionObserver(([e])=>{seen=e.isIntersecting;tick()},{threshold:.2}).observe(stage);
setPlay(playing);show(0);

document.querySelectorAll('.ctl[data-for]').forEach(ctl=>{
  const track=$(ctl.dataset.for),items=[...track.children],[pause,prev,next]=ctl.querySelectorAll('button'),count=ctl.querySelector('.count');
  const pos=el=>el.offsetLeft-items[0].offsetLeft,end=()=>track.scrollLeft>=track.scrollWidth-track.clientWidth-2;
  const now=()=>items.reduce((b,el,i)=>Math.abs(pos(el)-track.scrollLeft)<Math.abs(pos(items[b])-track.scrollLeft)?i:b,0);
  const draw=()=>{count.textContent=(end()?items.length:now()+1)+' / '+items.length;prev.disabled=track.scrollLeft<2;next.disabled=end()};
  const go=d=>{const i=Math.min(items.length-1,Math.max(0,now()+d));track.scrollTo({left:pos(items[i]),behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'auto':'smooth'})};
  let on=!still,over=false,vis=false,tm;
  const run=()=>{clearInterval(tm);if(on&&!over&&vis)tm=setInterval(()=>{if(!document.hidden)end()?track.scrollTo({left:0,behavior:'smooth'}):go(1)},7000)};
  const set=v=>{on=v;pause.textContent=v?'❚❚':'▶';pause.setAttribute('aria-label',v?'暫停播放':'自動播放');run()};
  pause.addEventListener('click',()=>set(!on));
  prev.addEventListener('click',()=>{go(-1);run()});next.addEventListener('click',()=>{go(1);run()});
  track.addEventListener('mouseenter',()=>{over=true;run()});track.addEventListener('mouseleave',()=>{over=false;run()});
  track.addEventListener('touchstart',()=>set(false),{passive:true});
  new IntersectionObserver(([e])=>{vis=e.isIntersecting;run()},{threshold:.5}).observe(track);set(on);
  let t;track.addEventListener('scroll',()=>{clearTimeout(t);t=setTimeout(draw,60)},{passive:true});
  addEventListener('resize',draw);draw();
});

const form=$('form'),FORM='https://docs.google.com/forms/d/e/1FAIpQLScbnjPjisnZFJ3kJ3aPEtpkm4p7Q-W0REwFfa21CWO4aybcLA/formResponse';
const entry={session:1993333841,name:1384086094,email:1968321686,role:1874263681,software:1254974309,message:1953514519,news:570607661};
form.addEventListener('submit',async e=>{
  e.preventDefault();
  const d=new FormData(form),body=new URLSearchParams();
  for(const k in entry)body.set('entry.'+entry[k],(d.get(k)||(k==='news'?'不用':'')).trim());
  $('send').disabled=true;$('fail').hidden=true;
  try{
    await fetch(FORM,{method:'POST',mode:'no-cors',body});
    $('sentDay').textContent=d.get('session');$('sentMail').textContent=d.get('email').trim();
    form.hidden=true;$('sent').hidden=false;$('sent').focus({preventScroll:true});$('signup').scrollIntoView();
  }catch{$('fail').hidden=false}
  $('send').disabled=false;
});
const openRefund=()=>{if(location.hash==='#refund')$('refund').open=true};
addEventListener('hashchange',openRefund);openRefund();
}
