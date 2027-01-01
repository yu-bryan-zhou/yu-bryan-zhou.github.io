/* gv.js : generation-verification chart as a loop. GV.svg(t, option) -> SVG string. Color schemes in PAL, flat colors only; hollow = not solvable yet, solid = verified and solvable. Times in seconds. */
const GV=(()=>{
const T=18,X0=29,LH=15;
const PT={diet:[.275,.925],essay:[.335,.835],code:[.41,.515],math:[.637,.745],tests:[.41,.175],lean:[.637,.175],per:[.167,.172],real:[.838,.842],site:[.838,.175]};
const C={ink:'#eceef1',mut:'#aab3be',dim:'#87909b',mark:'#5d6671',bg:'#111316',blue:'#8dbbf5'};
const K={ctx:.3,code:[.8,1.2,2.2],math:[2.3,2.7,3.8],per:4.9,ours:[6.1,7,7.6,9.2],end:17.2},KF={ctx:.2,code:[.6,1,2.2],math:[.6,1,2.2],per:3.4,ours:[4.6,5.5,6.1,7.7],end:15.2};
const cl=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),E=x=>x<.5?4*x*x*x:1-Math.pow(-2*x+2,3)/2,sg=(t,a,b)=>E(cl((t-a)/(b-a))),lin=(t,a,b)=>cl((t-a)/(b-a));
const hex=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)),mix=(a,b,u)=>{const A=hex(a),B=hex(b);return '#'+A.map((v,i)=>Math.round(v+(B[i]-v)*u).toString(16).padStart(2,'0')).join('')};
// color schemes. p: perception, q: other tasks (u = height on the verify axis, side = above / on / below the diagonal, ok = verified)
const RA=['#58c9a6','#e6b85c','#e67a5b'],ramp=v=>{const u=cl((v-.2)/.66);return u<.5?mix(RA[0],RA[1],u*2):mix(RA[1],RA[2],u*2-1)},GO='#8d97a3';
const PAL={side:{p:(u,sd)=>sd<0?RA[0]:sd>0?RA[2]:C.ink,q:(u,sd)=>mix(sd<0?RA[0]:sd>0?RA[2]:C.mut,'#5a626d',.35),end:RA[0],split:1,ground:1}};
const n=v=>v.toFixed(1);
function text(x,y,L,o={}){return `<g opacity="${(o.o??1).toFixed(3)}">`+L.map((q,j)=>`<text x="${n(x)}" y="${n(y+j*(o.lh||LH))}" fill="${o.c||C.ink}" font-size="${o.s||12.5}" font-weight="${o.w||500}" text-anchor="${o.a||'start'}">${q}</text>`).join('')+'</g>'}
function check(x,y,r,c,o=1,s=1){r*=s;return r<=.2?'':`<g opacity="${o.toFixed(3)}"><circle cx="${n(x)}" cy="${n(y)}" r="${n(r)}" fill="${c}"/><path d="M${n(x-r*.45)},${n(y+r*.03)} l${n(r*.32)},${n(r*.34)} l${n(r*.56)},${n(-r*.68)}" fill="none" stroke="${C.bg}" stroke-width="${n(r*.24)}" stroke-linecap="round" stroke-linejoin="round"/></g>`}
const pop=u=>u<=0?0:u>=1?1:1+2.2*Math.pow(u-1,3)+1.2*Math.pow(u-1,2);
// one drawing per shape: wide (chart over a row of photos), middle (chart beside a column of photos), narrow (small screens)
function mk(VW,W,H,wide,one=wide){const Y0=H+(H<400?26:32),VH=Y0+38,px=p=>X0+W*p[0],py=p=>Y0-H*p[1],Tt=Y0-H*1.005,dg=x=>Y0-(x-X0)*(Y0-Tt)/W,Q=Object.fromEntries(Object.entries(PT).map(([k,p])=>[k,[px(one?p:[{code:.37,tests:.37,diet:.335}[k]??p[0]]),py(p)]]));
function svg(t,o={}){
 const i=o.id||'g',b=[],k=o.fast?KF:K,TP=o.fast?16:T,EN=k.end;t=((t%TP)+TP)%TP;
 const out=1-sg(t,EN,EN+.6),z=(a,d=.45)=>sg(t,a,a+d),done=[k.code[2],k.math[2],k.ours[3]],land=done.map((a,g)=>sg(t,a-.15,a+(g===2?1.5:1))*out);
 const Z=PAL.side,hu=y=>(Y0-y)/H,sd=(x,y)=>{const d=dg(x)-y;return Math.abs(d)<7?0:d>0?1:-1},col=(g,x,y,ok)=>(g?Z.p:Z.q)(hu(y),sd(x,y),ok),END=Z.end;
 const line=(gid,g,x,ya,yb,yp)=>{if(!Z.grad&&!Z.split&&!(Z.box&&g))return col(g,x,yb,true);const S=[];if(Z.grad)for(let j=0;j<=6;j++){const y=ya+(yb-ya)*j/6;S.push([j/6,col(g,x,y,true)])}else{const m=cl(((Z.split?dg(x):yp)-ya)/(yb-ya)),a=Z.split?(m>0?Z.p&&(g?Z.p:Z.q)(0,1):null):col(g,x,ya,false),e=(g?Z.p:Z.q)(0,-1,true);if(a&&m>0)S.push([0,a],[m,a]);S.push([m,e],[1,e])}
  b.push(`<linearGradient id="${gid}" gradientUnits="userSpaceOnUse" x1="${n(x)}" x2="${n(x)}" y1="${n(ya)}" y2="${n(yb)}">${S.map(([u,c])=>`<stop offset="${u.toFixed(3)}" stop-color="${c}"/>`).join('')}</linearGradient>`);return `url(#${gid})`};
 // other tasks: a little brighter while their step runs, then background
 const act=g=>g===2?1:1-.28*sg(t,k.per-.2,k.per+.5),tx=g=>mix(C.dim,C.mut,1-sg(t,k.per-.2,k.per+.5));
 b.push(`<defs><clipPath id="${i}z"><path d="M${X0},${Y0} L${X0+W},${n(Tt)} V${Y0} z"/></clipPath></defs>`);
 // ground: one flat tone for the easy-to-verify area; with o.fill a flat blue tone grows out of our verifier
 if(o.area)b.push(`<path d="M${X0},${Y0} L${X0+W},${n(Tt)} V${Y0} z" fill="#191d22"/>`);
 if(o.fill&&land[2]>0)b.push(`<g clip-path="url(#${i}z)"><circle cx="${n(Q.site[0])}" cy="${n(Q.site[1])}" r="${n(620*lin(t,done[2],done[2]+1.1))}" fill="${mix(C.bg,END,.17)}" opacity="${out.toFixed(3)}"/></g>`);
 if(Z.ground)b.push(`<path d="M${X0},${Y0} L${X0+W},${n(Tt)} V${Y0} z" fill="${mix(C.bg,RA[0],.085)}"/><path d="M${X0},${Y0} L${X0+W},${n(Tt)} H${X0} z" fill="${mix(C.bg,RA[2],.06)}"/>`);
 b.push(`<path d="M${X0},${n(Tt)} V${Y0} H${X0+W}" fill="none" stroke="#6f7986" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/><line x1="${X0+3}" y1="${Y0-3}" x2="${X0+W}" y2="${n(Tt)}" stroke="${C.mut}" stroke-opacity="${o.climb?.4:.75}" stroke-width="1.8" stroke-dasharray=".1 6" stroke-linecap="round"/>`);
 if(Z.axis){b.push(`<linearGradient id="${i}ax" gradientUnits="userSpaceOnUse" x1="0" x2="0" y1="${Y0}" y2="${n(Tt)}">${RA.map((c,j)=>`<stop offset="${j/2}" stop-color="${c}"/>`).join('')}</linearGradient><rect x="${X0-2.5}" y="${n(Tt)}" width="5" height="${n(Y0-Tt)}" rx="1" fill="url(#${i}ax)"/>`)}
 const an=-Math.atan2(Y0-Tt,W)*180/Math.PI,mx=X0+W*.505;b.push(`<text transform="translate(${n(mx)} ${n(Y0-H*.505+25)}) rotate(${n(an)})" fill="${C.dim}" font-size="14" font-weight="600" text-anchor="middle"><tspan x="0">Equally Hard to</tspan><tspan x="0" dy="16.5">Generate and Verify</tspan></text>`);
 const ax=(y,q,a)=>`<text transform="translate(${X0-10.5} ${n(y)}) rotate(-90)" fill="${C.mut}" font-size="16" font-weight="600" text-anchor="${a}">${q}</text>`;
 b.push(ax(Y0,'Easy to Verify','start'),ax(Tt+1,'Hard to Verify','end'),text(X0,Y0+22.5,['Easy to Generate'],{c:C.mut,w:600,s:16}),text(X0+W,Y0+22.5,['Hard to Generate'],{c:C.mut,w:600,s:16,a:'end'}));
 
 // tasks without a verifier stay hollow and dim
 const c0=z(k.ctx)*out;[['diet','Design a Cancer Vaccine',-11,'end'],['essay','Write a Good Book',-11,'end']].forEach(([q,s,d,a])=>b.push(`<circle cx="${n(Q[q][0])}" cy="${n(Q[q][1])}" r="4.8" fill="${C.bg}" stroke="${col(0,Q[q][0],Q[q][1],false)}" stroke-width="2" opacity="${c0.toFixed(3)}"/>`,text(Q[q][0]+d,Q[q][1]+4,[s],{c:C.dim,a,o:c0})));
 const drop=(p,q,g,key,id,a)=>{const [r0,s0,e0]=key,[x,y1]=Q[p],y2=Q[q][1],R=g?11:8,rr=g?7:5.2,u=sg(t,s0,e0),A=z(r0)*out,c1=col(g,x,y1,false),c2=col(g,x,y2,true),ln=line(i+'l'+id,g,x,y1,y2,Y0-H*.6),w=g?3.4:1.9,op=act(g);if(A<=0)return;
  const arrow=(ye,head,o1)=>{if(ye-y1-rr-3<3)return;const h=g?7.5:5;b.push(`<g opacity="${(o1*out).toFixed(3)}" fill="none" stroke="${ln}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"><line x1="${n(x)}" y1="${n(y1+rr+3)}" x2="${n(x+.01)}" y2="${n(ye)}"/></g>${head?`<path d="M${n(x-h)},${n(ye-h)} L${n(x)},${n(ye)} L${n(x+h)},${n(ye-h)}" fill="none" stroke="${c2}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round" opacity="${(o1*out).toFixed(3)}"/>`:''}`)};
  if(o.travel){const ym=y1+(y2-y1)*u,r=rr+(R-rr)*u,cm=col(g,x,ym,Z.box&&g?ym>Y0-H*.6:u>.5),f=sg(t,s0+.15*(e0-s0),e0);if(u>0){arrow(o.ring?Math.min(ym-r-1,y2-R-(g?11:9)):ym-r-1,0,op*.8);b.push(`<circle cx="${n(x)}" cy="${n(y1)}" r="${rr}" fill="${C.bg}" stroke="${c1}" stroke-width="1.6" stroke-dasharray="2.6 2.6" opacity="${(A*op).toFixed(3)}"/>`)}
   if(u<1){const yy=ym+r-2*r*f;b.push(`<clipPath id="${i}f${id}"><rect x="${n(x-r)}" y="${n(yy)}" width="${n(2*r)}" height="${n(2*r)}"/></clipPath><circle cx="${n(x)}" cy="${n(ym)}" r="${n(r)}" fill="${C.bg}" opacity="${A.toFixed(3)}"/><circle cx="${n(x)}" cy="${n(ym)}" r="${n(r)}" fill="${cm}" clip-path="url(#${i}f${id})" opacity="${(A*op).toFixed(3)}"/><circle cx="${n(x)}" cy="${n(ym)}" r="${n(r)}" fill="none" stroke="${cm}" stroke-width="${g?3:2.1}" opacity="${(A*op).toFixed(3)}"/>`)}else b.push(check(x,y2,R,c2,op*out,1))}
  else{if(u>0)arrow(y1+rr+3+(y2-R-6-(o.ring?(g?8:6.5):0)-y1-rr-3)*u,1,op);b.push(`<circle cx="${n(x)}" cy="${n(y1)}" r="${rr}" fill="${C.bg}" stroke="${c1}" stroke-width="${g?3:2.1}" opacity="${(A*op).toFixed(3)}"/>`,check(x,y2,R,c2,op*out,pop(lin(t,e0-.08,e0+.4))))}
  if(o.ring&&u>=1){const v=sg(t,e0+.2,e0+(g?2.4:1.3)),r=R+(g?6.5:5),L=2*Math.PI*r;b.push(`<circle cx="${n(x)}" cy="${n(y2)}" r="${n(r)}" fill="none" stroke="${C.mark}" stroke-opacity=".5" stroke-width="${g?3.4:2.4}" opacity="${out.toFixed(3)}"/><circle cx="${n(x)}" cy="${n(y2)}" r="${n(r)}" fill="none" stroke="${c2}" stroke-width="${g?3.4:2.4}" stroke-dasharray="${n(L*v)} ${n(L)}" transform="rotate(-90 ${n(x)} ${n(y2)})" opacity="${(op*out).toFixed(3)}"/>`)}
  a(x,y1,y2,A,z(e0-.1)*out)};
 const og=o.ring?5:0;
 drop('code','tests',0,k.code,'c',(x,y1,y2,a,l)=>{b.push(text(x-13,y1+4,['Agentic Coding'],{a:'end',o:a,c:tx(0)}),text(x,y2+28.5+og,['Software Test','Cases (TB4.1)'],{a:'middle',c:tx(0),s:12,o:l}))});
 drop('math','lean',0,k.math,'m',(x,y1,y2,a,l)=>{b.push(text(x-13,y1+4,['Theorem Proving'],{a:'end',o:a,c:tx(0)}),text(x,y2+28.5+og,['Lean','Verification'],{a:'middle',c:tx(0),s:12,o:l}))});
 // existing perception tasks: one blue dot on the diagonal
 {const a=z(k.per)*out,[x,y]=Q.per;if(a>0)b.push(`<circle cx="${n(x)}" cy="${n(y)}" r="9" fill="${C.bg}" opacity="${a.toFixed(3)}"/><circle cx="${n(x)}" cy="${n(y)}" r="6.8" fill="${Z.box||Z.split?(Z.split?C.ink:END):col(1,x,y,true)}" opacity="${a.toFixed(3)}"/>`,text(X0+9,y-(wide?41:one?60:77),['Existing Perception Tasks','VQA, Grounding, etc.'],{w:700,o:a}))}
 // our task
 {const [r0,pl,s0,e0]=k.ours,[x,y1]=Q.real,yp=Y0-H*.6;
  if(o.climb){const u=sg(t,r0-.9,r0+.35);if(u>0){const [xa,ya]=Q.per,xb=xa+(x-xa)*u,yb=ya+(y1-ya)*u,tail=1-sg(t,s0,s0+1)*.6;if(Z.grad)b.push(`<linearGradient id="${i}cl" gradientUnits="userSpaceOnUse" x1="${n(xa)}" y1="${n(ya)}" x2="${n(x)}" y2="${n(y1)}">${[0,1,2,3,4].map(j=>`<stop offset="${j/4}" stop-color="${col(1,0,ya+(y1-ya)*j/4,true)}"/>`).join('')}</linearGradient>`);b.push(`<line x1="${n(xa)}" y1="${n(ya)}" x2="${n(xb)}" y2="${n(yb)}" stroke="${Z.grad?`url(#${i}cl)`:Z.box?col(1,xb,yb,false):col(1,xb,yb,true)}" stroke-width="2.4" stroke-linecap="round" opacity="${(tail*out*.8).toFixed(3)}"/>`);if(u<1)b.push(`<circle cx="${n(xb)}" cy="${n(yb)}" r="6.8" fill="${col(1,xb,yb,!Z.box)}" opacity="${out.toFixed(3)}"/>`)}}
  if(o.link){const u=z(r0+.2,.6)*out;if(u>0)b.push(`<path d="M${n(x+10)},${n(y1)} H${n(x+10+(VW+16-x-10)*u)}" fill="none" stroke="${END}" stroke-width="1.8" stroke-linecap="round"/>`)}
  drop('real','site',2,[r0+(o.climb?.3:0),s0,e0],'o',(x,y1,y2,a,l)=>{b.push(text(x-19,y1-18,['Precise Complex Scene','Reconstruction'],{a:'end',w:700,s:13.2,lh:16,o:a}),text(x,y2+(wide?30:28.5)+og,wide||one?['Sparsely Annotated','Hidden Measurements']:['Sparsely Annotated','Hidden','Measurements'],{a:'middle',w:700,c:END,o:l}))});
  const a=z(pl,.5)*out,bc=Z.box?END:col(1,x,yp,true);if(a>0)b.push(`<rect x="${n(x-66)}" y="${n(yp-22)}" width="132" height="44" rx="9" fill="${C.bg}" stroke="${bc}" stroke-width="1.5" opacity="${a.toFixed(3)}"/>`,text(x,yp-4,['Privileged On-Site','Physical Access'],{a:'middle',w:600,s:12.2,c:bc,o:a}))}
 const top=Tt-.7,bot=Y0+27;  // the drawing fills its box: top of the plot and bottom of the axis labels line up with the photos
 return `<svg viewBox="5 ${n(top)} ${VW-5} ${n(bot-top)}" role="img" aria-label="How hard a task is to generate against how hard it is to verify. Coding and mathematics get a verifier and become solvable at scale; existing perception tasks stay on the diagonal; scene reconstruction from video becomes easy to verify, and so solvable at scale, through on-site measurements">${b.join('')}</svg>`}
return svg}
const GE={w:mk(934,904,358.4,1),m:mk(640,608,477.7,0,1),f:mk(672,640,481.6,0,1),n:mk(564,534,426.4,0)},svg=(t,o={})=>GE[o.geo||'w'](t,o);
const len=o=>o&&o.fast?16:T;
return {svg,len,T,K,C}})();

