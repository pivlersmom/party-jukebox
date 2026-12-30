'use strict';
(()=>{
 const NS='urn:x-cast:jukester',c=cast.framework.CastReceiverContext.getInstance(),satz=document.getElementById('satz');
 const HEIM=/^http:\/\/(10\.\d{1,3}|192\.168|172\.(1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}(:\d{2,5})?\/tv\.html$/;
 let rahmen=null,jetzt='',herkunft='',zuletzt=Date.now(),da=false,warte=0;
 // Nur eine https-Adresse ohne Anmeldedaten und Zusätze, dazu Raum und Schlüssel in der bekannten Form
 const adresse=d=>{try{const u=new URL(String(d.basis));if(u.protocol!=='https:'||u.username||u.password||u.search||u.hash)return null;
  if(!/^[A-Z]{4}$/.test(d.raum)||!/^[\w-]{8,60}$/.test(d.k))return null;return {origin:u.origin,ziel:u.origin+u.pathname.replace(/\/+$/,'')+`/tv?cast#raum=${d.raum}&k=${d.k}`}}catch(e){return null}};
 c.addCustomMessageListener(NS,e=>{let d=e.data;if(typeof d==='string')try{d=JSON.parse(d)}catch(x){return}
  // JUKEIT im Heimnetz: Die TV-Anzeige läuft dort ohne https. In einem Rahmen verbietet der Browser das, deshalb geht der Fernseher ganz auf diese Seite.
  const s=d&&String(d.seite||'');if(s){if(!HEIM.test(s)){satz.textContent='Das ist keine Adresse aus dem Heimnetz.';return}
   document.querySelector('b').textContent='JUKEIT';satz.textContent='Öffnet die TV-Anzeige';setTimeout(()=>location.replace(s),1200);return}
  const a=d&&adresse(d);if(!a){satz.textContent='Das Handy hat keine gültige Internetadresse geschickt. Bitte Jukester zu Hause aktualisieren.';return}
  if(a.ziel===jetzt&&da)return;jetzt=a.ziel;herkunft=a.origin;da=false;zuletzt=Date.now();satz.textContent='Holt euer Spiel auf den Fernseher';
  if(rahmen)rahmen.remove();rahmen=document.createElement('iframe');rahmen.allow='autoplay';rahmen.setAttribute('sandbox','allow-scripts allow-same-origin');rahmen.style.visibility='hidden';rahmen.src=a.ziel;document.body.append(rahmen);
  clearTimeout(warte);warte=setTimeout(()=>{if(!da)satz.textContent='Euer Jukester ist unter '+new URL(herkunft).host+' gerade nicht erreichbar.'},20000)});
 // Die Spielseite meldet, ob ein Spiel offen ist. Ohne Spiel gibt der Fernseher nach fünf Minuten von selbst auf.
 addEventListener('message',e=>{if(!rahmen||e.source!==rahmen.contentWindow||e.origin!==herkunft||!e.data||e.data.jukester===undefined)return;
  if(!da){da=true;rahmen.style.visibility=''}if(e.data.jukester)zuletzt=Date.now()});
 setInterval(()=>{if(Date.now()-zuletzt>3e5)c.stop()},10000);
 c.start({disableIdleTimeout:true,skipPlayersLoad:true,statusText:'Jukester',customNamespaces:{[NS]:cast.framework.system.MessageType.JSON}})})();
