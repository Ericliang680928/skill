// The 3D map. Balls and glass are ray-shaded quads, so they stay perfectly round at any zoom and cost two triangles each.
// THREE (with OrbitControls) is the bundle above this script; see assets/map3d/README.md in the skill.
const createScene=(()=>{
const {OrbitControls}=THREE;
const V=(x=0,y=0,z=0)=>new THREE.Vector3(x,y,z), clamp=(v,a,b)=>Math.min(b,Math.max(a,v)), mix=(a,b,t)=>a+(b-a)*t, ease=t=>t<.5?4*t*t*t:1-Math.pow(-2*t+2,3)/2, sstep=(a,b,x)=>{x=clamp((x-a)/(b-a),0,1);return x*x*(3-2*x)};
function rng(s){return()=>{s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
const FLOOR=-800, TOP=742, ZM=-430, FOV=30;

function create({P,I,S,M,T,todo,rank,st,reduce,END,ZS,openItem,openProj,up,panel}){
  const GR=Math.max(.05,END/361); // things grow in the timeline over a few days of a year, or less in a shorter period
  const cv=document.getElementById('gl'), lb=document.getElementById('labels'), tip=document.getElementById('tip'), rnd=rng(7);
  const R=new THREE.WebGLRenderer({canvas:cv,antialias:true,powerPreference:'high-performance'}); if(!R.capabilities.isWebGL2)throw Error('no webgl2');
  let DPR=Math.min(devicePixelRatio||1,2); R.setPixelRatio(DPR);
  const sc=new THREE.Scene(), cam=new THREE.PerspectiveCamera(FOV,1,5,14000), ct=new OrbitControls(cam,cv);
  Object.assign(ct,{enableDamping:true,dampingFactor:.075,rotateSpeed:.62,zoomSpeed:1.1,panSpeed:.9,zoomToCursor:true,minPolarAngle:.35,maxPolarAngle:1.72,minAzimuthAngle:-1.45,maxAzimuthAngle:1.45,minDistance:14,maxDistance:9000});
  const U={bg:{value:new THREE.Color()},ghost:{value:new THREE.Color()},ink:{value:new THREE.Color()},time:{value:0},dark:{value:0},T:{value:END},sun:{value:V(-.5,.78,.62).normalize()}};
  const C={blue:new THREE.Color(),open:new THREE.Color(),grey:new THREE.Color(),green:new THREE.Color(),red:new THREE.Color()};

  // ---------- balls
  const N=I.length, G=new THREE.InstancedBufferGeometry(); G.setAttribute('position',new THREE.BufferAttribute(new Float32Array([-1,-1,0,1,-1,0,1,1,0,-1,1,0]),3)); G.setIndex([0,1,2,0,2,3]);
  const att=(g,n,k,c)=>{const a=new THREE.InstancedBufferAttribute(new Float32Array(c*k),k);a.setUsage(THREE.DynamicDrawUsage);g.setAttribute(n,a);return a};
  const aP=att(G,'iP',4,N), aC=att(G,'iC',3,N), aF=att(G,'iF',4,N); G.instanceCount=N;
  const quad=`vec3 C=(modelMatrix*vec4(c.xyz,1.)).xyz; vec3 W=normalize(cameraPosition-C); vec3 X=normalize(cross(vec3(0.,1.,0.),W)); vec3 Y=cross(W,X);`;
  const bm=new THREE.ShaderMaterial({uniforms:U,alphaToCoverage:true,vertexShader:`
    attribute vec4 iP; attribute vec3 iC; attribute vec4 iF; varying vec2 q; varying vec3 vC,vX,vY,vW; varying vec4 vF; varying float vD;
    void main(){ vec4 c=iP; ${quad} q=position.xy*1.06; vX=X;vY=Y;vW=W;vC=iC;vF=iF; vec3 p=C+(X*q.x+Y*q.y)*c.w; vD=distance(cameraPosition,C); gl_Position=projectionMatrix*viewMatrix*vec4(p,1.); if(c.w<.05) gl_Position=vec4(2.,2.,2.,1.); }`,
   fragmentShader:`
    uniform vec3 bg,ghost,sun; uniform float dark,time; varying vec2 q; varying vec3 vC,vX,vY,vW; varying vec4 vF; varying float vD;
    void main(){ float r2=dot(q,q), aa=max(fwidth(r2),1e-4); float a=1.-smoothstep(1.-aa,1.+aa*.2,r2); if(a<.02) discard;
      float z=sqrt(max(0.,1.-r2)); vec3 n=normalize(vX*q.x+vY*q.y+vW*z); float l=dot(n,sun)*.5+.5, f=pow(1.-z,2.6);
      vec3 b=vC; float belt=clamp(vF.z,0.,1.)*step(vF.z,1.2)*smoothstep(.30,.24,abs(n.y+.02)); b=mix(b,mix(vec3(1.,.96,.84),vec3(.22,.19,.13),dark),clamp(vF.z-1.2,0.,.8)*1.25*smoothstep(.46,.60,z)); b=mix(b,vec3(.24,.16,.02),belt);
      vec3 sh=b*mix(vec3(.45,.44,.6),vec3(.34,.33,.42),dark); vec3 col=mix(sh,b,smoothstep(.12,.72,l)); col=mix(col,min(vec3(1.),b*1.18+.1),smoothstep(.72,1.,l)*.75);
      vec3 H=normalize(sun+vW); float s=pow(max(dot(n,H),0.),70.); col+=s*.62; col=mix(col,mix(vec3(1.),b,.45),f*.42*(1.-n.y*.2)*mix(1.,.45,dark));
      vec3 g=mix(ghost*mix(.9,.75,dark),mix(ghost,vec3(1.),mix(.5,.08,dark)),smoothstep(.2,.95,l)); g=mix(g,bg,f*.5);
      col=mix(col,g,vF.x); col+=vF.y*.10*(1.-belt*.85)*(1.+sin(time*2.4+vF.w*6.283))*mix(vec3(1.,.8,.35),b,.3);
      col=mix(col,bg,clamp((vD-3400.)/9000.,0.,.42)*(1.-vF.y)); gl_FragColor=vec4(col,a); 
      #include <colorspace_fragment>
    }`});
  const balls=new THREE.Mesh(G,bm); balls.frustumCulled=false; sc.add(balls);
  // soft light around what is lit
  const HG=new THREE.InstancedBufferGeometry(); HG.setAttribute('position',G.getAttribute('position')); HG.setIndex(G.index); HG.setAttribute('iP',aP); HG.setAttribute('iF',aF); HG.setAttribute('iC',aC); HG.instanceCount=N;
  const halo=new THREE.Mesh(HG,new THREE.ShaderMaterial({uniforms:U,transparent:true,depthWrite:false,vertexShader:`attribute vec4 iP,iF; attribute vec3 iC; varying vec2 q; varying vec3 vC; varying float g; uniform float time;
    void main(){ vec4 c=iP; ${quad} q=position.xy; vC=iC; g=iF.y*(.82+.18*sin(time*2.4+iF.w*6.283)); vec3 p=C-W*c.w*1.02+(X*q.x+Y*q.y)*c.w*2.5; gl_Position=projectionMatrix*viewMatrix*vec4(p,1.); if(iF.y<.02||c.w<.05) gl_Position=vec4(2.,2.,2.,1.); }`,
    fragmentShader:`varying vec2 q; varying vec3 vC; varying float g; uniform float dark; void main(){ float d=length(q); float a=pow(max(0.,1.-d),1.7)*g*mix(.62,.5,dark); gl_FragColor=vec4(vC,a);
      #include <colorspace_fragment>
    }`})); halo.frustumCulled=false; halo.renderOrder=1; sc.add(halo);

  // ---------- glass
  const K=P.length, SG=new THREE.InstancedBufferGeometry(); SG.setAttribute('position',G.getAttribute('position')); SG.setIndex(G.index); const sP=att(SG,'iP',4,K), sF=att(SG,'iF',3,K); SG.instanceCount=K;
  const glass=new THREE.Mesh(SG,new THREE.ShaderMaterial({uniforms:U,transparent:true,depthWrite:false,vertexShader:`attribute vec4 iP; attribute vec3 iF; varying vec2 q; varying vec3 vX,vY,vW,vF;
    void main(){ vec4 c=iP; ${quad} q=position.xy*1.05; vX=X;vY=Y;vW=W;vF=iF; float d=distance(cameraPosition,C), k=max(.05,(d-c.w)/d); vec3 p=C+W*c.w+(X*q.x+Y*q.y)*c.w*k; gl_Position=projectionMatrix*viewMatrix*vec4(p,1.); if(c.w<.05) gl_Position=vec4(2.,2.,2.,1.); }`,
    fragmentShader:`uniform vec3 bg,sun,ink; uniform float dark; varying vec2 q; varying vec3 vX,vY,vW,vF; void main(){ float r2=dot(q,q),aa=max(fwidth(r2),1e-4); float e=1.-smoothstep(1.-aa,1.+aa*.3,r2); if(e<.01) discard;
      float z=sqrt(max(0.,1.-r2)); vec3 n=normalize(vX*q.x+vY*q.y+vW*z); float f=pow(1.-z,2.4);
      vec3 tint=mix(vec3(.33,.52,.95),vec3(.55,.70,1.),dark); float a=.055+.52*f; vec3 c=mix(tint,vec3(1.),.12);
      float w=smoothstep(.962,.996,dot(n,normalize(sun+vW*.35))); c=mix(c,vec3(1.),w*.9); a+=w*mix(.55,.25,dark); float w2=smoothstep(.80,1.,dot(n,normalize(vec3(.55,-.72,.35))))*.16; a+=w2;
      a*=e*vF.x; a+=vF.y*smoothstep(.80,.985,r2)*e*.8; c=mix(c,tint,vF.y); gl_FragColor=vec4(c,clamp(a,0.,1.));
      #include <colorspace_fragment>
    }`})); glass.frustumCulled=false; glass.renderOrder=3; sc.add(glass);

  // ---------- floor: soft shadows and month lines
  const FG=new THREE.InstancedBufferGeometry(); FG.setAttribute('position',G.getAttribute('position')); FG.setIndex(G.index); FG.setAttribute('iP',sP); FG.setAttribute('iF',sF); FG.instanceCount=K;
  const floor=new THREE.Mesh(FG,new THREE.ShaderMaterial({uniforms:U,transparent:true,depthWrite:false,vertexShader:`attribute vec4 iP; attribute vec3 iF; varying vec2 q; varying float s; void main(){ q=position.xy; s=iF.z*smoothstep(0.,60.,iP.w+18.); vec3 p=vec3(iP.x+q.x*(iP.w*1.5+20.),${FLOOR.toFixed(1)},iP.z-q.y*(iP.w*1.1+16.)); gl_Position=projectionMatrix*viewMatrix*vec4(p,1.); if(iP.w<.05) gl_Position=vec4(2.); }`,
    fragmentShader:`uniform float dark; varying vec2 q; varying float s; void main(){ float d=length(q); float a=pow(max(0.,1.-d),1.5)*s*mix(.17,.6,dark); gl_FragColor=vec4(mix(vec3(.10,.13,.22),vec3(0.),dark),a);
      #include <colorspace_fragment>
    }`,side:THREE.DoubleSide})); floor.frustumCulled=false; sc.add(floor);
  const MO=S.marks.map(m=>m[0]), zOf=d=>-(END-d)*ZS, W2=1000; { const a=[]; for(const d of [...MO,END]){a.push(-W2,FLOOR,zOf(d),W2,FLOOR,zOf(d))} for(const x of[-W2,W2])a.push(x,FLOOR,zOf(0),x,FLOOR,zOf(END)); const g=new THREE.BufferGeometry(); g.setAttribute('position',new THREE.Float32BufferAttribute(a,3)); var grid=new THREE.LineSegments(g,new THREE.LineBasicMaterial({transparent:true,opacity:.35,depthWrite:false})); sc.add(grid)}

  // ---------- sessions
  { const D=S.dots,a=new Float32Array(D.length*3),m=new Float32Array(D.length); D.forEach((d,i)=>{a.set([d[0],d[1],d[2]],i*3);m[i]=d[3]}); const g=new THREE.BufferGeometry(); g.setAttribute('position',new THREE.BufferAttribute(a,3)); g.setAttribute('m',new THREE.BufferAttribute(m,1));
    var dots=new THREE.Points(g,new THREE.ShaderMaterial({uniforms:{...U,px:{value:1},on:{value:1}},transparent:true,depthWrite:false,vertexShader:`attribute float m; uniform float px,T; varying float k; void main(){ vec4 v=viewMatrix*vec4(position,1.); k=m; gl_Position=projectionMatrix*v; gl_PointSize=max(1.6,px*(m>1.5?9.:6.5)/-v.z); if(position.z>-(${END.toFixed(1)}-T)*${ZS.toFixed(4)}+4.) gl_Position=vec4(2.); }`,fragmentShader:`uniform vec3 ink; uniform float on; varying float k; void main(){ float d=length(gl_PointCoord-.5); if(d>.5) discard; gl_FragColor=vec4(ink,(k>1.5?.85:k>.5?.42:.24)*on*smoothstep(.5,.38,d));
      #include <colorspace_fragment>
    }`})); dots.frustumCulled=false; sc.add(dots) }

  // ---------- models, subagents and all the threads between
  const tot=S.models.reduce((a,m)=>a+m.c,0), GAP=95, bw=600; const wide=m=>Math.max(26,bw*m.c/tot), sumw=S.models.reduce((a,m)=>a+wide(m),0), g2=S.models.length>1?(1620-sumw)/(S.models.length-1):0; let bx=S.models.length>1?-810:-sumw/2; const PER=Math.max(1,Math.round(tot/750)), SPER=Math.max(1,Math.round(S.subagents/140)), slabs=[], own=new THREE.MeshBasicMaterial(), redm=new THREE.MeshBasicMaterial();
  const shade=(mat)=>{mat.onBeforeCompile=s=>{s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 vN;').replace('#include <begin_vertex>','#include <begin_vertex>\nvN=normal;');s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\nvarying vec3 vN;').replace('#include <color_fragment>','#include <color_fragment>\ndiffuseColor.rgb*=.62+.38*clamp(vN.z*.75+vN.y*.55+.12,0.,1.15);')}}; shade(own);shade(redm);
  const LP=[],LC=[],LA=[]; const seg=(f,n,col,who,first,seed,al)=>{let p=f(0);for(let i=1;i<=n;i++){const q=f(i/n);LP.push(p.x,p.y,p.z,q.x,q.y,q.z);LC.push(col,col);for(const t of[(i-1)/n,i/n])LA.push(t,seed,first,al);WHO.push(who,who);p=q}}, WHO=[];
  const bez=(a,b,c,d)=>t=>{const u=1-t;return V(u*u*u*a.x+3*u*u*t*b.x+3*u*t*t*c.x+t*t*t*d.x,u*u*u*a.y+3*u*u*t*b.y+3*u*t*t*c.y+t*t*t*d.y,u*u*u*a.z+3*u*u*t*b.z+3*u*t*t*c.z+t*t*t*d.z)}, quadb=(a,b,c)=>bez(a,a.clone().lerp(b,2/3),c.clone().lerp(b,2/3),c);
  for(const m of S.models){ const w=wide(m), b=new THREE.Mesh(new THREE.BoxGeometry(w,26,90),own); b.position.set(bx+w/2,TOP+13,ZM); sc.add(b); slabs.push({m,x:bx+w/2,w}); const L=[]; for(const [p,c] of m.to)for(let i=0;i<Math.ceil(c/PER);i++)L.push([p,P[p].x+(rnd()-.5)*180]); L.sort((a,b)=>a[1]-b[1]);
    L.forEach(([k],i)=>{const p=P[k],xs=bx+w*(i+.5)/L.length,a=-Math.PI/2+(rnd()-.5)*2.2,e=(rnd()-.5)*1.2,ex=p.x+p.r*.93*Math.cos(a)*Math.cos(e),ey=p.y-p.r*.93*Math.sin(a)*Math.cos(e),ez=p.z+p.r*.93*Math.sin(e),d=TOP-ey,zs=ZM+(rnd()-.5)*80; seg(bez(V(xs,TOP,zs),V(xs+(xs-bx-w/2)*.8,TOP-d*.5,mix(zs,ez,.15)),V(ex+(ex-p.x)*1.6,ey+d*.38,ez),V(ex,ey,ez)),40,0,[k,-1],p.f,rnd(),.34)}); bx+=w+g2 }
  const sb=new THREE.Mesh(new THREE.BoxGeometry(150,120,110),redm); sb.position.set(-790,-660,ZM+260); if(S.subagents)sc.add(sb);
  P.forEach((p,k)=>{ if(!p.sub||!S.subagents)return; for(let i=0;i<Math.ceil(p.sub/SPER);i++){const a=1.7+rnd()*1.7,e=(rnd()-.5)*1.3,ex=p.x+p.r*.93*Math.cos(a)*Math.cos(e),ey=p.y-p.r*.93*Math.sin(a)*Math.cos(e),ez=p.z+p.r*.93*Math.sin(e),y=-660+(rnd()-.5)*96,z=sb.position.z+(rnd()-.5)*80; seg(bez(V(-715,y,z),V(-585,y,z),V(ex+Math.cos(a)*170,ey-Math.sin(a)*170-60,ez),V(ex,ey,ez)),40,1,[k,-1],p.f,rnd(),.36)}});
  for(const [a,b,w] of S.ties){const A=P[a],B=P[b],m=V((A.x+B.x)/2,(A.y+B.y)/2,(A.z+B.z)/2),d=Math.hypot(B.x-A.x,B.y-A.y); for(let i=0;i<Math.min(9,w*2);i++)seg(quadb(V(A.x,A.y,A.z),V(m.x+(B.y-A.y)*.16+(rnd()-.5)*7*w,m.y-(B.x-A.x)*.16+(rnd()-.5)*7*w,m.z+d*.1),V(B.x,B.y,B.z)),20,2,[a,b],Math.max(A.f,B.f),2,.5)}
  for(const [a,b] of S.mentions){const A=P[a],B=P[b]; seg(quadb(V(A.x,A.y,A.z),V((A.x+B.x)/2-(B.y-A.y)*.12,(A.y+B.y)/2+(B.x-A.x)*.12,(A.z+B.z)/2),V(B.x,B.y,B.z)),14,3,[a,b],Math.max(A.f,B.f),2,.26)}
  const LG=new THREE.BufferGeometry(); LG.setAttribute('position',new THREE.Float32BufferAttribute(LP,3)); LG.setAttribute('k',new THREE.Float32BufferAttribute(LC,1)); LG.setAttribute('a',new THREE.Float32BufferAttribute(LA,4)); const aOn=new THREE.BufferAttribute(new Float32Array(LC.length),1); LG.setAttribute('on',aOn);
  const LU={...U,cols:{value:[C.green,C.red,new THREE.Color(),new THREE.Color()]},base:{value:0},hot:{value:0}};
  const threads=new THREE.LineSegments(LG,new THREE.ShaderMaterial({uniforms:LU,transparent:true,depthWrite:false,vertexShader:`attribute float k,on; attribute vec4 a; varying float vk,vo; varying vec4 va; uniform float T; void main(){ vk=k;vo=on;va=a; gl_Position=projectionMatrix*viewMatrix*vec4(position,1.); if(a.z>T) gl_Position=vec4(2.); }`,
    fragmentShader:`uniform vec3 cols[4]; uniform float base,hot,time,dark; varying float vk,vo; varying vec4 va; void main(){ vec3 c=vk<.5?cols[0]:vk<1.5?cols[1]:vk<2.5?cols[2]:cols[3]; float g=mix(base,1.,vo*hot); float ph=fract(time*.11+va.y*7.13)*1.35-.15; float p=va.y>1.5?0.:smoothstep(.13,0.,ph-va.x)*step(va.x,ph); float al=va.w*mix(1.,1.25,dark)*g*(1.+vo*hot*.8)+p*.65*g; if(al<.004) discard; gl_FragColor=vec4(mix(c,vec3(1.),p*.25*dark),min(al,.95));
      #include <colorspace_fragment>
    }`})); threads.frustumCulled=false; threads.renderOrder=2; sc.add(threads);
  // ring around the open item
  const ring=new THREE.Mesh(new THREE.RingGeometry(1.24,1.27,128),new THREE.MeshBasicMaterial({transparent:true,side:THREE.DoubleSide,depthTest:false})); ring.visible=false; ring.renderOrder=5; sc.add(ring);

  // ---------- state
  const cur=new Float32Array(N*11), tgt=new Float32Array(N*11), sp=new Float32Array(N), ph=new Float32Array(N), scur=new Float32Array(K*7), stg=new Float32Array(K*7), sspd=new Float32Array(K);
  for(let i=0;i<N;i++){sp[i]=4+rnd()*5;ph[i]=rnd();const p=P[I[i].p];cur.set([p.x,p.y,p.z,0,1,1,1,0,0,0,ph[i]],i*11)} for(let k=0;k<K;k++){sspd[k]=4+rnd()*4;scur.set([P[k].x,P[k].y,P[k].z,0,0,0,0],k*7)}
  let w=1,h=1,ox=0,oy=0,tox=0,toy=0,focus=null,hov=-1,hovp=-1,flight=null,lineT=1,moved=0,dirty=true,labT=0;
  const bloom=new Map();
  const Rf=p=>Math.max(p.r,6);
  function free(){ const pn=panel(), ph=matchMedia('(max-width:760px)').matches; return {w:pn&&!ph?w-392:w,h:pn&&ph?h*.46:h,ph,pn}}
  const f0=()=>free();
  function layoutBloom(p){ bloom.clear(); let a=p.items.filter(st.mode==='retired'?M.retired.f:todo).sort((x,y)=>rank(x)-rank(y)); if(p.items.length<2)return; if(!a.length)a=p.items.filter(x=>x.d).sort((x,y)=>y.r-x.r).slice(0,f0().ph?7:10); const f=free(),R0=Rf(p),n=a.length,as=clamp(f.w/f.h,.55,1.7),ax=R0*(n<3?.62:1.18)*Math.min(1.25,Math.sqrt(as)),ay=R0*(n<3?.4:1.02)/Math.max(.8,Math.min(1.3,Math.sqrt(as)));
    const pts=a.map((x,i)=>{const q=n===1?0:Math.sqrt((i+.35)/n),t=i*2.39996+(n<3?0:.6);return {x,X:Math.cos(t)*q*ax,Y:Math.sin(t)*q*ay+R0*.06,r:clamp(x.r,R0*.075,R0*.21)}});
    for(let it=0;it<160;it++)for(let i=0;i<n;i++)for(let j=i+1;j<n;j++){const A=pts[i],B=pts[j];let dx=B.X-A.X,dy=B.Y-A.Y;const mx=R0*(f.ph?.68:.56),my=R0*.42,e=Math.hypot(dx/mx,dy/my)||.01;if(e<1){const s=(1-e)/e*.5*.5;A.X-=dx*s;A.Y-=dy*s;B.X+=dx*s;B.Y+=dy*s}}
    for(const q of pts)bloom.set(q.x.k,[p.x+q.X,p.y+q.Y,p.z+R0*1.16,q.r]) }
  const col=[0,0,0]; function setc(c,o,a){a[o]=c.r;a[o+1]=c.g;a[o+2]=c.b}
  function retarget(){ const T=st.t,now=T>=END,m=M[st.mode].f,fp=st.p!=null?P[st.p]:null,A=V(),B=V(),d=V(); let L=0; if(fp){A.copy(cam.position);if(focus)A.copy(focus.pos);B.set(fp.x,fp.y,fp.z);d.subVectors(A,B);L=d.length();d.divideScalar(L)}
    const block=(x,y,z,r)=>{ if(!fp)return false; const vx=x-B.x,vy=y-B.y,vz=z-B.z,t=vx*d.x+vy*d.y+vz*d.z; if(t<-Rf(fp)*.5)return false; const q=Math.sqrt(Math.max(0,vx*vx+vy*vy+vz*vz-t*t)); return q<r+Rf(fp)*2.1};
    for(let i=0;i<N;i++){ const x=I[i],p=P[x.p],o=i*11; let X=p.x+x.x,Y=p.y+x.y,Z=p.z+x.z,r=x.r,dim=0,glow=0,belt=x.st==='blocked'?1:x.st==='unknown'?2:0,c;
      const fin=x.d; c=fin?(T>=x.l||now?C.blue:C.open):x.st==='retired'?(T>=x.l||now?C.grey:C.open):C.open; if(!now){r*=sstep(x.f-.5*GR,x.f+5*GR,T);belt=0}
      if(now){ const hit=m(x); if(fp){ if(x.p===st.p){const b=bloom.get(i); if(b){[X,Y,Z,r]=b;glow=fin?.35:x.st==='retired'?.15:.85} else dim=bloom.size?.72:0} else {dim=.93; if(block(X,Y,Z,r))r=0} if(st.i!=null){ if(i===st.i){dim=0;glow=x.d?.55:1; if(!bloom.has(i)&&p.items.length>1){X=p.x;Y=p.y;Z=p.z+Rf(p)*1.16;r=clamp(x.r,Rf(p)*.1,Rf(p)*.25)}} else if(x.p===st.p){glow=0;dim=Math.max(dim,.55)} } }
        else if(st.mode!=='all'){ dim=hit?0:.88; glow=hit&&st.mode!=='retired'?.8:0; if(hit)r=Math.max(r,5.5)} }
      if(i===hov){r*=1.14;dim*=.3} tgt[o]=X;tgt[o+1]=Y;tgt[o+2]=Z;tgt[o+3]=r;setc(c,o+4,tgt);tgt[o+7]=dim;tgt[o+8]=glow;tgt[o+9]=belt;tgt[o+10]=ph[i]; }
    for(let k=0;k<K;k++){const p=P[k],o=k*7; let r=p.items.length===1?0:p.r,a=1; if(!now)r*=sstep(p.f-GR,p.f+12*GR,T); if(fp){ if(k!==st.p){a=.35; if(block(p.x,p.y,p.z,p.r))r=0} else a=.8 } else if(now&&st.mode!=='all')a=p.items.some(m)?1:.4; const sr=now?p.r:p.r*sstep(p.f-GR,p.f+12*GR,T); stg.set([p.x,p.y,p.z,p.items.length===1?0:r,a,k===hovp?1:0,fp?.25:1],o); }
    U.T.value=T; dirty=true; relight() }
  function relight(){ const f=st.p!=null,key=f?st.p:st.mode+hovp; if(relight.k===key)return; relight.k=key; const m=M[st.mode].f,on=P.map((p,k)=>f?k===st.p:hovp>=0?k===hovp:false); const a=aOn.array; for(let i=0;i<a.length;i++){const q=WHO[i];a[i]=on[q[0]]||(q[1]>=0&&on[q[1]])?1:0} aOn.needsUpdate=true }

  // ---------- camera
  const dirv=(az,el)=>V(Math.sin(az)*Math.cos(el),Math.sin(el),Math.cos(az)*Math.cos(el));
  function fit(rw,rh){const f=free(),t=Math.tan(FOV*Math.PI/360);return Math.max(rh/(t*f.h/h),rw/(t*f.w/h))}
  function homePose(az=.3,el=.17){const ph=matchMedia('(max-width:760px)').matches;return {tar:V(0,ph?-10:0,-420),dist:ph?fit(850,1010):fit(1130,1035),dir:dirv(az,el)}}
  const off=f=>f.pn?(f.ph?[0,h*.27]:[196,0]):[f.ph?0:-clamp((w-900)*.2,0,120),f.ph?(h/w>1.75?46:-14):0]; let HB=[];
  function posOf(q){return q.tar.clone().addScaledVector(q.dir,q.dist)}
  function fly(q,ms=1300){ const to=posOf(q); focus={pos:to}; const f=free(); [tox,toy]=off(f); if(reduce)ms=1; const d0=cam.position.distanceTo(ct.target),dir0=cam.position.clone().sub(ct.target).normalize(); flight={t0:performance.now(),ms,a:ct.target.clone(),b:q.tar,d0,d1:q.dist,dir0,dir1:q.dir,ox0:ox,oy0:oy,hop:ct.target.distanceTo(q.tar)*.35}; ct.enabled=false }
  function pose(){ if(st.p==null)return homePose(); const p=P[st.p],f=free(),R0=Rf(p); if(st.i!=null){const b=bloom.get(st.i)||(p.items.length>1?[p.x,p.y,p.z+R0*1.16,clamp(I[st.i].r,R0*.1,R0*.25)]:[p.x,p.y,p.z,p.r]); return {tar:V(b[0],b[1],b[2]),dist:fit(b[3]*(f.ph?3.4:4.2),b[3]*(f.ph?3.1:3.8)),dir:dirv(.16,.1)}} return {tar:V(p.x,p.y,p.z),dist:fit(R0*(f.ph?1.75:1.85),R0*(f.ph?1.5:1.55))+R0*.6,dir:dirv(0,.06)} }
  let was='';const cull0=()=>{HB=[...document.querySelectorAll('#hud>*,#tools,#time')].map(e=>e.getBoundingClientRect()).filter(b=>b.width).map(b=>[b.left-4,b.top-4,b.right+4,b.bottom+4]);return true};
  function set(s,scrub){ const key=s.p+'|'+s.i; if(key!==was){ const was0=was; was=key; hov=hovp=-1; if(s.p!=null)layoutBloom(P[s.p]); else bloom.clear(); const q=pose(); fly(q,s.i!=null?1000:1350); labels() } else if(s.p!=null&&!scrub&&set.m!==s.mode)layoutBloom(P[s.p]); set.m=s.mode; retarget(); if(!scrub)labels(); if(!scrub){cull0();labT=0} else if(labels.cnt)labels(); lineT=!s.lines?0:s.p!=null?.05:s.t<END||s.mode==='all'?1:.17; wake() }

  // ---------- labels
  const pool=[]; const mk=(cls,html)=>{const e=document.createElement('div');e.className='lab '+cls;e.innerHTML=html;lb.append(e);const o={e,on:false,w:0,h:0};pool.push(o);return o}, E=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
  const pl=P.map((p,k)=>Object.assign(mk(p.r>=44?'big':p.r<20?'sm':'',''),{k,p,html:null})), il=Array.from({length:26},()=>mk('it','')), ml=MO.map((d,i)=>Object.assign(mk('mo',E(S.marks[i][1])),{pos:V(W2+26,FLOOR,zOf(d))})), sl=slabs.map(s=>Object.assign(mk('mod',`${E(s.m.n)}<small>${E(T.count(s.m.c,S.size))}</small>`),{pos:V(s.x,TOP+50,ZM)})), rl=Object.assign(mk('mod sub',`${T.subs}<small>${T.runs(S.subagents)}</small>`),{pos:V(-790,-560,ZM+260)});
  const size=o=>{o.w=o.e.offsetWidth;o.h=o.e.offsetHeight};
  function labels(){ const m=M[st.mode].f,cnt=st.mode!=='all'&&st.t>=END; labels.cnt=cnt; for(const o of pl){const n=cnt?o.p.items.filter(m).length:0,html=E(o.p.full)+(n&&st.p==null?`<small>${T.items(n)}</small>`:''); if(o.html!==html){o.html=html;o.e.innerHTML=html;size(o)} o.n=n}
    let a=[]; if(st.p!=null){const p=P[st.p]; a=p.items.length>1?[...bloom.keys()].map(k=>I[k]):p.items; if(!bloom.size&&p.items.length>1)a=[...p.items].sort((x,y)=>y.r-x.r).slice(0,14)} else if(cnt){a=I.filter(m).sort((x,y)=>rank(x)-rank(y)||y.r-x.r).slice(0,26)}
    il.forEach((o,i)=>{const x=a[i];o.x=x; if(x){o.e.innerHTML=E(x.n)+(st.p!=null&&todo(x)?`<small>${x.st==='blocked'?T.st.blocked:x.lf?T.left[x.lf]:T.st[x.st]}</small>`:'');size(o)}}); labT=0 }
  document.fonts?.ready.then(()=>{pool.forEach(size)});
  const v3=V(),vm=V(); let pxs=1; const pr=(x,y,z)=>{v3.set(x,y,z);vm.copy(v3).applyMatrix4(cam.matrixWorldInverse);v3.project(cam);return {x:(v3.x+1)/2*w,y:(1-v3.y)/2*h,s:pxs/Math.max(1,-vm.z),ok:vm.z<-1}};
  function place(cull){ const f=free(),x0=6,x1=f.w-6,y0=4,y1=f.pn&&f.ph?h-h*.54-4:h-6,B=[...HB],now=st.t>=END; const items=[]; const put=(o,x,y,pri,want)=>items.push({o,x,y,pri,want});
    const fp=st.p!=null; if(fp||(now&&st.mode!=='all'))il.forEach(o=>{ if(!o.x){put(o,0,0,-1,false);return} const c=o.x.k*11,q=pr(cur[c],cur[c+1],cur[c+2]),r=cur[c+3]*q.s; put(o,q.x,q.y+r+5,fp?5000-rank(o.x)+(o.x.k===st.i?9999:0):900-rank(o.x),q.ok&&st.i==null&&(fp||r>11))}); else il.forEach(o=>put(o,0,0,-1,false));
    pl.forEach(o=>{const c=o.k*7,p=o.p,q=pr(p.x,p.y,p.z),R1=p.r*q.s,vis=now||st.t>p.f+6*GR; let want=q.ok&&vis&&!fp&&R1>(f.ph?5:4.2)&&(st.mode==='all'||!now||o.n>0||p.r>70); put(o,q.x,q.y+R1+3,(o.n?600:0)+p.r*(p.r>70?6:1)+(o.n||0)*4+(o.k===hovp?5000:0),want)});
    const az=Math.abs(ct.getAzimuthalAngle()),el=Math.PI/2-ct.getPolarAngle(),show=!fp&&(az>.12||el>.1); ml.forEach((o,i)=>{const sg=ct.getAzimuthalAngle()>0?1:-1,q=pr(sg*(W2+30),FLOOR,o.pos.z);put(o,q.x,q.y-10,50,q.ok&&show&&(!f.ph||i%3===0))});
    const tb=document.getElementById('tools').getBoundingClientRect(); sl.concat(rl).forEach(o=>{const q=pr(o.pos.x,o.pos.y,o.pos.z); if(q.y-o.h<tb.bottom+4&&q.x+o.w/2>tb.left-5&&q.x-tb.left<30)q.x=tb.left-6-o.w/2; put(o,q.x,q.y-o.h,o===rl?700:800,q.ok&&!fp&&(o!==rl||S.subagents>0)&&st.lines&&(st.mode==='all'||!now)&&!(f.ph&&q.s<.2&&o!==rl&&o!==sl[0]&&o!==sl[1]))});
    if(cull){ items.sort((a,b)=>b.pri-a.pri); let n=0; for(const it of items){const {o}=it,a=it.x-o.w/2,b=it.y; let on=it.want&&a>x0-20&&a+o.w<x1+20&&b>y0-6&&b+o.h<y1; if(on)for(const q of B)if(a<q[2]&&a+o.w>q[0]&&b<q[3]&&b+o.h>q[1]){on=false;break} if(on&&n>(f.ph?22:46))on=false; if(on){B.push([a-5,b-2,a+o.w+5,b+o.h+2]);n++} if(on!==o.on){o.on=on;o.e.classList.toggle('on',on)}} }
    for(const it of items)if(it.o.on||cull)it.o.e.style.transform=`translate3d(${(it.x-it.o.w/2).toFixed(1)}px,${it.y.toFixed(1)}px,0)` }

  // ---------- pointer
  const ray=new THREE.Ray(), nd=V(); function pick(mx,my,touch){ nd.set(mx/w*2-1,1-my/h*2,.5).unproject(cam); ray.origin.copy(cam.position); ray.direction.copy(nd).sub(cam.position).normalize(); const O=ray.origin,D=ray.direction, pad=touch?15:5; let bi=-1,bs=1e9,bp=-1,bps=1e9;
    const test=(x,y,z,r)=>{const vx=x-O.x,vy=y-O.y,vz=z-O.z,t=vx*D.x+vy*D.y+vz*D.z;if(t<1)return null;const q=Math.sqrt(Math.max(0,vx*vx+vy*vy+vz*vz-t*t)),s=pxs/t;return {t,q:q*s,r:r*s}};
    for(let i=0;i<N;i++){const o=i*11,r=cur[o+3];if(r<.3)continue;const x=I[i]; if(st.p!=null&&x.p===st.p&&tgt[o+7]>.6&&bloom.size&&!x.d)continue; const h=test(cur[o],cur[o+1],cur[o+2],r);if(!h)continue; const lit=st.p!=null?x.p===st.p:P[x.p].items.length===1||(st.mode!=='all'&&M[st.mode].f(x)&&h.r>(touch?8:5)); if(!lit&&!(st.mode==='all'&&h.r>16))continue; const over=h.q-h.r; if(over>(lit?pad:0))continue; const sc=h.t+(over>0?over*60:0)-(bloom.has(i)?1e4:0);if(sc<bs){bs=sc;bi=i}}
    for(let k=0;k<K;k++){const p=P[k];if(k===st.p)continue;if(st.p!=null&&stg[k*7+3]===0&&p.items.length!==1)continue;const h=test(p.x,p.y,p.z,p.r);if(!h)continue;const over=h.q-h.r;if(over>pad)continue;const sc=h.t+(over>0?over*60:0);if(sc<bps){bps=sc;bp=k}}
    return {i:bi,p:bp}}
  let dn=null; const hint=(e)=>{ if(e.pointerType==='touch'||frames<3)return; const a=pick(e.clientX,e.clientY,false); let H=a.i,Q=a.i>=0?-1:a.p; cv.classList.toggle('hit',H>=0||Q>=0); if(H!==hov||Q!==hovp){hov=H;hovp=Q;retarget();wake()}
    if(H>=0||Q>=0){const x=H>=0?I[H]:null,p=x?P[x.p]:P[Q]; tip.innerHTML=x?`${E(x.n)}<small>${E(st.p==null?p.full+T.comma:'')}${x.d?T.done:T.st[x.st]}${T.comma}${T.work(x)}</small>`:`${E(p.full)}<small>${T.openOf(p.items.filter(todo).length,p.items.length)}</small>`; const tw=tip.offsetWidth;tip.style.transform=`translate(${Math.min(e.clientX+16,w-tw-10)}px,${Math.min(e.clientY+18,h-70)}px)`;tip.classList.add('on')} else tip.classList.remove('on') };
  cv.addEventListener('pointerdown',e=>{dn={x:e.clientX,y:e.clientY,t:performance.now(),n:(dn?.n||0)+1,m:0};if(flight&&!intro){flight=null;ct.enabled=true}skipIntro();cv.classList.add('drag');tip.classList.remove('on');wake()});
  cv.addEventListener('pointermove',e=>{ if(dn){dn.m=Math.max(dn.m,Math.hypot(e.clientX-dn.x,e.clientY-dn.y))} else hint(e); wake()});
  const upf=e=>{const d=dn;dn=null;cv.classList.remove('drag'); if(!d||e.type==='pointercancel'||d.m>(e.pointerType==='touch'?10:5)||performance.now()-d.t>650||d.n>1)return; const a=pick(e.clientX,e.clientY,e.pointerType==='touch'); hov=hovp=-1; tip.classList.remove('on'); if(a.i>=0)openItem(a.i);else if(a.p>=0)openProj(a.p);else if(st.i!=null)up()};
  cv.addEventListener('pointerup',upf); cv.addEventListener('pointercancel',upf); cv.addEventListener('pointerleave',()=>{if(!dn){tip.classList.remove('on');if(hov>=0||hovp>=0){hov=hovp=-1;retarget()}}}); cv.addEventListener('wheel',()=>{if(flight&&!intro){flight=null;ct.enabled=true}wake()},{passive:true});

  // ---------- frame
  let awake=0,lastT=performance.now(),slow=0,frames=0,skip=false; const wake=()=>{awake=performance.now()};
  function resize(){ w=innerWidth;h=innerHeight;R.setPixelRatio(DPR);R.setSize(w,h,false);cam.aspect=w/h;[tox,toy]=off(free());view(tox,toy);HB=[...document.querySelectorAll('#hud>*,#tools,#time')].map(e=>e.getBoundingClientRect()).filter(b=>b.width).map(b=>[b.left-4,b.top-4,b.right+4,b.bottom+4]);pool.forEach(size);labT=0;wake()}
  function view(x,y){ox=x;oy=y;cam.setViewOffset(w,h,x,y,w,h);cam.updateProjectionMatrix();pxs=h/2/Math.tan(FOV*Math.PI/360)}
  let rs; addEventListener('resize',()=>{resize();clearTimeout(rs);rs=setTimeout(()=>{if(st.p!=null)layoutBloom(P[st.p]);if(!intro)fly(pose(),500);retarget()},180)});
  function step(n){ const dt=Math.min(.05,(n-lastT)/1000);lastT=n;U.time.value=reduce?0:n/1000;
    if(flight){const f=flight,t=clamp((n-f.t0)/f.ms,0,1),k=ease(t); ct.target.lerpVectors(f.a,f.b,k); const d=f.dir0.clone().lerp(f.dir1,k).normalize(),D=Math.exp(mix(Math.log(f.d0),Math.log(f.d1),k))+Math.sin(Math.PI*k)*f.hop; cam.position.copy(ct.target).addScaledVector(d,D); view(mix(f.ox0,tox,k),mix(f.oy0,toy,k)); if(t>=1){flight=null;ct.enabled=true;labT=0} cam.lookAt(ct.target);wake()} else ct.update();
    const cd=cam.position.distanceTo(ct.target); cam.near=clamp(cd*.02,.5,40); cam.updateProjectionMatrix(); cam.updateMatrixWorld();
    let mv=0; const bob=reduce?0:1; for(let i=0;i<N;i++){const o=i*11,k=reduce?1:1-Math.exp(-dt*sp[i]*(st.t<END?2.2:1)); for(let j=0;j<10;j++){const d=tgt[o+j]-cur[o+j]; if(d!==0){cur[o+j]=Math.abs(d)<1e-4?tgt[o+j]:cur[o+j]+d*k; if(j<4&&Math.abs(d)>.05)mv++}} const r=cur[o+3],b=bob*Math.sin(U.time.value*.9+ph[i]*40)*Math.min(1.4,r*.07); aP.setXYZW(i,cur[o],cur[o+1]+b,cur[o+2],r);aC.setXYZ(i,cur[o+4],cur[o+5],cur[o+6]);aF.setXYZW(i,cur[o+7],cur[o+8],cur[o+9],ph[i])} aP.needsUpdate=aC.needsUpdate=aF.needsUpdate=true;
    for(let k=0;k<K;k++){const o=k*7,e=reduce?1:1-Math.exp(-dt*sspd[k]*(st.t<END?2:1));for(let j=0;j<7;j++)scur[o+j]+=(stg[o+j]-scur[o+j])*e;sP.setXYZW(k,scur[o],scur[o+1],scur[o+2],scur[o+3]);sF.setXYZ(k,scur[o+4],scur[o+5],scur[o+6])} sP.needsUpdate=sF.needsUpdate=true; if(mv)wake();
    const q=reduce?1:1-Math.exp(-dt*4); LU.base.value+=(lineT-LU.base.value)*q; LU.hot.value+=((st.lines&&(st.p!=null||hovp>=0)?1:0)-LU.hot.value)*q; own.color.copy(C.green).lerp(U.bg.value,st.p!=null?.8:st.mode==='all'||st.t<END?0:.55);redm.color.copy(C.red).lerp(U.bg.value,st.p!=null?.8:st.mode==='all'||st.t<END?0:.55); own.visible=redm.visible=st.lines; dots.material.uniforms.on.value+=((st.p!=null?.25:st.mode==='all'||st.t<END?1:.5)-dots.material.uniforms.on.value)*q; dots.material.uniforms.px.value=pxs*DPR; grid.material.opacity=mix(grid.material.opacity,st.p!=null?.1:.42,q);
    if(st.i!=null){const o=st.i*11;ring.visible=true;ring.position.set(aP.getX(st.i),aP.getY(st.i),aP.getZ(st.i));ring.quaternion.copy(cam.quaternion);ring.scale.setScalar(cur[o+3]);ring.material.color.copy(U.ink.value);ring.material.opacity+=(.85-ring.material.opacity)*q}else{ring.visible=false;ring.material.opacity=0}
    const cull=n-labT>(flight?90:140); if(cull)labT=n; place(cull); R.render(sc,cam) }
  function loop(n){ requestAnimationFrame(loop); if(document.hidden)return; frames++; const idle=n-awake>5000; if(idle&&frames%(reduce?30:2))return; const d=n-lastT; if(!idle&&d>30&&d<200&&n-born>4000){if(++slow>40&&DPR>1){DPR=Math.max(1,DPR-.5);slow=0;resize()}}else if(slow>0)slow-=.5; step(n) }
  function theme(){ const s=getComputedStyle(document.documentElement),g=n=>s.getPropertyValue(n).trim(),dk=matchMedia('(prefers-color-scheme:dark)').matches&&document.documentElement.dataset.theme!=='light'||document.documentElement.dataset.theme==='dark'; U.dark.value=dk?1:0; U.bg.value.set(g('--bg')); U.ink.value.set(g('--ink')); U.ghost.value.set(dk?'#3a4043':'#d9dee6'); C.blue.set(g('--blue'));C.open.set(g('--open'));C.grey.set(g('--grey'));C.green.set(g('--green'));C.red.set(g('--red')); LU.cols.value[2].set(dk?'#d5dadd':'#26313d');LU.cols.value[3].set(dk?'#7c868c':'#8d99a6'); grid.material.color.set(dk?'#4a5053':'#c4c9cc'); sc.background=U.bg.value.clone(); if(st)retarget(); wake() }
  // ---------- opening: the year grows from the front view, then the camera walks round it
  let intro=null; const skipIntro=()=>{if(intro){const f=intro;intro=null;f()}};
  async function introRun(cb){ const a=homePose(0,.02); a.dist*=1.02; cam.position.copy(posOf(a)); ct.target.copy(a.tar); ct.enabled=false; const t0=performance.now(),D=5200; const e=homePose(); await new Promise(r=>{ intro=r; (function f(){ if(!intro)return; const n=performance.now()-t0; cb(END*ease(clamp(n/D*.98+.02,0,1))); if(n<D)requestAnimationFrame(f); else skipIntro() })(); setTimeout(()=>{if(intro)fly(e,3600)},1700) }); cb(END); ct.enabled=!flight }
  theme(); resize(); { const q=homePose(); cam.position.copy(posOf(q)); ct.target.copy(q.tar) } retarget(); labels(); const born=performance.now(); wake(); requestAnimationFrame(loop);
  cv.addEventListener('webglcontextlost',e=>{e.preventDefault();location.reload()});
  self.__scene={cam,ct,cur,tgt,pick,project:i=>{const o=i*11;return pr(cur[o],cur[o+1],cur[o+2])},projectP:k=>pr(P[k].x,P[k].y,P[k].z),radius:k=>P[k].r,busy:()=>!!flight||!!intro,bench:n=>{const t=performance.now();for(let i=0;i<n;i++)step(t+i*16);return (performance.now()-t)/n},info:()=>R.info.render,labels:()=>pool.filter(o=>o.on).map(o=>o.e.textContent)};
  return {set,home:()=>{fly(homePose(),1100);wake()},theme,skip:skipIntro,intro:introRun};
}
return create;
})();
