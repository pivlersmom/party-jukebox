/* ===================== JUKEIT TV: Silvester-Countdown =====================
   31.12. ab 18 Uhr: kleine Restzeit neben der Uhr · letzte Minute: groß über den ganzen Bildschirm · Mitternacht: Feuerwerk.
   Die Zeit kommt vom Add-on (party/tv.json, Feld „now“), denn Fernseher gehen oft ein paar Sekunden falsch.
   Schalter und Probe: Jukebox → ⚙ → TV & Räume. Direkt testen: tv.html?silvester=20 (Sekunden bis Mitternacht). */
(function(){
'use strict';
var TV=window.TV, $=function(i){ return document.getElementById(i); }, _t=window._t||function(s){ return s; };
var ZEIGEN_AB=6*3600, GROSS=60, FEIER=45, off=0, best=1e9, probe=0, zuletzt=-1, laeuft=false;
var m=/[?&]silvester=(\d+)/.exec(location.search); if(m) probe=Date.now()+Math.min(600,+m[1])*1000;
var en=!!(window.JL&&JL.lang==='en');

var pill=document.createElement('div'); pill.id='svP'; pill.hidden=true;
var uhr=document.querySelector('.clk'); if(uhr) uhr.appendChild(pill);
var ov=document.createElement('div'); ov.id='svO';
ov.innerHTML='<canvas id="svC"></canvas><div class="sx"><div class="k" id="svK"></div><div class="n" id="svN"></div><div class="u" id="svU"></div></div>';
document.body.appendChild(ov);

/* Uhr des Add-ons: Die schnellste Antwort gilt, sie ist am genauesten */
function uhrzeit(){
  var a=Date.now();
  fetch('party/tv.json?_='+a,{cache:'no-store'}).then(function(r){ return r.json(); }).then(function(j){
    var b=Date.now(); if(j&&j.now&&b-a<=best+40){ best=b-a; off=j.now*1000-(a+b)/2; }
  })['catch'](function(){});
}
uhrzeit(); setTimeout(uhrzeit,3000); setInterval(function(){ best+=20; uhrzeit(); },60000);

function jetzt(){ return m?Date.now():Date.now()+off; }
/* Beginn des Jahres, um das es gerade geht: im Januar das laufende, sonst das nächste */
function ziel(t){ var d=new Date(t); return new Date(d.getFullYear()+(d.getMonth()===0?0:1),0,1).getTime(); }
function zwei(n){ return (n<10?'0':'')+n; }

function takt(){
  var t=jetzt(), S=TV.set||{}, test=0;
  if(probe) test=probe; else if(S.cd_test) test=S.cd_test*1000;
  if(test&&t>test+FEIER*1000+5000){ test=0; if(m) probe=0; }
  var an=test||S.countdown!==false, z=test||ziel(t), rest=Math.ceil((z-t)/1000), jahr=new Date(ziel(t)).getFullYear();
  /* kleine Restzeit, danach bis 3 Uhr der Neujahrsgruß */
  var klein=an&&((rest>0&&rest<=ZEIGEN_AB)||(rest<=0&&rest>-3*3600));
  pill.hidden=!klein;
  if(klein){
    var h=Math.floor(rest/3600), txt=rest>0?'<i>'+(en?'to ':'bis ')+jahr+'</i><b>'+(h?h+':'+zwei(Math.floor(rest%3600/60)):Math.floor(rest/60))+':'+zwei(rest%60)+'</b>'
      :'<i>'+(en?'Happy New Year':'Frohes neues Jahr')+'</i><b>'+jahr+'</b>';
    if(pill.innerHTML!==txt) pill.innerHTML=txt;
  }
  var gross=an&&rest<=GROSS&&rest>-FEIER;
  ov.classList.toggle('on',!!gross);
  if(!gross){ if(laeuft) stopp(); zuletzt=-1; return; }
  if(rest>0){
    if(rest===zuletzt) return; zuletzt=rest;
    ov.className='on'+(rest<=10?' heiss':'');
    $('svK').textContent=en?'New Year in':'Neues Jahr in'; $('svN').textContent=rest; $('svU').textContent=en?(rest===1?'second':'seconds'):(rest===1?'Sekunde':'Sekunden');
    var n=$('svN'); n.style.animation='none'; void n.offsetWidth; n.style.animation='';
  }else if(!laeuft){
    ov.className='on neu'; $('svK').textContent=en?'Happy New Year!':'Frohes neues Jahr!'; $('svN').textContent=jahr; $('svU').textContent='🥂 🎆 🍾';
    feuer();
  }
}
setInterval(takt,100);

/* ---------- Feuerwerk ---------- */
var FARBEN=['#ff2ec8','#8b5cff','#00f0e0','#ffd23f','#ff8a3d','#7dff8a','#ffffff'], teile=[], raf=0, naechste=0, vor=0;
function feuer(){
  laeuft=true; teile=[]; naechste=0; vor=0; var c=$('svC'), k=TV.lite?0.5:1;
  c.width=Math.round(innerWidth*k); c.height=Math.round(innerHeight*k);
  raf=requestAnimationFrame(bild);
}
function stopp(){ laeuft=false; cancelAnimationFrame(raf); teile=[]; var c=$('svC'); c.getContext('2d').clearRect(0,0,c.width,c.height); }
function bild(now){
  if(!laeuft) return; raf=requestAnimationFrame(bild);
  if(TV.lite&&now-vor<45) return;
  var c=$('svC'), x=c.getContext('2d'), W=c.width, H=c.height, dt=Math.min(.06,vor?(now-vor)/1000:.016); vor=now;
  if(now>naechste){
    naechste=now+(TV.lite?900:380)+Math.random()*(TV.lite?500:350);
    var cx=W*(.1+Math.random()*.8), cy=H*(.12+Math.random()*.42), f=FARBEN[Math.floor(Math.random()*FARBEN.length)], N=TV.lite?26:64, kraft=H*(.3+Math.random()*.25);
    for(var i=0;i<N;i++){ var a=Math.PI*2*i/N, v=kraft*(.55+Math.random()*.45); teile.push({x:cx,y:cy,vx:Math.cos(a)*v,vy:Math.sin(a)*v,l:1,f:f}); }
  }
  x.globalCompositeOperation='destination-out'; x.fillStyle='rgba(0,0,0,'+(TV.lite?.35:.18)+')'; x.fillRect(0,0,W,H); x.globalCompositeOperation='lighter';
  var r=Math.max(1.2,H/420), neu=[];
  for(var j=0;j<teile.length;j++){
    var p=teile[j]; p.l-=dt*.62; if(p.l<=0) continue;
    p.vx*=1-1.5*dt; p.vy=p.vy*(1-1.5*dt)+H*.22*dt; p.x+=p.vx*dt; p.y+=p.vy*dt;
    x.globalAlpha=p.l; x.fillStyle=p.f; x.fillRect(p.x-r,p.y-r,r*2,r*2); neu.push(p);
  }
  x.globalAlpha=1; teile=neu;
}
})();
