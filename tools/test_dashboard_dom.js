var JSDOM=require('jsdom').JSDOM, assert=require('assert');
var U='http://127.0.0.1:8199/';
function sleep(ms){return new Promise(function(r){setTimeout(r,ms);});}
(async function(){
 var dom=await JSDOM.fromURL(U,{runScripts:'dangerously',resources:'usable',pretendToBeVisual:true});
 var w=dom.window,d=w.document; await sleep(600);
 assert(w.LD_OK===1,'script démarré');
 assert(typeof w.openSection==='function');
 assert(!d.querySelector('meta[http-equiv=refresh]'),'pas de meta refresh actif');
 // ouverture / fermeture
 assert.strictEqual(w.openSection('xxx'),false);
 assert.strictEqual(w.openSection('sport'),true);
 var ob=d.getElementById('ob'); assert(/Cette semaine/i.test(ob.textContent),'détail sport');
 assert.strictEqual(d.getElementById('wrap').className,'wrap dim');
 var row=ob.querySelector('.row .l'); var cs=w.getComputedStyle(row); console.log('row transform:',cs.textTransform,'| align parent:',w.getComputedStyle(ob).textAlign);
 w.closeSection(); await sleep(500); assert.strictEqual(d.getElementById('ov').style.display,'none'); assert.strictEqual(d.getElementById('wrap').className,'wrap');
 // alias
 assert.strictEqual(w.openSection('Tâches'),true); assert(/Appeler le plombier/.test(d.getElementById('ob').textContent)); w.closeSection(); await sleep(500);
 // clavier : Entrée sur une carte, Échap pour fermer
 var card=d.getElementById('c-sommeil'); card.focus();
 card.dispatchEvent(new w.KeyboardEvent('keydown',{key:'Enter',keyCode:13,bubbles:true}));
 assert(/30 derniers jours/i.test(d.getElementById('ob').textContent),'Entrée ouvre');
 d.dispatchEvent(new w.KeyboardEvent('keydown',{key:'Escape',keyCode:27,bubbles:true})); await sleep(500);
 assert.strictEqual(d.getElementById('ov').style.display,'none','Échap ferme');
 // clic sur une carte ouvre, clic sur un bouton interne n'ouvre pas
 d.getElementById('c-poids').querySelector('.big').dispatchEvent(new w.MouseEvent('click',{bubbles:true}));
 assert(/Dernière pesée/.test(d.getElementById('ob').textContent),'clic ouvre'); 
 d.getElementById('bd').dispatchEvent(new w.MouseEvent('click',{bubbles:true})); await sleep(500);
 assert.strictEqual(d.getElementById('ov').style.display,'none','clic dehors ferme');
 // rafraîchissement : focus et cartes inchangées conservés
 var req=require('http'); function api(m,p,b,cb){var r=req.request({host:'127.0.0.1',port:8199,path:p,method:m,headers:{'Content-Type':'application/json','Content-Length':Buffer.byteLength(b||''),'Authorization':'Bearer '+process.env.TOK}},function(res){var s='';res.on('data',function(x){s+=x;});res.on('end',function(){cb(s);});});r.write(b||'');r.end();}
 var btn=d.querySelector('#c-taches .task'); var key=btn.getAttribute('data-k'); btn.focus();
 var sleepCard=d.getElementById('c-sommeil'); var before=d.querySelectorAll('#c-taches .task').length;
 await new Promise(function(r){api('POST','/api/tasks',JSON.stringify({title:'Nouvelle tâche test'}),function(s){console.log('POST ->',s);r();});});
 w.scrollTo(0,0); w.ldRefresh(); await sleep(700);
 assert.strictEqual(d.querySelectorAll('#c-taches .task').length,before+2,'tâche ajoutée sans rechargement');
 assert.strictEqual(d.getElementById('c-sommeil'),sleepCard,'carte inchangée = même noeud');
 assert.strictEqual(d.activeElement.getAttribute('data-k'),key,'focus conservé');
 // coche par XHR sans rechargement
 var f=d.querySelector('#c-taches form'); var n0=d.querySelectorAll('#c-taches .task').length;
 f.dispatchEvent(new w.Event('submit',{bubbles:true,cancelable:true})); await sleep(900);
 assert.strictEqual(d.querySelectorAll('#c-taches .task').length,n0-2,'tâche cochée');
 // section ouverte : le détail se met à jour
 w.openSection('taches'); var nOv=d.querySelectorAll('#ob .task').length;
 await new Promise(function(r){api('POST','/api/tasks',JSON.stringify({title:'Autre tâche test'}),r);}); w.ldRefresh(); await sleep(700);
 assert.strictEqual(d.querySelectorAll('#ob .task').length,nOv+1,'détail rafraîchi');
 console.log('OK DOM');
 w.close(); process.exit(0);
})().catch(function(e){console.error('ECHEC',e.message);process.exit(1);});
