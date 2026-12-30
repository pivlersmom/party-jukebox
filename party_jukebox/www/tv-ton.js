/* ===================== JUKEIT TV: Ton auf dem Fernseher =====================
   Hat das Handy über Google Cast „Bild und Ton“ gewählt, meldet sich diese Seite bei Music Assistant als Lautsprecher an
   (Sendspin). Das Add-on schiebt dann die Musik samt Warteschlange vom Handy hierher (server.py: party_cast).
   Ohne diese Wahl passiert hier nichts, die Anzeige bleibt stumm wie immer. */
(function(){
'use strict';
var KEY='jukeitTon', TV=window.TV, p=null;
if(!window.globalThis) window.globalThis=window;   /* ältere Fernseh-Browser */
function melde(o){
  return fetch('party/cast',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(o)})
    .then(function(r){ return r.ok?r.json():{}; },function(){ return {}; });
}
function merke(v){ try{ if(v) sessionStorage.setItem(KEY,JSON.stringify(v)); else sessionStorage.removeItem(KEY); }catch(e){} }
var alt=null; try{ alt=JSON.parse(sessionStorage.getItem(KEY)||'null'); }catch(e){}
melde({a:'da',alt:!!alt}).then(function(j){ if(j.ton) start(j); else merke(null); });

function lade(){
  return new Promise(function(ok,nein){
    var s=document.createElement('script'); s.src='sendspin.min.js'; s.onload=ok; s.onerror=nein; document.head.appendChild(s);
  });
}
/* Darf diese Seite ohne Tastendruck Ton abspielen? Cast-Empfänger ja, normale Browser meist nicht. */
function darfTon(){
  return new Promise(function(ok){
    var C=window.AudioContext||window.webkitAudioContext, c;
    try{ c=new C(); }catch(e){ return ok(false); }
    var n=0, t=setInterval(function(){
      if(c.state!=='running'&&++n<20){ try{ c.resume(); }catch(e){} return; }
      clearInterval(t); var gut=c.state==='running'; try{ c.close(); }catch(e){} ok(gut);
    },150);
  });
}
function start(j){
  darfTon().then(function(gut){
    if(!gut) throw new Error('kein Ton erlaubt');
    return lade();
  }).then(function(){
    p=new window.SendspinPlayer({ playerId:j.id, clientName:j.name, baseUrl:'http://'+(j.ma||location.hostname)+':8927',
      codecs:['flac','pcm'], correctionMode:'quality-local' });
    window.addEventListener('pagehide',function(){ try{ p.disconnect('restart'); }catch(e){} });
    return p.connect();
  }).then(function(){
    merke(j); TV.ton=j.id; return melde({a:'bereit'});
  })['catch'](function(e){
    if(p) try{ p.disconnect('shutdown'); }catch(x){}
    merke(null); melde({a:'stumm',grund:String(e&&e.message||e).slice(0,120)});
  });
}
})();
