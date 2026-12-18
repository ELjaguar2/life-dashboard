"""Page /sport : mode sport pour tablette. JavaScript ES5 (iOS 9) : var, setInterval, XMLHttpRequest ; pas de meta refresh.
L'état de la séance est enregistré côté serveur (POST do/sport/state) pour survivre à une mise en veille."""
import json
import api, sport

CSS = """
*{-webkit-box-sizing:border-box;box-sizing:border-box}
html,body{margin:0;padding:0;min-height:100%}
body{background:#02060f;background:-webkit-radial-gradient(50% 0%,ellipse farthest-corner,#0b2147 0%,#050d22 50%,#02060f 100%);
 background:radial-gradient(ellipse farthest-corner at 50% 0%,#0b2147 0%,#050d22 50%,#02060f 100%);background-attachment:fixed;
 color:#dff4ff;font-family:"Avenir Next","Helvetica Neue","Segoe UI",Helvetica,Arial,sans-serif;font-weight:300;font-size:28px;line-height:1.2;
 -webkit-text-size-adjust:100%;-webkit-tap-highlight-color:rgba(0,0,0,0);-webkit-user-select:none;user-select:none}
a{color:#35e0ff;text-decoration:none}
.top{overflow:hidden;padding:18px 3vmin 12px 3vmin;border-bottom:1px solid rgba(53,224,255,.4);
 -webkit-box-shadow:0 8px 14px -12px rgba(53,224,255,.8);box-shadow:0 8px 14px -12px rgba(53,224,255,.8)}
.ttl{float:left;margin-top:10px;font-size:26px;font-size:2.6vmin;letter-spacing:.5vmin;text-transform:uppercase;color:#35e0ff;text-shadow:0 0 10px rgba(53,224,255,.8)}
.ttl small{display:block;font-size:16px;font-size:1.6vmin;letter-spacing:.3vmin;color:#8fc6e0;text-shadow:none}
.clk{float:right;font-size:64px;font-size:7.5vmin;font-weight:100;line-height:1;color:#fff;text-shadow:0 0 12px rgba(53,224,255,.9),0 0 32px rgba(53,224,255,.5)}
.bar{height:8px;margin:0;background:rgba(53,224,255,.15)}
.bar div{height:100%;background:#35e0ff;-webkit-box-shadow:0 0 12px #35e0ff;box-shadow:0 0 12px #35e0ff}
.main{padding:2.5vmin 3vmin 20vmin 3vmin;text-align:center}
.exn{font-size:40px;font-size:4.8vmin;font-weight:200;line-height:1.1;color:#fff;text-shadow:0 0 14px rgba(53,224,255,.6)}
.exd{margin-top:1.2vmin;font-size:36px;font-size:4.6vmin;font-weight:200;color:#35e0ff;text-shadow:0 0 12px rgba(53,224,255,.7)}
.lc{float:left;width:51%;text-align:left}
.rc{float:right;width:45%;text-align:center}
.exi{display:block;width:100%;max-width:76vh;margin:0 auto;background:#000;-webkit-mix-blend-mode:screen;mix-blend-mode:screen;
 -webkit-mask-image:-webkit-radial-gradient(50% 50%,circle farthest-side,#000 68%,rgba(0,0,0,0) 100%);mask-image:radial-gradient(circle farthest-side at 50% 50%,#000 68%,rgba(0,0,0,0) 100%)}
.pic{display:block;width:60%;margin:8vmin auto 0 auto;opacity:.75}
.clr{clear:both}
.exnote{margin-top:.8vmin;font-size:24px;font-size:2.8vmin;color:#8fc6e0}
.setn{margin:1.5vmin 0 0 0;font-size:70px;font-size:10vmin;font-weight:100;line-height:1;color:#fff;text-shadow:0 0 16px rgba(53,224,255,.8),0 0 40px rgba(53,224,255,.4)}
.setn small{font-size:.45em;color:#8fc6e0;text-shadow:none}
.tmr{margin:1.5vmin 0;font-size:130px;font-size:20vmin;font-weight:100;line-height:1;color:#fff;text-shadow:0 0 18px rgba(53,224,255,.9),0 0 50px rgba(53,224,255,.45)}
.tmr.sm{font-size:70px;font-size:9vmin}
.rlab{margin-top:2vmin;font-size:34px;font-size:4vmin;letter-spacing:1vmin;color:#4be0a0;text-shadow:0 0 14px rgba(75,224,160,.8)}
.rnext{font-size:28px;font-size:3.2vmin;color:#8fc6e0;margin-bottom:2vmin}
.seg{margin-top:1.5vmin;font-size:60px;font-size:8.6vmin;font-weight:200;letter-spacing:.8vmin}
.seg.w{color:#ffbe5c;text-shadow:0 0 18px rgba(255,190,92,.9),0 0 50px rgba(255,190,92,.5)}
.seg.e{color:#35e0ff;text-shadow:0 0 18px rgba(53,224,255,.9),0 0 50px rgba(53,224,255,.5)}
.tag{margin-top:1vmin;font-size:28px;font-size:3.4vmin;color:#8fc6e0}
.ok{font-size:50px;font-size:7vmin;color:#4be0a0;text-shadow:0 0 16px rgba(75,224,160,.8);margin:3vmin 0}
.b{display:block;width:100%;margin:2vmin 0 0 0;padding:2.6vmin 2vmin;font-family:inherit;font-weight:300;font-size:36px;font-size:4.4vmin;letter-spacing:.3vmin;text-transform:uppercase;
 color:#e8f6ff;background:rgba(53,224,255,.1);border:2px solid rgba(53,224,255,.7);border-radius:2px;-webkit-appearance:none;
 -webkit-box-shadow:0 0 16px rgba(53,224,255,.35);box-shadow:0 0 16px rgba(53,224,255,.35)}
.b.p{padding:4.2vmin 2vmin;font-size:48px;font-size:6.4vmin;background:rgba(53,224,255,.28);border-color:#35e0ff;color:#fff;
 -webkit-box-shadow:0 0 26px rgba(53,224,255,.6);box-shadow:0 0 26px rgba(53,224,255,.6)}
.b.g{border-color:#4be0a0;background:rgba(75,224,160,.2);-webkit-box-shadow:0 0 22px rgba(75,224,160,.5);box-shadow:0 0 22px rgba(75,224,160,.5)}
.b.s{font-size:28px;font-size:3.2vmin;padding:2vmin;border-color:rgba(53,224,255,.4);background:transparent;-webkit-box-shadow:none;box-shadow:none;color:#8fc6e0}
.row2{overflow:hidden;margin-top:2vmin}
.row2 .b{float:left;width:48.5%;margin:0}
.row2 .b+.b{float:right}
.ld{margin-top:2vmin;overflow:hidden}
.ld .l{float:left;width:22%;font-size:30px;font-size:3.4vmin;letter-spacing:.3vmin;color:#8fc6e0;text-align:left;padding-top:2.2vmin;text-transform:uppercase;font-size:2.6vmin}
.ld .b{float:left;width:17%;margin:0;padding:1.6vmin 0;font-size:48px;font-size:6vmin}
.ld input{float:left;width:38%;margin:0 1%;padding:1.2vmin 0;font-size:56px;font-size:7vmin;font-weight:200;text-align:center;font-family:inherit;color:#fff;
 background:rgba(255,255,255,.06);border:2px solid rgba(53,224,255,.5);border-radius:2px;-webkit-appearance:none}
.nav{position:fixed;left:0;right:0;bottom:0;padding:1.4vmin 2vmin 1.6vmin 2vmin;background:#03091a;background:rgba(3,9,26,.96);border-top:1px solid rgba(53,224,255,.5);
 -webkit-box-shadow:0 -6px 18px rgba(53,224,255,.15);box-shadow:0 -6px 18px rgba(53,224,255,.15)}
.nav .b{float:left;width:23%;margin:0 1% 0 1%;padding:2.4vmin 0;font-size:26px;font-size:2.9vmin}
.pause{position:fixed;top:0;left:0;right:0;bottom:0;z-index:5;background:rgba(2,6,15,.96);text-align:center;padding:8vmin 6vmin}
.pause .tmr{font-size:110px;font-size:16vmin}
.demo{display:inline-block;margin-left:1.2vmin;padding:2px 10px;font-size:15px;font-size:1.5vmin;background:#ffbe5c;color:#1a1200;letter-spacing:.2vmin}
.sel{margin-top:3vmin;font-size:28px;font-size:3.2vmin;letter-spacing:.5vmin;text-transform:uppercase;color:#8fc6e0;text-align:left}
.b .dn{display:block;font-size:.55em;letter-spacing:.3vmin;color:#8fc6e0}
.rec{text-align:left;margin:1.5vmin 0;font-size:34px;font-size:4vmin;overflow:hidden}
.rec span{float:right;color:#35e0ff}
#fl{position:fixed;top:0;left:0;right:0;bottom:0;z-index:9;background:#35e0ff;opacity:0;pointer-events:none}
#fl.on{-webkit-animation:fl .45s ease-out 3;animation:fl .45s ease-out 3}
@-webkit-keyframes fl{0%{opacity:.85}100%{opacity:0}}
@keyframes fl{0%{opacity:.85}100%{opacity:0}}
/* TV : la bande d'écoute de Jarvis occupe le bas à droite : les boutons restent dans la moitié gauche */
.tv .nav{right:50%}
.tv .main{padding-bottom:10vmin}
@media (max-aspect-ratio:1/1){.lc,.rc{float:none;width:100%}.rc{margin-bottom:2vmin}.exi{max-width:44vh}.lc{text-align:center}}
@media (max-height:850px) and (min-width:900px){.tmr{font-size:15vmin}.seg{font-size:7.5vmin;margin-top:.5vmin}.exn{font-size:4.6vmin}.exd{font-size:4vmin;margin-top:.4vmin}
 .tag{font-size:2.8vmin;margin-top:.4vmin}.b.p{padding:3vmin 2vmin}.setn{font-size:8.5vmin}.main{padding-top:1vmin}.ok{margin:1.5vmin 0}}
"""

