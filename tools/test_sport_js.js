var fs=require('fs'),vm=require('vm'),assert=require('assert');
var html=fs.readFileSync(process.argv[2],'utf8');
var m=html.match(/<script>([\s\S]*)<\/script>/)[1];
var T=1000000, posts=[], intervals=[], els={};
function El(id){this.id=id;this.innerHTML='';this.className='';this.offsetWidth=1;}
var FakeDate=function(){}; FakeDate.prototype.getTime=function(){return T;};
var ctx={Date:FakeDate,document:{getElementById:function(i){return els[i]||(els[i]=new El(i));},addEventListener:function(){}},
 window:{confirm:function(){return true;}},setInterval:function(f){intervals.push(f);},
 XMLHttpRequest:function(){var x=this;x.open=function(m,u){x.url=u;};x.setRequestHeader=function(){};x.send=function(b){posts.push([x.url,JSON.parse(b)]);x.readyState=4;x.status=200;x.responseText=JSON.stringify({message:'Séance enregistrée : test.',goals:[]});x.onreadystatechange();};},
 JSON:JSON,Math:Math,String:String,parseFloat:parseFloat,isNaN:isNaN,console:console};
ctx.window.AudioContext=undefined;
vm.createContext(ctx);
var data=JSON.parse(html.match(/var DATA=(\{[\s\S]*?\});/)[1]);
// nouvelle séance
vm.runInContext(m,ctx);
function ev(s){return vm.runInContext(s,ctx);}
function tick(ms){T+=ms;intervals[0]();}
var idx=ev('(function(){for(var i=0;i<D.sessions.length;i++){if(D.sessions[i].session==="Jambes")return i;}})()');
ev('A.start('+idx+')');
assert.equal(ev('S.items.length'),7);
assert(/Échauffement/.test(ev('cur().name')));
// échauffement : démarrer, 5 min, auto-fin
ev('A.xStart()'); tick(299000); assert(!ev('S.doneEx[cur().id]')); tick(2000); assert(ev('S.doneEx[cur().id]'),'échauffement fini');
ev('A.next()'); assert.equal(ev('cur().name'),'Goblet squat (haltère)');
// série 1/4 -> repos 90 s
ev('A.setDone()'); assert.equal(ev('S.sets[cur().id]'),1); assert.equal(ev('S.rest.dur'),90);
assert(/REPOS/.test(els.app.innerHTML)); assert(/01:30/.test(els.app.innerHTML),'repos affiché 01:30');
tick(30000); assert(/01:0\d|01:00/.test(els.rclk.innerHTML),els.rclk.innerHTML);
ev('A.restAdd()'); assert.equal(ev('S.rest.dur'),105);
tick(70000); assert(ev("S.rest")!==null); tick(6000); assert.equal(ev('S.rest'),null,'repos terminé'); assert(/Série 2/.test(els.app.innerHTML));
// pause : le chrono global ne bouge plus
var g0=ev('Cv(S.g)'); ev('A.pause()'); tick(60000); assert.equal(ev('Cv(S.g)'),g0); ev('A.resume()'); tick(1000); assert(ev('Cv(S.g)')>g0);
// charge
ev('A.ld(1)'); ev('A.ld(1)'); assert.equal(ev('S.loads[cur().name]'),2);
ev('A.setDone()'); ev('A.restSkip()'); ev('A.setDone()'); ev('A.restSkip()'); ev('A.setDone()'); // 4 séries
assert(ev('S.doneEx[cur().id]'),'4/4 -> exercice terminé');
ev('A.undo()'); assert(!ev('S.doneEx[cur().id]')); assert.equal(ev('S.sets[cur().id]'),3); ev('A.setDone()');
// précédent / suivant
ev('A.prev()'); assert(/Échauffement/.test(ev('cur().name'))); ev('A.next()');
ev('A.next()'); assert.equal(ev('cur().name'),'Fentes bulgares (haltères)');
ev('A.recap()'); assert.equal(ev('S.phase'),'recap'); assert(/Goblet/.test(els.app.innerHTML));
var last=posts[posts.length-1]; assert.equal(last[0],'do/sport/state'); assert.equal(last[1].phase,'recap');
ev('A.back()'); assert.equal(ev('S.phase'),'run'); ev('A.recap()');
ev('A.save()'); var f=posts[posts.length-1]; assert.equal(f[0],'do/sport/finish');
console.log('finish payload',JSON.stringify(f[1]));
assert.deepEqual(f[1].classes,['musculation']); assert.equal(f[1].sets_done,4); assert.equal(f[1].loads['Goblet squat (haltère)'],2);
assert.equal(ev('S.phase'),'done');
// intervalles
ev('A.again()'); var wi=ev('(function(){for(var i=0;i<D.sessions.length;i++){if(/VMA/.test(D.sessions[i].session))return i;}})()');
ev('A.start('+wi+')'); ev('A.next()'); assert(/blocs/.test(ev('cur().name'))); 
ev('A.xStart()'); tick(300); assert(/VITE/.test(els.app.innerHTML)); assert.equal(ev('lastSeg'),0);
tick(30000); assert(/TROT/.test(els.app.innerHTML)); assert.equal(ev('lastSeg'),1);
// bloc 1 : 10 vites + 9 trots + trot long ; jusqu'à la fin du 10e vite :
tick(29700+ 9*60000-30000); // atteint la fin du dernier "vite" du bloc 1
tick(1000); assert(/TROT LONG/.test(els.app.innerHTML),'trot long entre blocs');
var tot=ev('segTotal(segs(cur()))'); assert.equal(tot,1320);
tick(1320000); assert(ev('S.doneEx[cur().id]'),'intervalles terminés');
// footing (course) : classes
ev('A.next()'); ev('A.next()'); ev('A.recap()'); ev('A.save()'); f=posts[posts.length-1];
assert.deepEqual(f[1].classes,['course']); console.log('course payload',JSON.stringify(f[1]));
// rechargement : état restauré
console.log('OK JS');
