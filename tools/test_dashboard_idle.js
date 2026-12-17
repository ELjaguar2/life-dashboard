var JSDOM=require('jsdom').JSDOM,assert=require('assert');
function sleep(ms){return new Promise(function(r){setTimeout(r,ms);});}
(async function(){
 // ancre #taches ouverte au chargement
 var d0=await JSDOM.fromURL('http://127.0.0.1:8199/#taches',{runScripts:'dangerously',resources:'usable',pretendToBeVisual:true});
 await sleep(500); assert(/Appeler le plombier/.test(d0.window.document.getElementById('ob').textContent),'#taches ouvre au chargement');
 // hashchange
 d0.window.location.hash='#sommeil'; await sleep(400); assert(/30 derniers jours/i.test(d0.window.document.getElementById('ob').textContent),'hashchange ouvre');
 d0.window.close();
 var dom=await JSDOM.fromURL('http://127.0.0.1:8199/',{runScripts:'dangerously',resources:'usable',pretendToBeVisual:true});
 var w=dom.window,d=w.document; await sleep(500);
 var cnt=0,op=w.XMLHttpRequest.prototype.open; w.XMLHttpRequest.prototype.open=function(m,u){if(String(u).indexOf('frag=1')>=0){cnt++;}return op.apply(this,arguments);};
 var real=w.Date,off=0; function F(){var a=arguments; if(a.length){return new (Function.prototype.bind.apply(real,[null].concat([].slice.call(a))))();} return new real(real.now()+off);} F.now=function(){return real.now()+off;}; F.prototype=real.prototype; w.Date=F;
 off=31000; d.dispatchEvent(new w.KeyboardEvent('keydown',{key:'ArrowDown',keyCode:40,bubbles:true}));      // touche juste avant
 await sleep(3500); assert.strictEqual(cnt,0,'pas de mise à jour juste après une touche');
 off=45000; await sleep(3500); assert.strictEqual(cnt,1,'mise à jour quand inactif depuis > 10 s et > 30 s');
 await sleep(500); cnt=0; w.openSection('poids'); off=200000; await sleep(3500); assert.strictEqual(cnt,0,'pas de mise à jour tant qu\'une section est ouverte');
 w.closeSection(); await sleep(500); off=300000; await sleep(3500); assert(cnt>=1,'reprend après fermeture');
 console.log('OK IDLE'); process.exit(0);
})().catch(function(e){console.error('ECHEC',e.message);process.exit(1);});
