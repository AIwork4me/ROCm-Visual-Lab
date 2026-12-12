const $=s=>document.getElementById(s), A=$('audio'), FPS=30, R=48000
let D,T,O,focusId,subId,previous,stopAt,loopBeat,busy=false
let historyStack=[]
const now=()=>Math.min(T.samples-1,Math.round(A.currentTime*R))
const allEvents=()=>T.beats.flatMap(b=>b.events)
const current=()=>T.beats.find(b=>b.start<=now()&&now()<b.end+b.pad)
const selected=()=>allEvents().find(e=>e.id===focusId)
const owner=()=>T.beats.find(b=>b.events.includes(selected()))
const subItem=()=>owner().subs.find(s=>s.id===subId)||owner().subs[0]
const ms=n=>Math.round(n/48)
const fmt=n=>(n/R).toFixed(3)+'s'
const makeButton=(node,text,fn,cls='')=>{
  let btn=document.createElement('button')
  btn.textContent=text;btn.onclick=fn;btn.className=cls;node.append(btn)
}
async function request(action,extra={}){
  const res=await fetch('/project/'+action,{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({revision:D.revision,o:O,...extra})})
  if(!res.ok)throw Error(await res.text())
  return res.json()
}
function install(t){
  window.timeline=T=t
  if(!selected())focusId=allEvents()[0].id
  $('events').replaceChildren(...allEvents().map(e=>new Option(e.id+'　'+e.cue,e.id)))
  $('issues').replaceChildren()
  for(let msg of T.issues){
    const id=msg.split(' ')[0]
    makeButton($('issues'),msg,()=>{
      const b=T.beats.find(b=>id.startsWith(b.id))
      choose(b.events.find(e=>e.id===id)?.id||b.events[0].id)
      if(b.subs.some(s=>s.id===id)){subId=id;panel();seek(subItem().start)}
    },msg.includes('待确认')?'':'bad')
  }
  for(const v of allEvents()){
    if(v.trigger>=0&&v.trigger<T.samples&&renderAt(v.trigger/R).states[v.id]!=='visible')
      makeButton($('issues'),v.id+' 触发时未显示',()=>choose(v.id),'bad')
  }
  previous=null;panel();draw();update()
}
function panel(){
  const e=selected(),b=owner(),s=subItem()
  $('events').value=e.id
  $('meta').textContent=`${e.action} · ${e.strategy} · ${e.source}　episode.md:${e.line} / animation.js:${D.locations[e.action]}　锚点 ${fmt(e.cueSample)}　预期 ${ms(e.expected)}ms　计划 ${fmt(e.trigger)}　偏差 ${ms(e.offset-e.expected)}ms`
  $('subs').replaceChildren(...b.subs.map(v=>new Option(b.id+' · '+v.text+'　(相对 Beat)',v.id)))
  $('subs').value=s.id
  for(const k of ['offset','duration','at','until'])$(k).value=ms((k in e?e:s)[k])
}
function update(){
  const n=now(),b=current(),e=selected()
  const state=renderAt(n/R);if($('safe').checked)checkBounds()
  $('now').textContent=`${fmt(n)} / ${fmt(T.samples)}　F${Math.floor(n/1600)}　${n} smp`
  $('head').style.left=n/T.samples*100+'%'
  $('observed').textContent=e.cue+'  /  SVG '+state.states[e.id]+'　·　'+b.events.map(x=>x.action+' '+state.states[x.id]).join('　')
  $('sub').textContent='字幕　'+(state.subtitle||'—')
  if(b!==previous){
    previous=b
    $('beat').textContent=b.id+'　'+b.title
    $('text').textContent=b.text
    $('spoken').textContent='B　'+b.variants.dict.spec.spoken_text+'　'+b.variants.dict.spec.replacements.map(h=>h[1]+' → '+h[2]).join(' · ')
    $('ab').replaceChildren()
    for(const [v,title] of [['raw','A 原文'],['dict','B 词典']]){
      makeButton($('ab'),'▷ '+title,()=>{
        A.pause();$('audition').src='/'+b.variants[v].path;$('audition').play()
      })
      makeButton($('ab'),b.variant===v?'已选':'选用',()=>edit(b.id,{variant:v},true),b.variant===v?'active':'')
    }
  }
}
function seek(n,pause=true){
  if(pause){A.pause();stopAt=null}
  A.currentTime=Math.max(0,Math.min(T.samples-1,n))/R;update()
}
function choose(id){focusId=id;subId=null;panel();seek(selected().cueSample);draw()
  $('scroll').scrollLeft=$('rail').clientWidth*now()/T.samples-$('scroll').clientWidth*.4
}
function tick(){
  if(A.paused)return
  if(stopAt!=null&&now()>=stopAt){seek(stopAt);return}
  if(loopBeat&&now()>=loopBeat.end)seek(loopBeat.start,false)
  update()
  requestAnimationFrame(tick)
}
A.onplay=()=>{$('audition').pause();$('play').textContent='Ⅱ 暂停';requestAnimationFrame(tick)}
A.onpause=()=>{$('play').textContent='▶ 播放';update()}
A.onseeked=update
$('play').onclick=()=>{stopAt=null;loopBeat=$('loop').checked?current():null;A.paused?A.play():A.pause()}
$('loop').onchange=()=>loopBeat=$('loop').checked?current():null
$('rate').onchange=()=>{A.playbackRate=+$('rate').value;update()}
$('prev').onclick=()=>seek((Math.floor(now()/1600)-1)*1600)
$('next').onclick=()=>seek(Math.min(T.samples-1600,(Math.floor(now()/1600)+1)*1600))
$('safe').onchange=()=>safeArea()
$('events').onchange=()=>choose($('events').value)
$('subs').onchange=()=>{subId=$('subs').value;panel();seek(subItem().start)}
$('locate').onclick=()=>seek(selected().trigger)
$('cue').onclick=()=>{loopBeat=null;seek(selected().cueSample-R);stopAt=selected().cueSample+2*R;A.play()}
$('verify').onclick=()=>{
  if(now()<owner().start||now()>=owner().voiceEnd)return
  if(confirm('已听审该术语，确认在当前采样点开始？'))edit(focusId,{anchor:now()-owner().start,verified:true})
}
function edit(id,delta,commit=false){
  if(commit&&JSON.stringify(D.o)!==JSON.stringify(O)){ $('progress').textContent='切换版本前请先保存时机调整';return }
  if(busy)return
  historyStack.push(structuredClone(O))
  const item=id===focusId?selected():subItem()
  O[id]={...O[id],binding:item.binding,...delta}
  if(commit)O[id]=delta
  act(commit?'save':'preview')
}
for(const k of ['offset','duration','at','until'])$(k).onchange=()=>{
  const item=k in selected()?selected():subItem()
  edit(item.id,{[k]:Math.round(48*Number($(k).value))})
}
$('undo').onclick=()=>{if(!busy&&historyStack.length){O=historyStack.pop();act('preview')}}
$('reset').onclick=()=>{if(!busy){historyStack.push(structuredClone(O));delete O[focusId];delete O[subItem().id];act('preview')}}
$('save').onclick=()=>act('save')
$('regen').onclick=()=>act('regenerate',{name:current().id+'.'+current().variant})
$('export').onclick=()=>act('export')
$('movie').onclick=()=>{A.pause();let v=document.querySelector('video');v.src='/movie';document.querySelector('dialog').showModal();v.play()}
document.querySelector('dialog').onclose=()=>document.querySelector('video').pause()
$('close').onclick=()=>document.querySelector('dialog').close()
async function act(action,extra){
  if(busy)return
  busy=true;A.pause()
  $('progress').textContent=action+' …'
  try{
    if(action==='preview'){
      install(await request(action));$('status').textContent='未保存 · STALE';$('movie').disabled=true
    }else{
      if(action==='export'||action==='regenerate'){
        if(JSON.stringify(D.o)!==JSON.stringify(O))throw Error('请先保存调整')
      }
      const result=await request(action,extra)
      if(result.started)await watch(action)
      else init(result)
    }
    $('progress').textContent=action+' ✓　PENDING_HUMAN'
  }catch(err){$('progress').textContent=err.message+' · 可重试'}
  finally{busy=false}
}

