var JSDOM=require('jsdom').JSDOM,assert=require('assert');
(async function(){
 var dom=await JSDOM.fromURL('http://127.0.0.1:8199/',{runScripts:'dangerously',resources:'usable',pretendToBeVisual:true});
 var w=dom.window,d=w.document; await new Promise(function(r){setTimeout(r,500);});
 var ids=['resume','sport','nutrition','sommeil','poids','serie','objectifs','taches','recurrences','missions','projets','suggestions'],i;
 for(i=0;i<ids.length;i++){assert(d.getElementById('c-'+ids[i]),'carte '+ids[i]+' présente'); assert.strictEqual(w.openSection(ids[i]),true,'openSection('+ids[i]+')'); assert(d.getElementById('ob').textContent.length>20,'contenu '+ids[i]); w.closeSection(); await new Promise(function(r){setTimeout(r,450);});}
 w.openSection('missions'); assert(/Aucune mission pour l'instant/.test(d.getElementById('ob').textContent)&&/Dis à Jarvis/.test(d.getElementById('ob').textContent),'état vide missions');
 assert.strictEqual(w.openSection('nimporte'),false,'id inconnu = faux');
 console.log('OK 12 sections, id inconnu = false'); process.exit(0);
})().catch(function(e){console.error('ECHEC',e.message);process.exit(1);});
