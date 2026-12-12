/* Trusted S06 artwork. Scene-local clock. Every frame rebuilt from input. */
const ink='#f1f6ff', dim='#91a6c2', blue='#639fff', mint='#47e3d1', red='#ff525c', gold='#ffcd64'
const seq=(n,f)=>Array.from({length:n},(_,i)=>f(i)).join('')
const clamp=x=>Math.max(0,Math.min(1,x))
const ease=x=>clamp(x)**2*(3-2*clamp(x))
const mix=(a,b,t)=>a+(b-a)*t
const esc=s=>s.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
const rect=(x,y,w,h,c,r=6,o=1)=>`<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${c}" opacity="${o}"/>`
const path=(d,c,w=3,o=1)=>`<path d="${d}" stroke="${c}" stroke-width="${w}" fill="none" opacity="${o}" stroke-linecap="round"/>`
const label=(x,y,t,size,c=ink,a='middle',weight=700)=>`<text x="${x}" y="${y}" text-anchor="${a}" font-size="${size}" font-weight="${weight}" fill="${c}">${esc(t)}</text>`
const group=(x,y,s,inner,o=1)=>`<g transform="translate(${x} ${y}) scale(${s})" opacity="${o}">${inner}</g>`
const layers=(action,on,svg)=>`<g data-object="${action}" opacity="${on?1:0}">${svg}</g>`
function tile(x,y,step,c,light,axis,phase){
  return group(x,y,1,seq(256,i=>{
    const a=i%16,b=i>>4,hot=(axis?a:b)===phase
    return rect(a*step,b*step,step-2,step-2,hot?ink:c,2,hot?1:(.25+.65*((a*3+b*7)%13)/12)*light)
  }))
}
function artwork(t,b,scene){
  const events=scene.flatMap(v=>v.events)
  const event=k=>events.find(v=>v.action===k)
  const dt=k=>t-event(k).trigger
  const p=k=>ease(dt(k)/event(k).duration)
  const on=k=>dt(k)>=0
  const a='matrix.highlight',l='fragment.load',w='wave.expand',g='wave.group'
  const m='matrix_core.activate',r='result.accumulate',z='clock.warn'
  const clock=(t-b.sceneStart)/48000
  const glow=.5+.5*Math.sin(clock*4)
  const idx=scene.indexOf(b)
  const step=(t-b.start)/(b.end-b.start)
  const phase=on(m)?Math.floor(dt(m)/10000)%16:on(a)&&!on(l)?Math.floor(dt(a)/11000)%16:-1
  let out=`<defs><pattern id="mesh" width="54" height="54" patternUnits="userSpaceOnUse"><path d="M0 54V0H54" stroke="#203047" fill="none" stroke-width="2"/></pattern><radialGradient id="bg"><stop stop-color="#162840"/><stop offset="1" stop-color="#080f1f"/></radialGradient></defs>`
  out+=rect(0,0,1080,1920,'url(#bg)',0)+rect(0,0,1080,1920,'url(#mesh)',0,.36)
  out+=path("M92 142h17l13 -28 16 42 14 -26h24",mint,7)+label(198,149,'ROCm   /   VISUAL LAB',28,ink,'start')
  out+=label(988,149,'RDNA 3    •    06',28,dim,'end')
  out+=label(90,265,'WMMA 到底是怎么工作的？',65,ink,'start')
  out+=seq(4,i=>rect(92+226*i,316,214,7,'#2c415c')+rect(92+226*i,316,214*(i<idx?1:i===idx?step:0),7,[blue,mint,red,gold][i]))
  out+=label(92,404,'0'+(idx+1)+'    /    '+b.title,42,[blue,mint,red,gold][idx],'start')
  out+=label(978,402,['BF16','Wave32','16 × 16 × 16','FP32'][idx],38,dim,'end')
  for(let j=0;j<2;j++){
    const x=j?624:187,c=j?mint:blue
    out+=tile(x,492,17,c,on(a)?1:.5,j,phase)
    out+=label(x+135,816,j?'B':'A',42,c)
    out+=layers(a,on(a),path(`M${x-16} 519v-43h43 M${x+243} 778h43v-43`,c,7))
    out+=path(`M${x+135} 840v76`,c,3,on(l)&&!on(w)?.4:0)
    for(let i=0;i<16;i++){
      const f=clamp((dt(l)/event(l).duration-i*.028)*1.75)
      const u=on(w)?1:f
      const ex=156+i*48,ey=937+j*55
      out+=layers(l,on(l),rect(mix(x+i*17,ex,ease(u)),mix(738,ey,ease(u)),mix(14,42,u),mix(14,20,u),c,5,.85))
    }
  }
  out+=label(540,652,'×',65,dim)

  out+=seq(32,i=>{
    const j=i>>4,x=156+(i%16)*48,y=937+j*55
    const c=j?mint:blue
    const k=clamp(.05+(dt(w)/event(w).duration-i*.017)*2.2)
    const q=clamp((dt(m)/event(m).duration-i*.009)*1.4)
    return rect(x,y+23,42,19,'#203550')+layers(w,on(w),rect(x,y+23,42*k,19,j?blue:mint,4,.5+.45*Math.cos(i*.4-clock*3)**2))
      +path(`M${x+21} ${y+44}L${mix(x+21,540,q)} ${mix(y+44,1192,q)}`,c,2,.45*(1-p(r)))
  })
  out+=layers(w,on(w),label(540,889,'WAVE  /  '+Math.round(32*p(w))+'   LANES',32,mint))
  out+=layers(g,on(g),path('M136 914h-18v151h18 M936 914h18v151h-18',mint,6))
  if(!on(w))out+=label(540,893,'Lane   /   寄存器',38,on(l)?ink:dim)
  const coreY=mix(1260,1175,p(r))
  {
    out+=rect(278,coreY-84,524,168,'#243450',30)
    out+=layers(m,on(m),rect(278,coreY-84,524,168,red,30,.7+.24*glow)
      +seq(10,i=>rect(320+i*47,coreY-96,18,14,red,2)+rect(320+i*47,coreY+82,18,14,red,2)))
    out+=label(540,coreY+4,'WMMA',69,on(m)?ink:dim)
    out+=label(540,coreY+51,'MATRIX CORE',26,on(m)?ink:dim)
  }
  if(on(m)&&!on(r)){
    out+=group(540,1456,p(m),label(-232,0,'A',55,blue)+label(-152,0,'×',48)+label(-75,0,'B',55,mint)
      +label(0,0,'+',48)+label(76,0,'C',55,gold)+label(154,0,'=',48)+label(232,0,'D',55,gold))
  }
  out+=layers(r,on(r),group(540,1402,1,
    label(mix(-350,-295,p(r)),16,'+ C',49,gold)+path('M-209 0h65l-15 -14m15 14 -15 14',gold,5)
    +tile(-95,-95,12,gold,.3+.7*p(r),false,on(z)?-1:phase)+label(191,16,'D',54,gold)))
  out+=layers(z,on(z),group(861,1402,1,`<circle r="50" fill="none" stroke="${gold}" stroke-width="5"/>`+
    path('M0 -32V0l23 11',gold,5)))
  return out
}

window.renderAt=function(seconds){
  const T=window.timeline
  const t=Math.max(0,Math.min(T.samples-1,Math.round(seconds*T.rate)))
  const b=T.beats.find(v=>v.start<=t&&t<v.end+v.pad)
  const scene=T.beats.filter(v=>v.scene.id===b.scene.id)
  const sub=b.subs.find(s=>s.start<=t&&t<s.end)
  const svg=document.querySelector('#frame')
  svg.innerHTML=artwork(t,b,scene)+(sub?rect(64,1568,952,133,'#182a43',30)
    +label(540,1652,sub.text,sub.text.length>17?44:51):'')
    +label(540,1774,'协作示意   /   非逐寄存器映射',26,dim)
  const states={}
  for(const e of scene.flatMap(v=>v.events)){
    const objects=Array.from(svg.querySelectorAll('[data-object]')).filter(x=>x.dataset.object===e.action)
    states[e.id]=!objects.length?'missing':objects.some(x=>Number(x.getAttribute('opacity'))>0&&x.getBBox().width>0)?'visible':'off'
  }
  return {states,subtitle:sub?.text||'',beat:b.id}
}
