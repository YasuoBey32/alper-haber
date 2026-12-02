(function(){var s=document.querySelectorAll('.slide'),b=document.querySelectorAll('.noktalar button'),i=0,t;
function git(n){if(!s.length)return;s[i].classList.remove('on');b[i].classList.remove('on');i=(n+s.length)%s.length;s[i].classList.add('on');b[i].classList.add('on');}
function bas(){clearInterval(t);t=setInterval(function(){git(i+1)},5000);}
b.forEach(function(x){x.addEventListener('mouseenter',function(){git(+x.dataset.i);bas()});x.addEventListener('click',function(){git(+x.dataset.i);bas()})});bas();
var sl=document.querySelector('.slider'),sx=0;if(sl){sl.addEventListener('touchstart',function(e){sx=e.touches[0].clientX},{passive:true});sl.addEventListener('touchend',function(e){var d=e.changedTouches[0].clientX-sx;if(Math.abs(d)>40){git(i+(d<0?1:-1));bas()}})}
function zaman(){var now=Date.now()/1000;document.querySelectorAll('time[data-t]').forEach(function(el){var d=now-(+el.dataset.t);if(d<60)el.textContent='az önce';else if(d<3600)el.textContent=Math.floor(d/60)+' dk önce';else if(d<86400)el.textContent=Math.floor(d/3600)+' saat önce'})}zaman();setInterval(zaman,60000);
var tm=document.getElementById('tema');if(tm)tm.onclick=function(){var d=document.documentElement.classList.toggle('dark');try{localStorage.k=d?'d':'l'}catch(e){}};
var a=document.getElementById('ara');if(!a)return;
function n(x){return x.toLocaleLowerCase('tr').replace(/ç/g,'c').replace(/ğ/g,'g').replace(/ı/g,'i').replace(/ö/g,'o').replace(/ş/g,'s').replace(/ü/g,'u')}
a.addEventListener('input',function(){var q=n(a.value.trim()),toplam=0;
document.querySelectorAll('.blok,.ikili').forEach(function(bl){var k=0;bl.querySelectorAll('[data-q]').forEach(function(c){var ok=!q||n(c.dataset.q).indexOf(q)>-1;c.style.display=ok?'':'none';if(ok)k++});bl.style.display=k?'':'none';toplam+=k});
var y=document.querySelector('.ust-alan');if(y)y.style.display=q?'none':'';var bo=document.getElementById('bos');if(bo)bo.hidden=toplam>0||!q;});})();
