// Click through the 3D page the way a person would, at desktop and phone size, and keep pictures of it.
//
//   node test_page.mjs PAGE.html PICTURES_FOLDER
//
// Run it from a folder where playwright-core is installed (npm i playwright-core). It uses the Chrome or Edge on this computer,
// or the browser in $BROWSER_PATH. Extra flags go in $BROWSER_FLAGS, separated by spaces. The page is only read.
import {createRequire} from 'module'; import {pathToFileURL} from 'url'; import fs from 'fs'; import path from 'path';
const {chromium}=createRequire(path.resolve('x.js'))('playwright-core');
const [page,out]=process.argv.slice(2).map(x=>path.resolve(x)), url=pathToFileURL(page).href; fs.mkdirSync(out,{recursive:true});
const o={headless:true,args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist',...(process.env.BROWSER_FLAGS||'').split(' ').filter(Boolean)]};
let br; for(const x of process.env.BROWSER_PATH?[{executablePath:process.env.BROWSER_PATH}]:[{channel:'chrome'},{channel:'msedge'},{}])try{br=await chromium.launch({...o,...x});break}catch(e){br=null;var why=e.message}
if(!br){console.log('No browser could be started: '+String(why).slice(0,300));process.exit(2)}
let bad=0; const ok=(what,right,more='')=>{bad+=!right;console.log(`${right?'ok  ':'FAIL'} ${what} ${right?'':more}`)};
const data=JSON.parse(fs.readFileSync(page,'utf8').match(/id="data">(.*?)<\/script>/s)[1]), open=data.items.filter(x=>!x.d&&x.st!=='retired');
async function visit(name,opt,more=''){ const c=await br.newContext({reducedMotion:'reduce',...opt}),p=await c.newPage(); p.errs=[]; p.name=name;
  p.on('console',m=>{if(['error','warning'].includes(m.type())&&!/GPU stall|GL Driver|swiftshader/i.test(m.text()))p.errs.push(m.text().slice(0,300))}); p.on('pageerror',e=>p.errs.push(e.message)); p.on('request',r=>{if(!/^(file|data|blob):/.test(r.url()))p.errs.push('asked for '+r.url())});
  await p.goto(url+more); await p.waitForFunction(()=>window.__scene||document.body.classList.contains('flat'),null,{timeout:60000}); return p }
const rest=async p=>{await p.waitForFunction(()=>!window.__scene?.busy(),null,{timeout:60000});await p.waitForTimeout(1200)}, shot=(p,n)=>p.screenshot({path:path.join(out,n+'.png')}), at=p=>p.evaluate(()=>[window.__st.p,window.__st.i]);
// a spot on a project's sphere that no ball covers
const sphere=(p,touch,x0,y0,y1)=>p.evaluate(([n,touch,x0,y0,y1])=>{for(let j=0;j<n;j++){const q=window.__scene.projectP(j);for(const k of [0,.3,.5,.7,.85])for(let a=0;a<6.3;a+=.5){const r=window.__scene.radius(j)*q.s*k,x=q.x+r*Math.cos(a),y=q.y+r*Math.sin(a);if(x<x0+5||y<y0||y>y1||x>innerWidth-5||document.elementFromPoint(x,y)?.id!=='gl')continue;const h=window.__scene.pick(x,y,touch);if(h.p===j&&h.i<0)return [j,{x,y}]}}return null},[data.projects.length,touch,x0,y0,y1]);
const wide=p=>p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth);
const run={
 async desktop(){ const p=await visit('desktop',{viewport:{width:1360,height:820},colorScheme:'light'}); await rest(p); await shot(p,'desktop-map');
  await p.click('[data-m=all]'); await rest(p); await shot(p,'desktop-all'); ok('desktop: names stand on the map',(await p.evaluate(()=>window.__scene.labels().length))>Math.min(6,data.projects.length)-1);
  const k=data.projects.findIndex((x,k)=>data.items.filter(i=>i.p===k).length>1&&open.some(i=>i.p===k)&&!x.hid), many=k>=0?k:0;
  let hit=await sphere(p,false,0,0,1e9);
  if(hit){await p.mouse.click(hit[1].x,hit[1].y);await rest(p);ok('desktop: a click on a sphere opens its project',(await at(p))[0]===hit[0],JSON.stringify(await at(p)));await p.keyboard.press('Escape');await rest(p)} else console.log('skip desktop: no sphere has a free spot to click');
  await p.evaluate(h=>{location.hash=h},'#p-'+(many+1)); await rest(p); await shot(p,'desktop-project'); ok('desktop: a project opens by its address',(await at(p))[0]===many);
  if(k>=0){ const i=data.items.findIndex(x=>x.p===k&&open.includes(x)),q=await p.evaluate(i=>window.__scene.project(i),i); await p.mouse.click(q.x,q.y); await rest(p); const a=await at(p); ok('desktop: a click on a ball opens the item',a[1]!=null&&data.items[a[1]].p===k,JSON.stringify(a)); await shot(p,'desktop-item');
   const t=await p.textContent('#ptext'); ok('desktop: the prompt names the item',t.includes(data.items[a[1]].n)); const n=await p.locator('#pbody a.btn').count(); ok('desktop: links open on their site',await p.evaluate(()=>[...document.querySelectorAll('#pbody a')].every(a=>a.href.startsWith('https://')&&a.target==='_blank')),n+' links') }
  await p.click('#bhome'); await rest(p); ok('desktop: back on the whole map',(await at(p))[0]==null);
  const seen=await p.textContent('#big'); await p.fill('#day',String(Math.round(data.end/2))); await p.waitForTimeout(900); await shot(p,'desktop-halfway'); ok('desktop: the timeline changes the count',(await p.textContent('#big'))!==seen); await p.click('#bhome'); await rest(p);
  await p.click('#blist'); await p.fill('#q',data.items[0].n); await p.waitForTimeout(400); ok('desktop: the list finds an item',(await p.locator('#ls .row').count())>0); await shot(p,'desktop-list'); await p.click('#shut'); await p.click('#bhelp'); await shot(p,'desktop-help'); ok('desktop: no errors, nothing asked from the network',!p.errs.length,p.errs.join(' | ')) },
 async phone(){ const p=await visit('phone',{viewport:{width:390,height:780},deviceScaleFactor:2,hasTouch:true,isMobile:true,colorScheme:'light'}); await rest(p); await shot(p,'phone-map'); ok('phone: nothing runs over the edge',await wide(p));
  let hit=await sphere(p,true,0,200,560);
  if(hit){await p.touchscreen.tap(hit[1].x,hit[1].y);await rest(p);ok('phone: a tap opens a project',(await at(p))[0]===hit[0],JSON.stringify(await at(p)));await shot(p,'phone-project')} else console.log('skip phone: no sphere has a free spot to tap');
  const i=data.items.findIndex(x=>open.includes(x)&&x.nx); if(i>=0){await p.evaluate(h=>{location.hash=h},'#t-'+data.items[i].id);await rest(p);await shot(p,'phone-item');ok('phone: the next step is on the screen',(await p.textContent('#pbody')).includes(data.items[i].nx))}
  if((await at(p))[0]!=null){await p.click('#back');await rest(p)} ok('phone: no errors',!p.errs.length,p.errs.join(' | ')) },
 async dark(){ const p=await visit('dark',{viewport:{width:1360,height:820},colorScheme:'dark'}); await rest(p); await shot(p,'dark-map'); ok('dark: no errors',!p.errs.length,p.errs.join(' | ')) },
 async opening(){ const p=await visit('opening',{viewport:{width:1000,height:700},reducedMotion:'no-preference'}); await p.waitForTimeout(2500); await shot(p,'opening'); await p.waitForFunction(()=>window.__st.t>=Number(document.getElementById('day').max)&&!window.__scene.busy(),null,{timeout:90000}); ok('opening: the year plays and ends at the cut-off day',!p.errs.length,p.errs.join(' | ')) },
 async list(){ const c=await br.newContext({viewport:{width:390,height:780}}),p=await c.newPage(); await p.addInitScript(()=>{HTMLCanvasElement.prototype.getContext=new Proxy(HTMLCanvasElement.prototype.getContext,{apply:(f,t,a)=>/webgl/.test(a[0])?null:Reflect.apply(f,t,a)})}); await p.goto(url); await p.waitForFunction(()=>document.body.classList.contains('flat'),null,{timeout:30000}); await p.click('.row'); await p.waitForTimeout(400); await shot(p,'without-3d'); ok('without WebGL: the same items as a list',(await p.locator('#ls .row').count())>0&&await p.isVisible('#pbody h2')) }};
await Promise.all(Object.entries(run).map(([n,f])=>f().catch(e=>ok(n,false,e.message.slice(0,400))))); await br.close(); console.log(`pictures in ${out}`); process.exit(bad?1:0);
