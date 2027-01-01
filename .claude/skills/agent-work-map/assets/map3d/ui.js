// Words, panels, list and timeline. The 3D part is createScene(); without WebGL the same data shows as a list.
(async()=>{
const $=id=>document.getElementById(id), esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const S=JSON.parse($('data').textContent), P=S.projects, I=S.items, END=S.end, OLD=60, nf=n=>Number(n).toLocaleString('en-US'), pl=(n,w)=>`${nf(n)} ${w}${n===1?'':'s'}`;
const at=d=>{const [y,m,x]=S.since.split('-').map(Number);return new Date(y,m-1,x+Math.round(d))}, twoYears=at(0).getFullYear()!==at(END).getFullYear();
P.forEach((p,k)=>{p.k=k;p.items=[];p.full=p.n+(p.o?`${S.lang==='zh'?'（':' ('}${p.o}${S.lang==='zh'?'）':')'}`:'')}); I.forEach((x,k)=>{x.k=k;x.d=!!x.d;P[x.p].items.push(x)});

const ZH={comma:'，',stop:'。',list:'、',done:'完成',subs:'派出的子代理',home:'全圖',now:'現在',back:'拉到底回到現在',loading:'載入中',
  day:d=>{const t=at(d);return `${twoYears?t.getFullYear()+' 年 ':''}${t.getMonth()+1} 月 ${t.getDate()} 日`},
  ago:l=>{const d=END-l;return d<=0?'截止當天':d<45?`${d} 天前`:`${Math.round(d/30.4)} 個月前`},
  st:{unmerged:'還沒合併',wip:'做到一半',blocked:'卡住了',unknown:'看不出狀態',ongoing:'持續進行',retired:'已換掉'}, left:{1:'差一步',2:'再幾步就好',3:'還有一大段'},
  count:(n,k)=>`${nf(n)} 個 ${k==='sessions'?'session':'commit'}`, runs:n=>`${nf(n)} 次`, items:n=>`${nf(n)} 件`, openOf:(a,b)=>`${a} 件還沒收尾，共 ${b} 件`,
  work:x=>x.c?`${nf(x.c)} 筆 commit`:x.s?`${nf(x.s)} 個 session`:'沒有 commit',
  modes:{all:['全部',n=>`${nf(n)} 件工作`],todo:['還沒收尾',n=>`${nf(n)} 件還沒收尾`],near:['快好了',n=>`${nf(n)} 件快好了`],blocked:['卡住了',n=>`${nf(n)} 件卡住了`],old:['放很久',n=>`${nf(n)} 件放超過兩個月`],retired:['已換掉',n=>`${nf(n)} 件已經換掉`]},
  head:(a,b)=>[`${nf(a)} 件工作，`,`${nf(b)} 件完成`], play:(a,b)=>[`完成 ${nf(b)} 件，`,`進行中 ${nf(a)} 件`],
  repo:h=>`開 ${h} 專案`, repoShort:h=>`${h} 專案`, openIn:(h,l)=>`在 ${h} 開${l}`, replaced:r=>`換成${r}`, gone:'不再繼續', raw:'還沒重看過這一件',
  bar:(a,d,t,r)=>`${a} 件工作，${d} 件完成，${t} 件還沒收尾，${r} 件已換掉`, factDone:'件完成', factOpen:'件還沒收尾', factGone:'件已換掉', factC:'個 commit', factPr:'個合併的 PR', factSub:'次子代理', factS:'個 session', span:(a,b)=>`${a}到 ${b}`,
  hOpen:'還沒收尾', hNone:'這個專案沒有要收尾的事', hGone:n=>`已換掉 ${n} 件`, hDone:n=>`完成 ${n} 件`,
  why:'完成的依據', next:'下一步', doc:'專案自己的文件、PR 或 issue 這樣寫', inferred:'文件沒寫，這是讀完進度後的推測', block:'卡在哪', far:'做到哪', became:'換成什麼', stale:'這次打不開這個專案，狀態是統計時的。', last:'最後動工', lastNote:x=>`${T.ago(x.l)}，總共 ${T.work(x)}，從 ${T.day(x.f)}開始`,
  copy:'複製「接著做」的指令', see:'看指令內容', prev:'上一件', nextItem:'下一件', copied:'複製好了，貼給你的 coding agent', select:'這裡不能自動複製，文字已經選好', long:'放很久', hidden:'這個專案的內容不公開',
  startOld:'放著的裡面，花過最多力氣的', startBlocked:'解開後最快能收的', start:'最快能收尾的',
  nohit:'找不到符合的工作，換個字試試。', other:m=>`「${m}」裡沒有，下面是全部工作裡找到的。`, find:'找專案或工作', close:'關閉', help:'說明', listT:'清單', lines:'連線', reset:'回正', chips:'看哪一種', grab:'展開或收合', playA:'從頭播放到現在', pause:'暫停', which:'看到哪一天', flat:n=>`${n} 件還沒收尾`, no3d:'這台裝置開不了 3D，先用清單看',
  canvas:'3D 全景：每顆玻璃球是一個專案，裡面的小球是一件一件的工作。用清單可以看到同樣的內容。',
  prompt:(x,p)=>[`接著做「${p.full}」的「${x.n}」。`,'',...(p.u?[`專案：${p.u}`]:[]),...(x.br?[`分支：${x.br}`]:[]),...(x.far?[`目前進度（${S.checked} 查的）：${x.far}`]:[]),...(x.bl?[`卡住的地方：${x.bl}`]:[]),...(x.nx?[`下一步${x.ns==='doc'?'':'（推測的，請先確認）'}：${x.nx}`]:[]),
    ...(x.rf?.length?['先讀：',...x.rf.map(f=>'- '+f)]:[]),...(x.L?.length?['相關連結：',...x.L.map(l=>`- ${l[0]} ${l[1]}`)]:[]),'','先看最新的 commit 和 PR，確認上面的進度還對不對，再用幾句話告訴我你打算怎麼做。合併、發佈、刪除，或寄東西給別人之前，先問我。'].join('\n'),
  helpHTML:(c,n)=>`<h3>怎麼操作</h3><ul><li>滑鼠拖曳或單指滑動，轉動整張圖。</li><li>滾輪或雙指，拉近拉遠。右鍵拖曳或雙指平移，移動位置。</li><li>點玻璃球飛進專案，再點裡面的小球看單一件工作。</li><li>Esc 或左上角的按鈕退回上一層。看單一件時，左右鍵換下一件。</li><li>下方的時間軸可以拖，也可以按播放，看這段時間怎麼長出來。</li></ul>
  <h3>看圖的方法</h3><ul><li><i class="dot d"></i>完成</li><li><i class="dot"></i>還沒收尾</li><li><i class="dot b"></i>有深色腰帶的是卡住了，要等外面的事</li><li><i class="dot u"></i>看不出狀態，要你說一聲</li><li><i class="dot r"></i>已換掉，不算待辦</li></ul>
  <p>球越大，${S.size==='sessions'?'session':'commit'} 越多。越靠近你的專案越新，越往裡面越久沒動。飛進專案後，離完成越近的越靠中間。</p>
  <p>綠線是模型${S.size==='sessions'?'參與':'寫進'}各專案的 ${S.size==='sessions'?'session':'commit'}${S.subagents?'，紅線是派出去的子代理':''}${S.ties.length?'，深色線是同一個 session 做了兩個專案':''}${S.mentions.length?'，灰線是專案互相提到':''}。${S.sessions?`背景的小點是 ${nf(S.sessions)} 個 session。`:''}</p>
  <h3>數字怎麼來</h3><p>${esc(S.asof)}，${nf(P.length)} 個專案、${nf(I.length)} 件工作，完成 ${nf(n.done)} 件。另外 ${nf(I.length-n.done)} 件的狀態是 ${esc(S.checked)} 查的：</p>
  <ul><li>${n.open} 件還沒收尾：卡住 ${c('blocked')}、還沒合併 ${c('unmerged')}、做到一半 ${c('wip')}、看不出狀態 ${c('unknown')}、持續進行 ${c('ongoing')}</li><li>${c('retired')} 件已經換掉或收掉</li></ul>
  <p>「快好了」是剩一步或幾步的，「放很久」是超過 ${OLD} 天沒有新的 commit，持續進行的不算。剩幾步是讀完進度後的判斷。時間軸把最後一筆 commit 那天當成完成日。</p>${n.stale?`<p>有 ${n.stale} 件的專案這次打不開，用的是統計時的狀態。</p>`:''}${S.note?`<p>${esc(S.note)}</p>`:''}<p>私有專案的連結要登入才看得到。這個檔案裡有專案名稱、進度和連結，分享前先看過。</p>`};

const EN={comma:', ',stop:'. ',list:', ',done:'done',subs:'Subagents sent',home:'Whole map',now:'now',back:'drag to the end to return',loading:'Loading',
  day:d=>at(d).toLocaleDateString('en-US',{month:'short',day:'numeric',...(twoYears?{year:'numeric'}:{})}),
  ago:l=>{const d=END-l;return d<=0?'on the cut-off day':d<45?`${pl(d,'day')} ago`:`${pl(Math.round(d/30.4),'month')} ago`},
  st:{unmerged:'Not merged',wip:'In progress',blocked:'Blocked',unknown:'State unclear',ongoing:'Ongoing',retired:'Replaced'}, left:{1:'one step left',2:'a few steps left',3:'a long way to go'},
  count:(n,k)=>pl(n,k==='sessions'?'session':'commit'), runs:n=>pl(n,'run'), items:n=>pl(n,'item'), openOf:(a,b)=>`${a} open of ${b}`,
  work:x=>x.c?pl(x.c,'commit'):x.s?pl(x.s,'session'):'no commits',
  modes:{all:['All',n=>pl(n,'item')],todo:['Open',n=>`${nf(n)} still open`],near:['Almost done',n=>`${nf(n)} almost done`],blocked:['Blocked',n=>`${nf(n)} blocked`],old:['Untouched',n=>`${nf(n)} untouched for two months`],retired:['Replaced',n=>`${nf(n)} replaced`]},
  head:(a,b)=>[`${pl(a,'item')}, `,`${nf(b)} done`], play:(a,b)=>[`${nf(b)} done, `,`${nf(a)} in progress`],
  repo:h=>`Open on ${h}`, repoShort:h=>`Open on ${h}`, openIn:(h,l)=>`Open ${l} on ${h}`, replaced:r=>`Replaced by ${r}`, gone:'Dropped', raw:'Not read again yet',
  bar:(a,d,t,r)=>`${a} items, ${d} done, ${t} open, ${r} replaced`, factDone:'done', factOpen:'open', factGone:'replaced', factC:'commits', factPr:'merged PRs', factSub:'subagent runs', factS:'sessions', span:(a,b)=>`${a} to ${b}`,
  hOpen:'Still open', hNone:'Nothing is open in this project', hGone:n=>`${n} replaced`, hDone:n=>`${n} done`,
  why:'What shows it is done', next:'Next step', doc:'Stated in the project’s own files, PR or issue', inferred:'Not written down anywhere; inferred from the state of the work', block:'What stops it', far:'How far it got', became:'Replaced by', stale:'This project could not be opened again. The state is from the count.', last:'Last worked on', lastNote:x=>`${T.ago(x.l)}, ${T.work(x)} since ${T.day(x.f)}`,
  copy:'Copy a “continue this” prompt', see:'See the prompt', prev:'Previous', nextItem:'Next', copied:'Copied. Paste it to your coding agent', select:'Copying is blocked here. The text is selected', long:'Untouched', hidden:'The contents of this project are private',
  startOld:'Untouched, with the most work in them', startBlocked:'Quickest once unblocked', start:'Quickest to finish',
  nohit:'Nothing matches. Try another word.', other:m=>`Nothing under “${m}”. These are from all items.`, find:'Find a project or item', close:'Close', help:'Help', listT:'List', lines:'Lines', reset:'Reset', chips:'What to show', grab:'Expand or collapse', playA:'Play from the start to now', pause:'Pause', which:'Up to which day', flat:n=>`${n} still open`, no3d:'This device can’t show 3D, so here is the list',
  canvas:'3D map: each glass sphere is a project and the small balls in it are pieces of work. The list shows the same.',
  prompt:(x,p)=>[`Continue “${x.n}” in ${p.full}.`,'',...(p.u?[`Repository: ${p.u}`]:[]),...(x.br?[`Branch: ${x.br}`]:[]),...(x.far?[`State (checked ${S.checked}): ${x.far}`]:[]),...(x.bl?[`Blocked by: ${x.bl}`]:[]),...(x.nx?[`Next step${x.ns==='doc'?'':' (inferred, please confirm first)'}: ${x.nx}`]:[]),
    ...(x.rf?.length?['Read first:',...x.rf.map(f=>'- '+f)]:[]),...(x.L?.length?['Links:',...x.L.map(l=>`- ${l[0]} ${l[1]}`)]:[]),'','Look at the latest commits and pull requests first and check that this state still holds. Then tell me in a few sentences what you plan to do. Ask me before you merge, release, delete or send anything to anyone.'].join('\n'),
  helpHTML:(c,n)=>`<h3>Moving around</h3><ul><li>Drag with the mouse or one finger to turn the map.</li><li>Wheel or two fingers to zoom. Right-drag or two fingers to move.</li><li>Click a glass sphere to fly into the project, then a ball inside it for one piece of work.</li><li>Esc or the button at the top left goes back. Arrow keys step through the items.</li><li>Drag the timeline or press play to watch the work grow.</li></ul>
  <h3>Reading the map</h3><ul><li><i class="dot d"></i>Done</li><li><i class="dot"></i>Still open</li><li><i class="dot b"></i>A dark belt means blocked: it waits for something outside</li><li><i class="dot u"></i>State unclear, you have to say</li><li><i class="dot r"></i>Replaced, no longer a to-do</li></ul>
  <p>Bigger balls have more ${S.size}. Projects nearer to you are more recent. Inside a project, the closer to done, the closer to the middle.</p>
  <p>Green lines are ${S.size} by model per project${S.subagents?', red lines are subagents sent':''}${S.ties.length?', dark lines are sessions that worked in two projects':''}${S.mentions.length?', grey lines are projects that mention each other':''}.${S.sessions?` The small dots are ${nf(S.sessions)} sessions.`:''}</p>
  <h3>Where the numbers come from</h3><p>${esc(S.asof)}: ${pl(P.length,'project')}, ${pl(I.length,'item')}, ${nf(n.done)} done. The state of the other ${nf(I.length-n.done)} was checked on ${esc(S.checked)}:</p>
  <ul><li>${n.open} open: ${c('blocked')} blocked, ${c('unmerged')} not merged, ${c('wip')} in progress, ${c('unknown')} unclear, ${c('ongoing')} ongoing</li><li>${c('retired')} replaced or dropped</li></ul>
  <p>“Almost done” has one or a few steps left, “Untouched” had no commit for more than ${OLD} days, ongoing work aside. The steps left are a judgment. The timeline takes the day of the last commit as the day it was done.</p>${n.stale?`<p>${n.stale} items are in projects that could not be opened again; their state is from the count.</p>`:''}${S.note?`<p>${esc(S.note)}</p>`:''}<p>Links to private repositories need you to be signed in. This file holds project names, states and links, so look through it before you share it.</p>`};
const T=S.lang==='zh'?ZH:EN;

let scene=null; const st={mode:'all',p:null,i:null,t:END,lines:true}; const still=/[?&]still\b/.test(location.search), reduce=still||matchMedia('(prefers-reduced-motion:reduce)').matches;
const todo=x=>!x.d&&x.st!=='retired';
const F={all:()=>true,todo,near:x=>todo(x)&&x.lf<=2,blocked:x=>x.st==='blocked',old:x=>todo(x)&&x.st!=='ongoing'&&END-x.l>OLD,retired:x=>x.st==='retired'}, DOT={todo:'',near:'',blocked:'b',old:'',retired:'r'};
const M=Object.fromEntries(Object.keys(F).map(k=>[k,{n:T.modes[k][0],h:T.modes[k][1],f:F[k],dot:DOT[k]}]));
const rank=x=>(x.lf??4)*10+(x.st==='blocked'?3:0)-Math.min(9,x.c/12);
const color=x=>x.d?'d':x.st==='retired'?'r':x.st==='blocked'?'b':x.st==='unknown'?'u':'';
const say=t=>{const e=$('said');e.textContent=t;e.classList.add('on');clearTimeout(say.t);say.t=setTimeout(()=>e.classList.remove('on'),2400)};

const OUT='<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M8 4H4v12h12v-4M11 3h6v6M17 3l-8 8"/></svg>';
const link=(l,main)=>`<a class="btn${main?' main':''}" href="${esc(l[1])}" target="_blank" rel="noopener">${OUT}${esc(l[0])}</a>`;
const repoLink=(p,main)=>p.u?link([T.repo(p.h),p.u],main):'';
function line(x){ if(x.d)return `${T.work(x)}${T.comma}${T.day(x.l)}`; if(x.st==='retired')return x.rb?T.replaced(x.rb):T.gone; if(x.raw)return T.raw; return `${T.st[x.st]}${x.lf?T.comma+T.left[x.lf]:''}${x.nx?T.stop+x.nx:''}`}
const row=x=>`<li><button class="row" type="button" data-i="${x.k}"><i class="dot ${color(x)}"></i><b>${esc(x.n)}</b><span>${esc(line(x))}</span></button>${x.L?.[0]?`<a class="ext" href="${esc(x.L[0][1])}" target="_blank" rel="noopener" aria-label="${esc(T.openIn(P[x.p].h,x.L[0][0]))}" title="${esc(x.L[0][0])}">${OUT}</a>`:''}</li>`;
const rows=a=>`<ul class="rows">${a.map(row).join('')}</ul>`;

function projPanel(p){ const a=p.items,t=a.filter(todo).sort((x,y)=>rank(x)-rank(y)),r=a.filter(x=>x.st==='retired'),d=a.filter(x=>x.d).sort((x,y)=>y.l-x.l), f=(n,w)=>n?`<span><b>${nf(n)}</b> ${w}</span>`:'';
  return `<h2>${esc(p.full)}</h2>${p.hid?`<p class="sub">${T.hidden}</p>`:p.d?`<p class="sub">${esc(p.d)}</p>`:''}
  <div class="bar" role="img" aria-label="${T.bar(a.length,d.length,t.length,r.length)}"><i style="flex:${d.length}"></i>${t.length?`<i style="flex:${t.length}"></i>`:''}${r.length?`<i style="flex:${r.length};background:var(--grey)"></i>`:''}</div>
  <p class="facts"><span><b>${d.length}</b> ${T.factDone}</span><span><b>${t.length}</b> ${T.factOpen}</span>${f(r.length,T.factGone)}</p>
  ${p.u?`<div class="acts">${repoLink(p,true)}</div>`:''}
  <p class="facts">${f(p.c,T.factC)}${f(p.pr,T.factPr)}${f(p.s,T.factS)}${f(p.sub,T.factSub)}<span>${T.span(T.day(p.f),T.day(p.l))}</span></p>
  ${t.length?`<h3>${T.hOpen}</h3>${rows(t)}`:`<h3>${T.hNone}</h3>`}
  ${r.length?`<details><summary>${T.hGone(r.length)}</summary>${rows(r)}</details>`:''}
  ${d.length?`<details${t.length?'':' open'}><summary>${T.hDone(d.length)}</summary>${rows(d)}</details>`:''}`}
function seq(x){ const p=P[x.p]; if(todo(x))return p.items.filter(todo).sort((a,b)=>rank(a)-rank(b)); if(x.st==='retired')return p.items.filter(y=>y.st==='retired'); return p.items.filter(y=>y.d).sort((a,b)=>b.l-a.l)}
function itemPanel(x){ const p=P[x.p],q=seq(x),j=q.indexOf(x),O=todo(x),t=(k,v,s)=>v?`<dt>${k}</dt><dd${k===T.next?' class="nx"':''}>${esc(v)}</dd>${s?`<dd><small>${s}</small></dd>`:''}`:'';
  const pills=x.d?`<span class="pill"><i class="dot d"></i>${T.done}</span>`:`<span class="pill ${O?'o':''}"><i class="dot ${color(x)}"></i>${T.st[x.st]}</span>${x.lf&&O?`<span class="pill">${T.left[x.lf]}</span>`:''}${F.old(x)?`<span class="pill">${T.long}</span>`:''}`;
  const f=x.d?t(T.why,x.ev):(O?t(T.next,x.nx,x.ns==='doc'?T.doc:T.inferred):'')+t(T.block,x.bl)+t(T.far,x.raw?T.raw:x.far)+t(T.became,x.rb)+(x.old?`<dd><small>${T.stale}</small></dd>`:'');
  return `<button class="up" type="button" data-p="${x.p}">${esc(p.full)}</button><h2>${esc(x.n)}</h2><div class="pills">${pills}</div>
  <div class="acts">${(x.L||[]).map((l,i)=>link(l,i===0)).join('')}${repoLink(p,!(x.L||[]).length)}</div>
  ${O&&!p.hid?`<div class="acts"><button class="btn" type="button" id="copy"><svg viewBox="0 0 20 20" aria-hidden="true"><path d="M7 7h9v10H7zM4 13V3h9"/></svg>${T.copy}</button></div>`:''}
  <dl>${f}<dt>${T.last}</dt><dd>${T.day(x.l)}<small>${esc(T.lastNote(x))}</small></dd></dl>
  ${O&&!p.hid?`<details><summary>${T.see}</summary><pre id="ptext">${esc(T.prompt(x,p))}</pre></details>`:''}
  ${q.length>1?`<div class="step"><button class="btn" type="button" data-i="${q[(j-1+q.length)%q.length].k}">${T.prev}</button><button class="btn" type="button" data-i="${q[(j+1)%q.length].k}">${T.nextItem}</button></div>`:''}`}

const used=Object.keys(M).filter(k=>k==='all'||I.some(M[k].f));
function chips(el){ el.innerHTML=used.map(k=>`<button class="chip" type="button" data-m="${k}" aria-pressed="${st.mode===k}">${M[k].dot!=null?`<i class="dot ${M[k].dot}"></i>`:''}${M[k].n} <b>${nf(I.filter(M[k].f).length)}</b></button>`).join('')}
function head(){ const two=a=>`<span>${a[0]}</span>${S.lang==='zh'?'':' '}<span>${a[1]}</span>`; if(st.t<END){let a=0,b=0;for(const x of I)if(x.f<=st.t){x.l>st.t?a++:x.d?b++:x.st!=='retired'&&a++} $('big').innerHTML=two(T.play(a,b))}
  else $('big').innerHTML=st.mode==='all'?two(T.head(I.length,I.filter(x=>x.d).length)):M[st.mode].h(I.filter(M[st.mode].f).length);
  $('date').innerHTML=`${T.day(st.t)}<small>${st.t<END?T.back:T.now}</small>`}
function start(){ const e=$('start'),m=st.mode,show=st.p==null&&st.t>=END&&m!=='all'&&m!=='retired'; e.hidden=!show; if(!show||start.k===m)return; start.k=m;
  const a=I.filter(M[m].f).filter(x=>m==='blocked'||x.st!=='unknown'&&x.st!=='ongoing'&&(m==='old'||x.st!=='blocked')).sort(m==='old'?(x,y)=>y.c-x.c:(x,y)=>rank(x)-rank(y)).slice(0,5); e.hidden=!a.length;
  e.innerHTML=`<h2>${m==='old'?T.startOld:m==='blocked'?T.startBlocked:T.start}</h2>`+a.map(x=>`<button type="button" class="srow" data-i="${x.k}"><i class="dot ${color(x)}"></i><b>${esc(x.n)}</b><span>${esc(P[x.p].full+T.comma+(m==='old'?T.work(x)+T.comma+T.ago(x.l):T.left[x.lf]||T.st[x.st]))}</span></button>`).join('') }
let last=''; const hash=h=>{try{history.replaceState(null,'',h)}catch{}};
function render(push=true){ const deep=st.p!=null,b=document.body,key=st.p+'|'+st.i;
  $('panel').hidden=!deep; b.classList.toggle('open',deep); b.classList.toggle('deep',deep);
  if(key!==last){ if(deep){$('pbody').innerHTML=st.i!=null?itemPanel(I[st.i]):projPanel(P[st.p]);$('pbody').scrollTop=0} else $('panel').classList.remove('tall'); last=key;
    if(push){const h=st.i!=null?`#t-${I[st.i].id}`:deep?`#p-${st.p+1}`:'#map'; if(location.hash!==h&&(deep||location.hash))hash(h)} }
  $('back').hidden=!deep; $('backt').textContent=st.i!=null?P[st.p].full:T.home;
  document.querySelectorAll('[data-m]').forEach(c=>c.setAttribute('aria-pressed',c.dataset.m===st.mode)); $('blines').setAttribute('aria-pressed',st.lines);
  head(); start(); scene?.set(st)}
function go(o){Object.assign(st,o);render()}
const openItem=k=>{const x=I[k];stop();$('sheet').hidden=!document.body.classList.contains('flat');go({p:x.p,i:k,t:END});$('day').value=END};
const openProj=k=>{stop();$('sheet').hidden=!document.body.classList.contains('flat');go({p:k,i:null,t:END});$('day').value=END};
const up=()=>{ if(st.i!=null&&P[st.p].items.length>1)go({i:null}); else if(st.p!=null)go({p:null,i:null})};

// list
let q='';
function list(mode=st.mode){ const w=q.trim().toLowerCase(),f=M[mode].f,hit=x=>!w||(x.n+' '+P[x.p].full+' '+(P[x.p].d||'')+' '+(x.far||'')+' '+(x.nx||'')).toLowerCase().includes(w);
  const g=P.map(p=>[p,p.items.filter(x=>f(x)&&hit(x)).sort((a,b)=>(a.d-b.d)||rank(a)-rank(b)||b.l-a.l)]).filter(x=>x[1].length).sort((a,b)=>mode==='all'?0:Math.min(...a[1].map(rank))-Math.min(...b[1].map(rank)));
  if(!g.length&&w&&mode!=='all'){const a=list('all'); return a.startsWith('<section')?`<p>${T.other(M[mode].n)}</p>${a}`:a}
  return g.map(([p,a])=>`<section><h3><button type="button" data-p="${p.k}">${esc(p.full)}</button>${p.u?`<a href="${esc(p.u)}" target="_blank" rel="noopener">${T.repoShort(p.h)}</a>`:''}</h3>${rows(a)}</section>`).join('')||`<p>${T.nohit}</p>`}
function openList(){ $('sheett').textContent=T.listT; $('sheetb').innerHTML=`<div><div class="lchips" id="lchips"></div><input id="q" type="search" placeholder="${T.find}" aria-label="${T.find}" autocomplete="off"><div id="ls"></div></div>`;
  chips($('lchips')); $('q').value=q; $('q').oninput=e=>{q=e.target.value;clearTimeout(list.t);list.t=setTimeout(()=>$('ls').innerHTML=list(),120)}; $('ls').innerHTML=list(); $('sheet').hidden=false; $('shut').focus()}
function openHelp(){ $('sheett').textContent=T.help; $('sheetb').innerHTML=`<div class="help">${T.helpHTML(k=>I.filter(x=>x.st===k).length,{done:I.filter(x=>x.d).length,open:I.filter(todo).length,stale:I.filter(x=>x.old).length})}</div>`; $('sheet').hidden=false; $('shut').focus()}

// timeline
let play=0; function stop(){play=0;$('play').classList.remove('on');$('play').setAttribute('aria-label',T.playA)}
function toggle(){ if(play)return stop(); if(st.p!=null)go({p:null,i:null}); if(st.t>=END)st.t=0; start.k=0; $('start').hidden=true; play=performance.now(); $('play').classList.add('on'); $('play').setAttribute('aria-label',T.pause); let t0=play; (function f(n){ if(!play)return; const d=Math.max(0,Math.min(60,n-t0));t0=n; st.t=Math.min(END,st.t+d*END/14000); $('day').value=st.t; head(); scene?.set(st,true); if(st.t>=END){stop();render()} else requestAnimationFrame(f)})(t0)}
function hist(){ const c=$('hist'),w=c.clientWidth,h=c.clientHeight,r=devicePixelRatio||1; if(!w)return; c.width=w*r;c.height=h*r; const g=c.getContext('2d'); g.scale(r,r); const n=Math.max(26,Math.min(61,Math.floor(w/7))),a=new Array(n).fill(0),b=new Array(n).fill(0),z=new Array(n).fill(0); for(const x of I){const k=Math.min(n-1,Math.floor(x.l/END*n)); (x.d?a:x.st==='retired'?z:b)[k]++} const m=Math.sqrt(Math.max(1,...a.map((v,i)=>v+b[i]+z[i]))),cs=getComputedStyle(document.documentElement),bw=w/n;
  a.forEach((v,i)=>{const all=v+b[i]+z[i]; let y=h; for(const [k,c] of [[b[i],'--open'],[z[i],'--grey'],[v,'--blue']]){const H=all?Math.sqrt(all)/m*h*k/all:0; y-=H; g.fillStyle=cs.getPropertyValue(c); g.fillRect(i*bw,y,bw-1.5,H)}})}

function route(){ const h=location.hash.slice(1); if(h.startsWith('t-')){const x=I.find(x=>'t-'+x.id===h); if(x)return openItem(x.k),true} if(h.startsWith('p-')){const p=P[+h.slice(2)-1]; if(p)return openProj(p.k),true} return false}

function words(){ $('kick').textContent=`${S.title} ${S.agent}`; $('big').textContent=T.loading; $('gl').setAttribute('aria-label',T.canvas); $('chips').setAttribute('aria-label',T.chips); $('grab').setAttribute('aria-label',T.grab); $('play').setAttribute('aria-label',T.playA); $('day').setAttribute('aria-label',T.which); $('day').max=END; $('day').value=END; $('shut').textContent=T.close;
  for(const [k,v] of [['blist',T.listT],['blines',T.lines],['bhome',T.reset],['bhelp',T.help]])$(k).querySelector('span').textContent=v }
function bind(){
  document.addEventListener('click',e=>{ const b=e.target.closest('[data-i],[data-p],[data-m]'); if(!b)return; if(b.dataset.i!=null)openItem(+b.dataset.i); else if(b.dataset.p!=null)openProj(+b.dataset.p); else{ const L=!$('sheet').hidden; stop(); st.t=END;$('day').value=END; go({mode:b.dataset.m}); if(L&&$('ls'))$('ls').innerHTML=list()} });
  $('pbody').addEventListener('click',async e=>{ if(!e.target.closest('#copy'))return; const t=T.prompt(I[st.i],P[st.p]); try{await navigator.clipboard.writeText(t);say(T.copied)}catch{const d=$('ptext').closest('details');d.open=true;const r=document.createRange();r.selectNodeContents($('ptext'));getSelection().removeAllRanges();getSelection().addRange(r);say(T.select)}});
  $('back').onclick=up; $('blist').onclick=openList; $('bhelp').onclick=openHelp; $('shut').onclick=()=>{$('sheet').hidden=true}; $('blines').onclick=()=>go({lines:!st.lines}); $('bhome').onclick=()=>{stop();$('day').value=END;go({p:null,i:null,t:END});scene?.home()};
  $('play').onclick=toggle; $('day').oninput=e=>{stop(); if(st.p!=null)go({p:null,i:null}); st.t=+e.target.value; head(); start(); scene?.set(st,true)}; $('day').onchange=()=>render();
  addEventListener('keydown',e=>{ if(e.target.matches?.('input[type=search]')&&e.key!=='Escape')return; if(e.key==='Escape'){ if(!$('sheet').hidden&&!document.body.classList.contains('flat'))$('sheet').hidden=true; else up()} else if((e.key==='ArrowRight'||e.key==='ArrowLeft')&&st.i!=null&&e.target!==$('day')){const a=seq(I[st.i]),j=a.indexOf(I[st.i]);openItem(a[(j+(e.key==='ArrowRight'?1:-1)+a.length)%a.length].k)}});
  addEventListener('hashchange',()=>{ if(!route()&&st.p!=null)go({p:null,i:null})}); addEventListener('resize',hist);
  const pn=$('panel'); let y0=null; $('grab').onpointerdown=e=>{y0=e.clientY;$('grab').setPointerCapture(e.pointerId)}; $('grab').onpointerup=e=>{ if(y0==null)return; const d=e.clientY-y0;y0=null; if(d<-12)pn.classList.add('tall'); else if(d>12){pn.classList.contains('tall')?pn.classList.remove('tall'):up()} else pn.classList.toggle('tall')};
  $('grab').onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();pn.classList.toggle('tall')}}}

function flat(why){ document.body.classList.add('flat'); document.body.classList.remove('loading'); st.mode=I.some(todo)?'todo':'all'; openList(); $('sheett').textContent=T.flat(I.filter(todo).length); say(why)}

words(); bind(); chips($('chips')); hist();
new MutationObserver(()=>{hist();scene?.theme()}).observe(document.documentElement,{attributes:true,attributeFilter:['data-theme']}); matchMedia('(prefers-color-scheme:dark)').addEventListener('change',()=>{hist();scene?.theme()});
self.__st=st;
try{ scene=createScene({P,I,S,M,T,todo,rank,st,reduce,END,ZS:S.zs,openItem,openProj,up,panel:()=>st.p!=null}) }
catch(e){ console.warn(e); flat(T.no3d); return }
document.body.classList.remove('loading');
const first=I.some(todo)?'todo':'all';
if(route())return void scene.skip(); render(false);
if(reduce){go({mode:first});scene.skip();return}
await scene.intro(t=>{st.t=t;$('day').value=t;head();scene.set(st,true)}); st.t=END;$('day').value=END; if(st.p==null)go({mode:first});
})();
