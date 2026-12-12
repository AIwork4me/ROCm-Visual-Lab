(()=>{
// S06 • RDNA 3, Wave32. Operand rows/columns and interleaved outputs follow AMD ISA.
const ink='#f5f6ff',dim='#aec0d8',blue='#72afff',mint='#52edcd',red='#ff6c66',gold='#ffce64'
const seq=(n,f)=>Array.from({length:n},(_,i)=>f(i)).join('')
const clamp=x=>Math.max(0,Math.min(1,x)), ease=x=>clamp(x)**2*(3-2*clamp(x))
const mix=(a,b,t)=>a+(b-a)*t
const esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
const rect=(x,y,w,h,c,r=6,o=1)=>`<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${c}" opacity="${o}"/>`
const path=(d,c,w=3,o=1)=>`<path d="${d}" stroke="${c}" stroke-width="${w}" fill="none" opacity="${o}" stroke-linecap="round" stroke-linejoin="round"/>`
const label=(x,y,t,s,c=ink)=>`<text x="${x}" y="${y}" text-anchor="middle" font-size="${s}" font-weight="700" fill="${c}">${esc(t)}</text>`
const obj=(action,svg)=>`<g data-object="${action}" opacity="1">${svg}</g>`
const pill=(x,y,w,t,c,size=44)=>rect(x-w/2,y-53,w,106,c,24)+label(x,y+size*.35,t,size,'#0b1524')
const colors=[blue,mint,red,gold]
function pair(x,y,s){
  return rect(x,y,s,s/2,blue,3)+rect(x,y+s*.52,s,s/2,mint,3)
}
function illustration(n,b,beats){
  const index=beats.indexOf(b), accent=colors[index]
  const events=beats.flatMap(x=>x.events)
  const event=id=>events.find(e=>e.action===id)
  const [a,l,w,g,m,r,z]=['matrix.highlight','fragment.load','wave.expand','wave.group','matrix_core.activate','result.accumulate','clock.warn']
  const on=k=>n>=event(k).trigger
  const p=k=>ease((n-event(k).trigger)/event(k).duration)
  const phase=(from,to)=>clamp((n-from)/Math.max(1,to-from))
  const step=phase(b.start,b.end)
  const first=beats[0],second=beats[1],third=beats[2],last=beats[3]
  let s=`<defs><radialGradient id="wash"><stop stop-color="#182f49"/><stop offset="1" stop-color="#091323"/></radialGradient>
    <pattern id="dots" width="36" height="36" patternUnits="userSpaceOnUse"><circle cx="3" cy="3" r="2" fill="#394d67"/></pattern></defs>`
  s+=rect(0,0,1080,1920,'url(#wash)')+rect(0,0,1080,1920,'url(#dots)',0,.36)
  s+=label(516,175,'RDNA 3    /    WAVE32     •     数学示意',40,dim)
  s+=label(516,285,['一格结果怎么算？','谁拿到同一份数据？','32 个线程，一起算','结果怎样拼回来？'][index],72)
  s+=seq(4,i=>rect(102+210*i,344,196,9,'#304660')+rect(102+210*i,344,196*(i<index?1:i===index?step:0),9,colors[i]))
  // Row 0 of A and column 0 of B remain the visual thread throughout.
  if(!on(m)){
    const expand=ease(phase(first.start+(first.voiceEnd-first.start)*.44,event(l).trigger))
    const zoom=on(w)?p(w):0
    for(let j=0;j<2;j++){
      const x=j?573:131,c=j?mint:blue
      const top=mix(532,516,zoom),size=mix(310,292,zoom)
      s+=label(x+size/2,top-48,j?'B  ·  第 0 列':'A  ·  第 0 行',46,c)
      if(expand<.96){
        s+=seq(4,i=>{
          const active=(j?i%2:i>>1)===0
          const pos=i%2,row=i>>1,d=mix(167,64,expand)
          return rect(x+pos*d,top+row*d,d-10,d-10,c,16,active&&on(a)?1:.23)+
            (expand<.4?label(x+pos*d+d/2-4,top+(row+.64)*d,(j?[3,1,4,2]:[1,2,0,3])[i],72,active&&on(a)?'#081629':ink):'')
        })
      }
      if(expand>.08){
        const d=size/16
        s+=seq(256,i=>{
          const hot=(j?i%16:i>>4)===0
          return rect(x+i%16*d,top+(i>>4)*d,d-2,d-2,c,2,(hot?1:.25)*expand)
        })
      }
      if(on(a))s+=obj(a,path(j?`M${x-10} ${top-10}v${size+20}`:`M${x-10} ${top-10}h${size+20}`,ink,7))
    }
    if(!on(l)){
      s+=label(516,1015,expand<.5?'2 × 2  小例子':'16 × 16 × 16  指令形状',53,ink)
      if(!on(a))s+=label(516,1210,'取第一行和第一列',48,dim)
      if(on(a)){
        s+=pill(516,1200,448,'BF16 输入',blue,52)
        s+=label(516,1360,expand<.5?'取一行，配一列':'每行、每列各 16 个数',46,dim)
      }
    }else{
      const load=p(l)
      const u=phase(event(w).trigger,event(g).trigger)
      const lanes=on(w)?Math.floor(15*ease(u*1.12)):0
      let stream=''
      for(let j=0;j<2;j++){
        for(let h=0;h<2;h++)stream+=seq(16,i=>{
          const t=ease(load*1.6-i*.035)
          const x=j?573:131+i*19,y=j?532+i*19:532
          return rect(mix(x,130+i*48,t),mix(y,944+h*189+j*40,t),mix(18,41,t),mix(18,33,t),j?mint:blue,5,1-zoom)
        })
      }
      if(zoom<.5&&load>.85)stream+=label(515,912,'Lane 0',43)+label(515,1110,'Lane 16',43)
      s+=obj(l,stream)
      if(on(w)){
        let grid=seq(16,i=>{
          const x=124+49*i
          return seq(2,h=>{
            const t=ease(u*1.55-i*.035)
            return pair(mix(124,x,t),953+h*156,42)+
              ([0,5,10,15].includes(i)&&i<=lanes?label(x+21,1056+h*156,i+h*16,40):'')
          })
        })
        s+=obj(w,grid)
      }
      if(on(g)){
        const d=22+60*p(g)
        s+=obj(g,path(`M112 925h-18v${235+d}h18 M913 925h18v${235+d}h-18`,mint,7)+label(516,1352,'1 个 Wavefront',56,mint))
      }else s+=label(516,1340,on(w)?'上下配对 · 输入相同':'复制到两组寄存器',48,mint)
    }
  }else if(!on(r)){
    const q=phase(event(m).trigger,third.end)
    const flow=p(m)
    s+=obj(m,pill(516,505,390,'WMMA',red,68))
    s+=seq(32,i=>{
      const t=ease(flow*1.6-i%16*.035)
      return pair(mix(124+i%16*49,320+i%16*24,t),mix(953+(i>>4)*156,570+(i>>4)*27,t),mix(42,20,t))
    })
    if(flow>.6){
      s+=label(516,724,'小例子  ·  加上初值 5',46,dim)
      const move=ease((q-.20)*4)
      for(let i=0;i<2;i++){
        const x=315+i*405
        s+=pill(x-96,884,116,i+1,blue,61)+label(x,906,'×',56)+
           pill(x+96,884,116,i+3,mint,61)
        const v=ease((q-.24-i*.16)*6)
        if(v>0)s+=path(`M${x} 958v${v*55}`,gold,6)+
          label(mix(x,426+180*i,move),1026+78*v,i===0?'3':'8',78,gold)
      }
      if(q>.52)s+=label(516,1104,'+',61)
      if(q>.64)s+=label(516,1256,'5 + 3 + 8 = 16',76,gold)
      if(q>.78)s+=label(516,1374,'扩展至 16 × 16 × 16',48)
    }
  }else{
    const q=phase(event(r).trigger,last.end)
    const t=p(r)
    s+=obj(r,label(516,485,'FP32  ·  16 × 16 输出',52,gold)+seq(256,i=>{
      const row=i>>4,col=i%16
      const f=ease(1.6*t-col*.025-(row>>1)*.027)
      return rect(mix(106+col*52,244+col*34,f),mix((row%2?1060:570)+(row>>1)*27,565+row*34,f),
        mix(46,30,f),mix(23,30,f),gold,4,(row%2)?.6:1)
    }))
    if(q<.4){
      s+=label(516,1230,'Lane 0–15  →  偶数行',46,gold)+label(516,1316,'Lane 16–31  →  奇数行',46,gold)
    }else{
      const f=ease((q-.4)*4)
      s+=label(516,1192,'沿 K 分块  ·  接着累加',44,dim)
      s+=seq(2,i=>seq(16,k=>rect(249+i*276+k*16,1216,13,20,i?mint:gold,2,i&&k/16>f?.2:1)))
      s+=pill(290,1314,192,'16',gold,60)+label(438,1334,'+',52)+pill(mix(794,576,f),1314,170,'6',mint,60)
      if(f===1)s+=label(796,1337,'= 22',62,gold)
    }
    if(on(z)){
      const angle=(n-event(z).trigger)/48000*3
      s+=obj(z,`<circle cx="863" cy="646" r="54" stroke="${red}" stroke-width="8" fill="#0c1725"/>`+
        path(`M863 610V646l${36*Math.sin(angle)} ${-36*Math.cos(angle)}`,ink,7))
    }
  }
  return s
}
function captions(text){
  // Only split between words or CJK glyphs. Keep technical tokens together.
  const parts=text.match(/[A-Za-z0-9_]+|./gu)||[]
  const weight=t=>[...t].reduce((a,c)=>a+(c===' '?.34:c.charCodeAt(0)<128?.65:1),0)
  let lines=['']
  for(const tok of parts){
    if(weight(lines.at(-1)+tok)>15)lines.push('')
    lines[lines.length-1]+=tok
  }
  if(lines.length>2)throw Error('字幕过长，请分句')
  if(lines.length===2){
    let best=Infinity
    for(let i=1;i<parts.length;i++){
      const a=parts.slice(0,i).join('').trim(),b=parts.slice(i).join('').trim()
      const cost=Math.abs(weight(a)-weight(b))+(/^[，。！？下]/.test(b)?9:0)+(/[，。！？]/.test(a.at(-1))?-3:0)
      if(cost<best&&Math.max(weight(a),weight(b))<=15){lines=[a,b];best=cost}
    }
  }
  return rect(88,1410,856,154,'#1e3550',30)+lines.map((l,i)=>label(516,lines.length===1?1505:1471+i*65,l,52)).join('')
}
window.renderAt=function(seconds){
  const T=window.timeline
  const n=Math.max(0,Math.min(T.samples-1,Math.round(seconds*T.rate)))
  const b=T.beats.find(v=>v.start<=n&&n<v.end+v.pad)
  const scene=T.beats.filter(v=>v.scene.id===b.scene.id)
  const sub=b.subs.find(s=>s.start<=n&&n<s.end)
  const svg=document.querySelector('#frame')
  svg.innerHTML=illustration(n,b,scene)+(sub?captions(sub.text):'')
  const states={}
  for(const e of scene.flatMap(v=>v.events)){
    const objects=[...svg.querySelectorAll('[data-object]')].filter(x=>x.dataset.object===e.action)
    states[e.id]=objects.some(x=>+x.getAttribute('opacity')>0&&x.getBBox().width>0)?'visible':'off'
  }
  return {states,subtitle:sub?.text||'',beat:b.id}
}

})()