function draw(){
  const canvas=$('tracks'),ctx=canvas.getContext('2d'),width=canvas.width=$('rail').clientWidth
  canvas.height=190
  const x=n=>n/T.samples*width
  ctx.font='12px Microsoft YaHei'
  function block(row,start,end,color,text){
    const y=row*38+3,w=x(end-start)-2
    if(w<=0)return
    ctx.fillStyle=color;ctx.fillRect(x(start),y,w,32)
    ctx.fillStyle='white'
    ctx.save();ctx.beginPath();ctx.rect(x(start),y,w,32);ctx.clip();ctx.fillText(text,x(start)+5,y+21);ctx.restore()
  }
  for(const b of T.beats){
    block(0,b.start,b.end,'#2a4465',b.id+'　'+b.title+'　待审　'+fmt(b.start))
    block(1,b.voiceEnd,b.end,'#39404c','停顿')
    for(const s of b.subs)block(4,s.start,s.end,'#455175',s.text)
    for(const e of b.events){
      const bad=Math.abs(e.offset-e.expected)>14400
      block(3,e.trigger,e.trigger+e.duration,bad?'#dc495a':'#276961',e.action)
      ctx.fillStyle='#f9cf72';ctx.fillRect(x(e.cueSample)-3,78,3,32)
      ctx.fillStyle=bad?'#ff5464':focusId===e.id?'#fff':'#62dfd6'
      ctx.fillRect(x(e.trigger),78,4,32)
      ctx.fillText(e.cue+' '+ms(e.offset)+'ms',x(e.trigger)+7,100)
    }
  }
  ctx.fillStyle='#5de4c7'
  D.wave.forEach(([lo,hi],i)=>ctx.fillRect(x(i*480),57-hi/1900,Math.max(1,x(480)),Math.max(.6,(hi-lo)/1900)))
}
const canvas=$('tracks')
function scrub(e){
  const n=(e.clientX-canvas.getBoundingClientRect().left)/canvas.width*T.samples
  if(e.type==='pointerdown'&&e.offsetY>=76&&e.offsetY<152){
    const near=allEvents().find(v=>n>=Math.min(v.cueSample,v.trigger)-8000&&n<=v.trigger+v.duration)
    if(near){choose(near.id);return}
  }
  if(e.type==='pointerdown'&&e.offsetY>=152){
    const b=T.beats.find(b=>b.start<=n&&n<b.end)
    if(b){focusId=b.events[0].id;subId=b.subs.find(s=>s.start<=n&&n<s.end)?.id;panel()}
  }
  seek(n)
}
canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);scrub(e)}
canvas.onpointermove=e=>{if(e.buttons)scrub(e)}
function zoom(k){
  $('zoom').value=k;$('rail').style.width=k*100+'%';draw()
  $('scroll').scrollLeft=now()/T.samples*canvas.width-$('scroll').clientWidth/2
}
$('zoom').oninput=()=>zoom(+$('zoom').value)
$('fit').onclick=()=>zoom(1)
$('zoomBeat').onclick=()=>{const b=current();zoom(T.samples/(b.end-b.start));$('scroll').scrollLeft=b.start/T.samples*canvas.width}
window.onresize=()=>{if(T)draw()}
function init(data){
  const last=T?now():0
  loopBeat=null;stopAt=null
  if(!T||T.pcm_sha256!==data.t.pcm_sha256){
    A.src='/audio/master.wav?v='+data.t.pcm_sha256
    A.onloadedmetadata=()=>seek(last)
  }
  D=data;O=structuredClone(D.o);historyStack=[]
  $('status').textContent=D.status
  $('movie').disabled=D.status!=='MP4 草稿'
  install(D.t);showVersion()
}
