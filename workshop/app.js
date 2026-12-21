{
const $=id=>document.getElementById(id);
const works=[
[22,'殺夫','韓秉庠',2026,'戶外看板',1148,636],[30,'亞細亞的孤兒','李根廣',2026,'街頭看板',1016,676],[26,'撒哈拉的故事','黃千慈',2026,'書封',868,678],
[24,'蒙馬特遺書','陳昱安',2026,'戶外看板',1018,678],[27,'殺夫','孟宣',2026,'活動看板',904,678],[23,'膜','Zoe',2026,'懸掛旗幟',1120,536],
[25,'蘋果的滋味','呂欣宜 Joie',2026,'書店海報',845,678],[29,'蘋果的滋味','陳筠臻',2026,'路燈旗幟',990,678],
[5,'淡水小鎮','王健鑫',2025,'街頭海報',1280,721],[14,'勸世三姊妹','犬句設計工作室 林可勳',2025,'燈箱海報',1280,721],[9,'暗戀桃花源','張可欣',2025,'節目冊',1280,722],
[2,'勸世三姊妹','吳彩琪',2025,'海報',1280,722],[3,'孽子','林瑋賸',2025,'戶外看板',696,397],[6,'淡水小鎮','Jolin Siu',2025,'海報',1280,722],
[13,'孽子','郭映彤',2025,'海報',1280,721],[12,'孽子','林佳微、蘇子翔、張可臻',2025,'海報',1280,721],
[7,'孽子','蔡若瑀',2024,'海報',1280,722],[1,'淡水小鎮','張茹茵',2024,'提袋',1280,721],[15,'暗戀桃花源','張可臻',2024,'雙聯海報',1280,722],
[11,'寶島一村','丁逸',2024,'戶外看板',1280,721],[10,'莎姆雷特','蔡辰釣',2024,'海報',1280,722],[4,'暗戀桃花源','許又文',2024,'鑰匙圈',1280,722],[16,'人間條件','黃章綺',2024,'燈箱海報',1280,960]];
$('grid').innerHTML=works.map(([n,p,who,y,kind,w,h])=>`<figure><img src="img/work-${n}.webp" width="${w}" height="${h}" loading="lazy" alt="《${p}》${kind}"><figcaption>《${p}》${who}，${y}</figcaption></figure>`).join('');

document.querySelectorAll('.ctl').forEach(ctl=>{
  const track=$(ctl.dataset.for),items=[...track.children],[prev,next]=ctl.querySelectorAll('button'),count=ctl.querySelector('.count');
  const pos=el=>el.offsetLeft-items[0].offsetLeft,end=()=>track.scrollLeft>=track.scrollWidth-track.clientWidth-2;
  const now=()=>items.reduce((b,el,i)=>Math.abs(pos(el)-track.scrollLeft)<Math.abs(pos(items[b])-track.scrollLeft)?i:b,0);
  const draw=()=>{count.textContent=(end()?items.length:now()+1)+' / '+items.length;prev.disabled=track.scrollLeft<2;next.disabled=end()};
  const go=d=>{const i=Math.min(items.length-1,Math.max(0,now()+d));track.scrollTo({left:pos(items[i]),behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'auto':'smooth'})};
  prev.addEventListener('click',()=>go(-1));next.addEventListener('click',()=>go(1));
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