JS = r"""
var D=DATA,S=D.state,A={},AC=null,lastSeg=-1,segC={},lastB=0;
function $(i){return document.getElementById(i);}
function esc(s){return String(s==null?'':s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');}
function now(){return new Date().getTime();}
function p2(n){return (n<10?'0':'')+n;}
function Cn(){return {acc:0,t0:0};}
function Cv(c){return c.acc+(c.t0?now()-c.t0:0);}
function Cs(c){if(!c.t0){c.t0=now();}}
function Cp(c){if(c.t0){c.acc+=now()-c.t0;c.t0=0;}}
function fmt(ms,h){var s=Math.max(0,Math.floor(ms/1000)),m=Math.floor(s/60),hh=Math.floor(m/60);s=s%60;if(h||hh>0){return hh+':'+p2(m%60)+':'+p2(s);}return p2(m)+':'+p2(s);}
function fmtC(ms){return fmt(Math.ceil(ms/1000)*1000);}
function post(url,obj,cb){var x=new XMLHttpRequest();x.open('POST',url,true);x.setRequestHeader('Content-Type','application/json');
 x.onreadystatechange=function(){if(x.readyState===4&&cb){var r=null;try{r=JSON.parse(x.responseText);}catch(e){}cb(x.status===200,r);}};x.send(JSON.stringify(obj));}
function save(){if(S&&(S.phase==='run'||S.phase==='recap')){post('do/sport/state',S);}}
function unlock(){try{var C=window.AudioContext||window.webkitAudioContext;if(C&&!AC){AC=new C();var b=AC.createBuffer(1,1,22050),s=AC.createBufferSource();s.buffer=b;s.connect(AC.destination);if(s.start){s.start(0);}else{s.noteOn(0);}}
 if(AC&&AC.state==='suspended'&&AC.resume){AC.resume();}}catch(e){}}
function beep(n,hi){if(!AC){return;}try{var i;for(i=0;i<n;i++){(function(k){var o=AC.createOscillator(),g=AC.createGain(),t=AC.currentTime+k*0.28;o.type='sine';o.frequency.value=hi?1175:880;g.gain.value=0.6;o.connect(g);g.connect(AC.destination);
 if(o.start){o.start(t);o.stop(t+0.18);}else{o.noteOn(t);o.noteOff(t+0.18);}})(i);}}catch(e){}}
function flash(){var f=$('fl');f.className='';void f.offsetWidth;f.className='on';}
function cur(){return S.items[S.idx];}
function segs(ex){if(segC[ex.id]){return segC[ex.id];}var e=ex.extra||{},o=[],b,r;
 for(b=1;b<=e.blocks;b++){for(r=1;r<=e.reps;r++){o.push({t:'w',d:e.work,b:b,r:r});if(r<e.reps){o.push({t:'e',d:e.easy,b:b,r:r});}else if(b<e.blocks){o.push({t:'l',d:e.block_rest,b:b,r:r});}}}
 segC[ex.id]=o;return o;}
function segAt(sg,ms){var t=0,i;for(i=0;i<sg.length;i++){if(ms<t+sg[i].d*1000){return {i:i,left:t+sg[i].d*1000-ms};}t+=sg[i].d*1000;}return {i:sg.length,left:0};}
function segTotal(sg){var t=0,i;for(i=0;i<sg.length;i++){t+=sg[i].d;}return t;}
function touched(ex){return (S.sets[ex.id]||0)>0||!!S.doneEx[ex.id];}
function setsTotal(){var t=0,k;for(k in S.sets){if(S.sets.hasOwnProperty(k)){t+=S.sets[k];}}return t;}
function xOwn(ex){return S.xid===ex.id;}
function xRun(ex){return xOwn(ex)&&S.x.t0>0;}
function xStarted(ex){return xOwn(ex)&&(S.x.acc>0||S.x.t0>0);}
function resetX(){Cp(S.x);S.x=Cn();S.xid=S.items[S.idx].id;lastSeg=-1;}

function selectHtml(){var h='<div class="top"><div class="ttl">Mode sport'+(D.demo?'<span class="demo">DÉMO</span>':'')+'<small>Choisis ta séance</small></div></div><div class="main">',i,s,t=-1;
 for(i=0;i<D.sessions.length;i++){if(D.sessions[i].day===D.today){t=i;}}
 if(t>=0&&D.sessions[t].items[0].kind!=='rest'){h+='<button class="b p" onclick="A.start('+t+')">Séance du jour<span class="dn">'+esc(D.sessions[t].session)+'</span></button>';}
 else{h+='<div class="exd">Aujourd\'hui : repos</div><div class="exnote">Repos complet ou marche</div>';}
 h+='<div class="sel">Une autre séance</div>';
 for(i=0;i<D.sessions.length;i++){s=D.sessions[i];if(s.items[0].kind==='rest'||i===t){continue;}
  h+='<button class="b" onclick="A.start('+i+')"><span class="dn">'+esc(s.day_name)+'</span>'+esc(s.session)+'</button>';}
 return h+'<a class="b s" style="margin-top:4vmin;text-align:center" href="./">← Tableau de bord</a></div>';}

function head(){var n=S.items.length,pct=Math.round(100*(S.idx+(S.doneEx[cur().id]?1:0))/n);
 return '<div class="top"><div class="ttl">'+esc(S.session)+'<small>Exercice '+(S.idx+1)+' / '+n+(D.demo?' · démo':'')+'</small></div><div class="clk" id="gclk">'+fmt(Cv(S.g),true)+'</div></div><div class="bar"><div style="width:'+pct+'%"></div></div>';}

var PIC='<svg class="pic" viewBox="0 0 100 60"><g fill="none" stroke="#35e0ff" stroke-width="3" stroke-linecap="round"><path d="M18 14v32M28 8v44M82 14v32M72 8v44M28 30h44M10 24v12M90 24v12"/></g></svg>';
function imgHtml(src){return '<div class="rc">'+(src?'<img class="exi" src="'+src+'" alt="">':PIC)+'</div>';}
function exHtml(ex){return imgHtml(ex.img)+'<div class="lc">'+exBody(ex)+'</div><div class="clr"></div>';}
function exBody(ex){var h='<div class="exn">'+esc(ex.name)+'</div>',n,N,dn=!!S.doneEx[ex.id];
 if(ex.detail){h+='<div class="exd">'+esc(ex.detail)+'</div>';}
 if(ex.note){h+='<div class="exnote">'+esc(ex.note)+'</div>';}
 if(ex.kind==='sets'){n=S.sets[ex.id]||0;N=ex.sets;
  if(dn){h+='<div class="ok">✓ '+n+' / '+N+' séries</div><button class="b p g" onclick="A.next()">Exercice suivant ▶</button>';}
  else{h+='<div class="setn">Série '+Math.min(n+1,N)+'<small> / '+N+'</small></div>';
   h+='<div class="ld"><div class="l">Charge</div><button class="b" onclick="A.ld(-1)">−</button><input id="ldv" type="number" step="0.5" min="0" value="'+(S.loads[ex.name]==null?'':S.loads[ex.name])+'" placeholder="kg" onchange="A.ldSet(this.value)"><button class="b" onclick="A.ld(1)">+</button></div>';
   if(ex.dur_s>0){h+='<div class="tmr sm" id="xclk">'+fmtC(ex.dur_s*1000-(xOwn(ex)?Cv(S.x):0))+'</div><button class="b" onclick="A.xStart()">'+(xRun(ex)?'Relancer':'Chrono '+ex.dur_s+' s')+'</button>';}
   h+='<button class="b p" onclick="A.setDone()">Série faite ✓</button>';
   if(n>0){h+='<button class="b s" onclick="A.undo()">↶ Annuler la dernière série</button>';}}
  return h;}
 if(dn){return h+'<div class="ok">✓ Terminé</div><button class="b p g" onclick="A.next()">Suivant ▶</button>';}
 if(ex.kind==='countdown'){h+='<div class="tmr" id="xclk">'+fmtC(ex.dur_s*1000-(xOwn(ex)?Cv(S.x):0))+'</div>';
  h+=xStarted(ex)?'<button class="b p g" onclick="A.xFinish()">Terminé ✓</button>':'<button class="b p" onclick="A.xStart()">Démarrer</button>';return h;}
 if(ex.kind==='countup'){h+='<div class="tmr" id="xclk">'+fmt(xOwn(ex)?Cv(S.x):0,true)+'</div>';
  h+=xStarted(ex)?'<button class="b p g" onclick="A.xFinish()">Terminé ✓</button>':'<button class="b p" onclick="A.xStart()">Démarrer</button>';return h;}
 if(ex.kind==='interval'){
  if(!xStarted(ex)){return h+'<div class="tmr sm">'+segTotal(segs(ex))/60+' min</div><button class="b p" onclick="A.xStart()">Démarrer</button>';}
  var sg=segs(ex),a=segAt(sg,Cv(S.x)),s=sg[Math.min(a.i,sg.length-1)],nx=sg[a.i+1];
  h+='<div class="seg '+(s.t==='w'?'w':'e')+'" id="slab">'+(s.t==='w'?'VITE !':(s.t==='l'?'TROT LONG':'TROT'))+'</div><div class="tmr" id="sclk">'+fmtC(a.left)+'</div>';
  h+='<div class="tag">Bloc '+s.b+' / '+ex.extra.blocks+' · Répétition '+s.r+' / '+ex.extra.reps+'</div>';
  h+='<div class="tag" id="stot">'+(nx?'Ensuite : '+(nx.t==='w'?'vite':(nx.t==='l'?'trot long':'trot'))+' '+nx.d+' s':'Dernière phase')+'</div>';
  return h+'<button class="b p g" onclick="A.xFinish()">Terminé ✓</button>';}
 return h;}

function restHtml(){var ex=cur(),nx=S.rest.next==='ex'?S.items[S.idx+1]:ex,n=S.sets[ex.id]||0;
 return imgHtml(nx.img)+'<div class="lc"><div class="rlab" style="margin-top:0">REPOS</div><div class="tmr" id="rclk">'+fmtC(S.rest.dur*1000-Cv(S.rest.c))+'</div><div class="rnext">Ensuite : '+
  (S.rest.next==='ex'?esc(nx.name):'série '+(n+1)+' / '+ex.sets+' · '+esc(ex.name))+'</div>'+
  '<div class="row2"><button class="b" style="font-size:5vmin;padding:2.6vmin 0" onclick="A.restAdd()">+15 s</button><button class="b p" style="font-size:5vmin;padding:2.6vmin 0" onclick="A.restSkip()">Passer ▶</button></div></div><div class="clr"></div>';}

function runHtml(){var h=head()+'<div class="main">'+(S.rest?restHtml():exHtml(cur()))+'</div>';
 h+='<div class="nav"><button class="b" onclick="A.prev()">◀ Préc.</button><button class="b" onclick="A.pause()">❚❚ Pause</button><button class="b" onclick="A.recap()">Terminer</button><button class="b" onclick="A.next()">Suiv. ▶</button></div>';
 if(S.paused){h+='<div class="pause"><div class="rlab" style="color:#35e0ff">PAUSE</div><div class="tmr">'+fmt(Cv(S.g),true)+'</div><button class="b p" onclick="A.resume()">Reprendre</button></div>';}
 return h;}

function recapHtml(){var h='<div class="top"><div class="ttl">Récap<small>'+esc(S.session)+'</small></div></div><div class="main">',i,ex,dn=0;
 h+='<div class="tmr sm">'+fmt(Cv(S.g),true)+'</div><div class="tag">durée totale</div>';
 h+='<div class="rec" style="margin-top:3vmin">Séries faites<span>'+setsTotal()+'</span></div>';
 for(i=0;i<S.items.length;i++){ex=S.items[i];if(touched(ex)){dn++;h+='<div class="rec" style="font-size:3vmin;color:#9fdcf5">'+esc(ex.name)+'<span>'+(ex.kind==='sets'?(S.sets[ex.id]||0)+' / '+ex.sets+(S.loads[ex.name]?' · '+S.loads[ex.name]+' kg':''):'✓')+'</span></div>';}}
 if(!dn){h+='<div class="exnote">Aucun exercice terminé : rien ne sera compté.</div>';}
 h+='<button class="b p g" id="sv" onclick="A.save()">Enregistrer la séance</button><button class="b" onclick="A.back()">◀ Reprendre la séance</button><button class="b s" onclick="A.abort()">Abandonner sans enregistrer</button></div>';
 return h;}

function doneHtml(){return '<div class="top"><div class="ttl">Séance terminée</div></div><div class="main"><div class="ok">✓</div><div class="exd">'+esc(S.msg)+'</div>'+
 '<a class="b p" style="margin-top:5vmin;text-align:center" href="./">Tableau de bord</a><button class="b" onclick="A.again()">Nouvelle séance</button></div>';}

function render(){var h;if(!S){h=selectHtml();}else if(S.phase==='recap'){h=recapHtml();}else if(S.phase==='done'){h=doneHtml();}else{h=runHtml();}
 $('app').innerHTML=h;}

function sess(i){var s=D.sessions[i],it=[],k;for(k=0;k<s.items.length;k++){if(s.items[k].kind!=='rest'){it.push(s.items[k]);}}return {s:s,it:it};}
A.start=function(i){unlock();var q=sess(i),loads={},k;for(k=0;k<q.it.length;k++){if(q.it[k].last_kg){loads[q.it[k].name]=q.it[k].last_kg;}}
 S={phase:'run',day:q.s.day,session:q.s.session,items:q.it,idx:0,g:Cn(),x:Cn(),xid:q.it[0].id,rest:null,sets:{},doneEx:{},loads:loads,paused:false};
 Cs(S.g);lastSeg=-1;save();render();};
A.setDone=function(){unlock();var ex=cur(),n=(S.sets[ex.id]||0)+1;S.sets[ex.id]=n;S.x=Cn();
 if(n>=ex.sets){S.doneEx[ex.id]=true;
  if(S.idx>=S.items.length-1){A.recap();return;}
  if(ex.rest_s>0){S.rest={dur:ex.rest_s,c:Cn(),next:'ex'};Cs(S.rest.c);lastB=0;}else{S.idx++;resetX();}}
 else if(ex.rest_s>0){S.rest={dur:ex.rest_s,c:Cn(),next:'set'};Cs(S.rest.c);lastB=0;}
 save();render();};
A.undo=function(){var ex=cur();if((S.sets[ex.id]||0)>0){S.sets[ex.id]--;delete S.doneEx[ex.id];S.rest=null;save();render();}};
A.restAdd=function(){unlock();S.rest.dur+=15;save();update();};
function endRest(quiet){var nx=S.rest.next;S.rest=null;if(nx==='ex'){S.idx++;resetX();}if(!quiet){beep(2,true);flash();}save();render();}
A.restSkip=function(){unlock();endRest(true);};
A.next=function(){unlock();if(S.idx<S.items.length-1){S.idx++;S.rest=null;resetX();save();render();}else{A.recap();}};
A.prev=function(){unlock();if(S.idx>0){S.idx--;S.rest=null;resetX();save();render();}};
A.xStart=function(){unlock();var ex=cur();S.xid=ex.id;S.x=Cn();Cs(S.x);lastSeg=-1;save();render();};
A.xFinish=function(){var ex=cur();Cp(S.x);S.doneEx[ex.id]=true;A.next();};
A.ld=function(d){var ex=cur(),v=parseFloat(S.loads[ex.name])||0;v=Math.max(0,Math.round((v+d)*2)/2);S.loads[ex.name]=v;save();render();};
A.ldSet=function(v){var x=parseFloat(String(v).replace(',','.'));S.loads[cur().name]=isNaN(x)?null:x;save();};
A.pause=function(){S.paused=true;S.fl={g:S.g.t0>0,x:S.x.t0>0,r:!!(S.rest&&S.rest.c.t0>0)};Cp(S.g);Cp(S.x);if(S.rest){Cp(S.rest.c);}save();render();};
A.resume=function(){unlock();S.paused=false;if(S.fl){if(S.fl.g){Cs(S.g);}if(S.fl.x){Cs(S.x);}if(S.fl.r&&S.rest){Cs(S.rest.c);}}S.fl=null;save();render();};
A.recap=function(){Cp(S.g);Cp(S.x);S.rest=null;S.paused=false;S.phase='recap';save();render();};
A.back=function(){S.phase='run';Cs(S.g);save();render();};
A.abort=function(){if(window.confirm('Abandonner la séance sans l\'enregistrer ?')){post('do/sport/abort',{});S=null;render();}};
A.again=function(){S=null;render();};
A.save=function(){var b=$('sv'),cl=[],ld={},i,ex;b.innerHTML='Enregistrement…';
 for(i=0;i<S.items.length;i++){ex=S.items[i];if(touched(ex)){if(ex.counts&&cl.indexOf(ex.counts)<0){cl.push(ex.counts);}if(ex.kind==='sets'&&S.loads[ex.name]>0){ld[ex.name]=S.loads[ex.name];}}}
 post('do/sport/finish',{session:S.session,duration_s:Math.round(Cv(S.g)/1000),sets_done:setsTotal(),classes:cl,loads:ld},function(ok,r){
  if(ok&&r){S={phase:'done',msg:r.message,items:[],sets:{}};render();}else{b.innerHTML='Échec : réessayer';}});};

function update(){if(!S||S.phase!=='run'||S.paused){return;}var g=$('gclk'),ex=cur(),el,l,a,sg;if(g){g.innerHTML=fmt(Cv(S.g),true);}
 if(S.rest){l=S.rest.dur*1000-Cv(S.rest.c);el=$('rclk');if(l<=0){endRest(false);return;}if(el){el.innerHTML=fmtC(l);}
  var sec=Math.ceil(l/1000);if(sec<=3&&sec!==lastB){lastB=sec;beep(1,false);}return;}
 if(!xRun(ex)||S.doneEx[ex.id]){return;}el=$('xclk');
 if(ex.kind==='countdown'){l=ex.dur_s*1000-Cv(S.x);if(l<=0){Cp(S.x);S.doneEx[ex.id]=true;beep(3,true);flash();save();render();return;}if(el){el.innerHTML=fmtC(l);}}
 else if(ex.kind==='sets'&&ex.dur_s>0){l=ex.dur_s*1000-Cv(S.x);if(l<=0){S.x=Cn();beep(3,true);flash();save();render();return;}if(el){el.innerHTML=fmtC(l);}}
 else if(ex.kind==='countup'){if(el){el.innerHTML=fmt(Cv(S.x),true);}}
 else if(ex.kind==='interval'){sg=segs(ex);a=segAt(sg,Cv(S.x));
  if(a.i>=sg.length){Cp(S.x);S.doneEx[ex.id]=true;beep(3,true);flash();save();render();return;}
  if(a.i!==lastSeg){if(lastSeg>=0){beep(sg[a.i].t==='w'?2:1,sg[a.i].t==='w');flash();}lastSeg=a.i;render();return;}
  el=$('sclk');if(el){el.innerHTML=fmtC(a.left);}}}

if(S&&S.phase!=='run'&&S.phase!=='recap'){S=null;}
(function(){var m={},a,b,it,i;for(a=0;a<D.sessions.length;a++){it=D.sessions[a].items;for(b=0;b<it.length;b++){m[it[b].id]=it[b].img;}}
 if(S&&S.items){for(i=0;i<S.items.length;i++){if(m[S.items[i].id]!==undefined){S.items[i].img=m[S.items[i].id];}}}})();
render();
setInterval(update,250);
document.addEventListener('touchend',unlock,false);
"""

TEMPLATE = ('<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no">'
            '<meta name="apple-mobile-web-app-capable" content="yes"><title>Mode sport</title><style>__CSS__</style></head>'
            '<body__BC__><div id="app"></div><div id="fl"></div><script>var DATA=__DATA__;__JS__</script></body></html>')

def page(c, v, tv=False):
    data = {"sessions": sport.sessions(c), "state": sport.get_state(c), "today": api.today().weekday(), "demo": bool(v["demo"])}
    js = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return TEMPLATE.replace("__BC__", ' class="tv"' if tv else "").replace("__CSS__", CSS).replace("__DATA__", js).replace("__JS__", JS)
