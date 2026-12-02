(function(){var s=document.querySelectorAll('.slide'),b=document.querySelectorAll('.noktalar button'),i=0,t;
function git(n){if(!s.length)return;s[i].classList.remove('on');b[i].classList.remove('on');i=(n+s.length)%s.length;s[i].classList.add('on');b[i].classList.add('on');}
function bas(){clearInterval(t);t=setInterval(function(){git(i+1)},5000);}
b.forEach(function(x){x.addEventListener('mouseenter',function(){git(+x.dataset.i);bas()});x.addEventListener('click',function(){git(+x.dataset.i);bas()})});bas();
var a=document.getElementById('ara');if(!a)return;
function n(x){return x.toLocaleLowerCase('tr').replace(/ç/g,'c').replace(/ğ/g,'g').replace(/ı/g,'i').replace(/ö/g,'o').replace(/ş/g,'s').replace(/ü/g,'u')}
a.addEventListener('input',function(){var q=n(a.value.trim()),toplam=0;
document.querySelectorAll('.blok').forEach(function(bl){var k=0;bl.querySelectorAll('[data-q]').forEach(function(c){var ok=!q||n(c.dataset.q).indexOf(q)>-1;c.style.display=ok?'':'none';if(ok)k++});bl.style.display=k?'':'none';toplam+=k});
var y=document.querySelector('.ust-alan');if(y)y.style.display=q?'none':'';var bo=document.getElementById('bos');if(bo)bo.hidden=toplam>0||!q;});})();
