"""Script du dashboard (ES5 strict : var, XMLHttpRequest, pas de fetch ni de flèches ; iOS 9).
- rafraîchit le contenu par XHR (fragment /?frag=1) sans recharger la page, en gardant focus et défilement ;
- aucune mise à jour dans les 10 s après une touche ou un toucher, ni tant qu'une section est ouverte ;
- cartes ouvrables en vue détaillée (OK/Entrée, toucher, #section, openSection('id')) ; fermeture : Retour, toucher dehors, bouton.
Secours : <noscript> meta refresh ; si ce script ne démarre pas, la 2e balise <script> recharge la page après 45 s."""

JS = r"""
(function(){
'use strict';
var D=document,W=window,OPEN=null,lastAct=0,lastRef=0,busy=false,fails=0,live=$('live'),wrap=$('wrap'),ov=$('ov'),ob=$('ob'),bd=$('bd');
function $(i){return D.getElementById(i);}
function now(){return new Date().getTime();}
var ALIAS={sleep:'sommeil',weight:'poids',poid:'poids',tasks:'taches',task:'taches',summary:'resume',day:'resume',journee:'resume',recurring:'recurrences',
 refaire:'recurrences',projects:'projets',project:'projets',goals:'objectifs',streak:'resume',serie:'resume',calories:'nutrition',food:'nutrition',seance:'sport',sports:'sport',mission:'missions',run:'course',running:'course',footing:'course',carte:'course',map:'course',gpx:'course',derniere:'course'};
function norm(id){id=String(id==null?'':id).toLowerCase().replace(/^#/,'');try{id=decodeURIComponent(id);}catch(e){}
 id=id.replace(/[éèêë]/g,'e').replace(/[àâ]/g,'a').replace(/[ôö]/g,'o').replace(/[ûù]/g,'u').replace(/[îï]/g,'i').replace(/ç/g,'c').replace(/[^a-z0-9]/g,'');return ALIAS[id]||id;}
function isCard(t){return !!(t&&t.nodeType===1&&t.getAttribute('data-t')&&/(^| )card( |$)/.test(t.className));}
function cardOf(t){while(t&&t!==D){if(isCard(t)){return t;}t=t.parentNode;}return null;}
function interactive(t,stop){while(t&&t!==stop&&t!==D){var n=t.nodeName;if(n==='A'||n==='BUTTON'||n==='INPUT'||n==='SELECT'||n==='TEXTAREA'||n==='FORM'){return true;}t=t.parentNode;}return false;}
function inside(t,root){while(t){if(t===root){return true;}t=t.parentNode;}return false;}
function act(){lastAct=now();}
function setT(v){ov.style.webkitTransform=v;ov.style.transform=v;}

/* ---------- vue détaillée ---------- */
function fill(id){var card=$('c-'+id),det=card&&card.querySelector('.det'),key=null,a=D.activeElement,st=ob.scrollTop;
 if(!det){return false;}
 if(a&&inside(a,ob)&&a.getAttribute){key=a.getAttribute('data-k');}
 ob.innerHTML='<div class="oh"><h2>'+card.getAttribute('data-t')+'</h2><button id="ox" class="btn" type="button" data-k="ox">✕ Fermer</button></div>'+det.innerHTML;
 ob.scrollTop=st;
 if(key){var e=ob.querySelector('[data-k="'+key+'"]');if(e){e.focus();ob.scrollTop=st;}}
 return true;}
function openSection(id){id=norm(id);var card=$('c-'+id),r,f,sx,sy;
 if(!card){return false;}
 if(OPEN===id){return true;}
 if(OPEN){hardClose();}
 OPEN=id;act();fill(id);
 r=card.getBoundingClientRect();
 bd.style.display='block';ov.style.display='block';ov.className='';setT('none');
 f={left:ov.offsetLeft,top:ov.offsetTop,width:ov.offsetWidth||1,height:ov.offsetHeight||1};
 sx=r.width/f.width;sy=r.height/f.height;
 setT('translate('+(r.left-f.left)+'px,'+(r.top-f.top)+'px) scale('+sx+','+sy+')');
 void ov.offsetWidth;
 ov.className='mv';setT('none');wrap.className='wrap dim';bd.className='on';D.body.style.overflow='hidden';
 setTimeout(function(){if(OPEN===id){ov.className='mv sh';var x=$('ox');if(x){x.focus();}}},200);
 return true;}
function hardClose(){OPEN=null;ov.style.display='none';bd.style.display='none';bd.className='';ov.className='';setT('none');wrap.className='wrap';D.body.style.overflow='';}
function closeSection(){var id=OPEN,card,r,f;
 if(!id){return false;}
 OPEN=null;card=$('c-'+id);
 f={left:ov.offsetLeft,top:ov.offsetTop,width:ov.offsetWidth||1,height:ov.offsetHeight||1};
 ov.className='mv';
 if(card){r=card.getBoundingClientRect();setT('translate('+(r.left-f.left)+'px,'+(r.top-f.top)+'px) scale('+(r.width/f.width)+','+(r.height/f.height)+')');}
 wrap.className='wrap';bd.className='';
 try{if(W.location.hash){if(W.history&&W.history.replaceState){W.history.replaceState(null,'',W.location.pathname+W.location.search);}else{W.location.hash='';}}}catch(e){}
 setTimeout(function(){if(OPEN){return;}hardClose();var c2=$('c-'+id);if(c2){c2.focus();}},420);
 return true;}
W.openSection=openSection;W.closeSection=closeSection;

/* ---------- petit panneau : moins de lignes par carte, « +N » recalculé ---------- */
var SMCAP={taches:5,recurrences:2,missions:1,projets:2,suggestions:1};
function fitSm(){var sm=W.innerHeight<560&&W.innerWidth>=1.25*W.innerHeight,id,card,sum,its,mo,n0,k,hid,j;
 if(/(^| )sm( |$)/.test(D.body.className)!==sm){D.body.className=sm?D.body.className+' sm':D.body.className.replace(/ ?\bsm\b/,'');}
 for(id in SMCAP){if(!SMCAP.hasOwnProperty(id)){continue;}card=$('c-'+id);sum=card&&card.querySelector('.sum');if(!sum){continue;}
  its=sum.querySelectorAll('.it');mo=sum.querySelector('.mo');n0=mo?parseInt(mo.getAttribute('data-n'),10)||0:0;k=SMCAP[id];hid=0;
  for(j=0;j<its.length;j++){if(sm&&j>=k){its[j].style.display='none';hid++;}else{its[j].style.display='';}}
  if(hid>0||(mo&&mo.getAttribute('data-sm'))){
   if(!mo){mo=D.createElement('div');mo.className='mo';mo.setAttribute('data-n','0');mo.setAttribute('data-sm','1');sum.appendChild(mo);}
   if(sm){mo.textContent='+'+(n0+hid);mo.style.display='';}else if(mo.getAttribute('data-sm')){mo.style.display='none';}else{mo.textContent='+'+n0;}}
  else if(mo&&!sm){mo.textContent='+'+n0;}}}
W.addEventListener('resize',fitSm,false);

/* ---------- rafraîchissement sans rechargement ---------- */
function kids(p){var a=[],k=p.children,i;for(i=0;i<k.length;i++){a.push(k[i]);}return a;}
function ids(p){var a=kids(p),o=[],i;for(i=0;i<a.length;i++){o.push(a[i].id);}return o.join(',');}
function patchCols(o,n){var i,a,cur;
 if(ids(o)!==ids(n)){o.innerHTML=n.innerHTML;return;}
 a=kids(n);for(i=0;i<a.length;i++){cur=o.children[i];if(cur.outerHTML!==a[i].outerHTML){o.replaceChild(a[i],cur);}}}
function patch(html){var t=D.createElement('div'),a,i,n,o,key=null,act2=D.activeElement,sy=W.pageYOffset;
 t.innerHTML=html;
 if(act2&&act2.getAttribute&&!inside(act2,ob)){key=act2.getAttribute('data-k');}
 a=kids(t);
 for(i=0;i<a.length;i++){n=a[i];o=n.id?$(n.id):null;if(!o){continue;}
  if(n.id==='cols'){patchCols(o,n);}else if(o.outerHTML!==n.outerHTML){o.parentNode.replaceChild(n,o);}}
 if(key){var e=D.querySelector('[data-k="'+key+'"]');if(!e&&/^t[0-9]/.test(key)){e=D.querySelector('#c-taches .task')||$('c-taches');}
  if(e&&D.activeElement!==e&&!(OPEN&&inside(D.activeElement,ob))){e.focus();}}
 W.scrollTo(0,sy);fitSm();
 if(OPEN){fill(OPEN);}}
function post(url,cb){var x=new XMLHttpRequest();x.open('POST',url,true);x.setRequestHeader('Content-Type','application/x-www-form-urlencoded');
 x.onreadystatechange=function(){if(x.readyState===4){cb();}};x.send('');}
function refresh(){if(busy){return;}busy=true;
 var x=new XMLHttpRequest();x.open('GET',W.location.pathname+'?frag=1'+(W.location.search.indexOf('tv=1')>=0?'&tv=1':(W.location.search.indexOf('tv=0')>=0?'&tv=0':''))+'&_='+now(),true);
 x.onreadystatechange=function(){if(x.readyState!==4){return;}busy=false;
  if(x.status===200){fails=0;lastRef=now();try{patch(x.responseText);}catch(e){}}
  else if(++fails>=3){W.location.reload();}};
 x.send(null);}
W.ldRefresh=refresh;W.ldPatch=patch;

/* ---------- événements ---------- */
D.addEventListener('keydown',function(e){var k=e.keyCode||e.which,ky=e.key,t=e.target;act();
 if(OPEN){if(k===27||k===8||k===4||ky==='Escape'||ky==='GoBack'||ky==='BrowserBack'){e.preventDefault();closeSection();}return;}
 if((k===13||k===32||ky==='Enter')&&isCard(t)){e.preventDefault();openSection(t.getAttribute('data-k'));}},false);
D.addEventListener('touchstart',act,false);D.addEventListener('mousedown',act,false);
D.addEventListener('click',function(e){var t=e.target,c;act();
 if(t===bd){closeSection();return;}
 if(OPEN||interactive(t,null)){return;}
 c=cardOf(t);if(c){openSection(c.getAttribute('data-k'));}},false);
D.addEventListener('submit',function(e){var f=e.target,a;
 if(!f||f.nodeName!=='FORM'||!(inside(f,live)||inside(f,ob))){return;}
 a=f.getAttribute('action')||'';if(a.indexOf('do/task/')!==0){return;}
 e.preventDefault();act();post(a,function(){refresh();});},false);
W.addEventListener('hashchange',function(){var h=W.location.hash;if(h&&h.length>1){openSection(h.substr(1));}else if(OPEN){closeSection();}},false);
setInterval(function(){var t=now();if(OPEN||busy||t-lastAct<10000){return;}if(t-lastRef>=30000){refresh();}},3000);
lastRef=now();fitSm();
if(W.location.hash&&W.location.hash.length>1){openSection(W.location.hash.substr(1));}else if(/(^| )tv( |$)/.test(D.body.className)&&$('c-resume')){$('c-resume').focus();}
W.LD_OK=1;
})();
"""

SCRIPT = ("<script>setTimeout(function(){if(!window.LD_OK){window.location.reload();}},45000);</script>"
          "<script>" + JS + "</script>")
