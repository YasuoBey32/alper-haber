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
(function(){var s=document.getElementById('vsec');function vg(){var i=s?s.value:0;try{if(s)localStorage.v=i}catch(e){}
document.querySelectorAll('.vt').forEach(function(t){t.hidden=t.dataset.i!=i});var t=document.querySelector('.vt[data-i="'+i+'"]');if(!t)return;
var d=t.querySelectorAll('div'),now=new Date(),dk=now.getHours()*60+now.getMinutes(),son=-1,k=document.getElementById('vkalan');d.forEach(function(x,j){x.classList.remove('simdi');var p=x.querySelector('b').textContent.split(':');if(+p[0]*60+ +p[1]<=dk)son=j});
if(son>=0)d[son].classList.add('simdi');var n=son+1<d.length?d[son+1]:null;if(k){if(n){var p=n.querySelector('b').textContent.split(':'),f=+p[0]*60+ +p[1]-dk;k.textContent=n.querySelector('span').textContent+' vaktine '+Math.floor(f/60)+' sa '+(f%60)+' dk kaldı'}else k.textContent='Yatsı vakti girdi'}}
if(s){try{if(localStorage.v)s.value=localStorage.v}catch(e){}s.onchange=vg;vg();setInterval(vg,60000)}
document.querySelectorAll('[data-ara]').forEach(function(a){a.onclick=function(ev){ev.preventDefault();var i=document.getElementById('ara');i.value=a.dataset.ara;i.dispatchEvent(new Event('input'));window.scrollTo({top:0,behavior:'smooth'})}});
var y=document.createElement('button');y.id='yukari';y.textContent='↑';y.setAttribute('aria-label','Yukarı');document.body.appendChild(y);y.onclick=function(){window.scrollTo({top:0,behavior:'smooth'})};
window.addEventListener('scroll',function(){y.style.display=window.scrollY>800?'block':'none'},{passive:true});})();
