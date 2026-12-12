const task=$('task')
let lib,style='M40',timer
const getJSON=async path=>(await fetch(path)).json()
function tab(video){
  document.querySelectorAll('audio,video').forEach(a=>a.pause())
  $('videoPage').hidden=!video;$('voicePage').hidden=video
  $('production').classList.toggle('active',video);$('voices').classList.toggle('active',!video)
  if(video)draw()
}
$('voices').onclick=()=>tab(false)
$('production').onclick=()=>tab(true)
function safeArea(){
  $('zone').hidden=!$('safe').checked
  $('zone').style.inset='6% '+$('right').value+'% '+$('bottom').value+'% 7%'
  checkBounds()
}
function checkBounds(){
  const z=$('zone').getBoundingClientRect()
  const over=[...$('frame').querySelectorAll('text')].some(el=>{
    const b=el.getBoundingClientRect()
    return b.left<z.left||b.right>z.right||b.top<z.top||b.bottom>z.bottom
  })
  $('bounds').textContent=$('safe').checked?(over?'文字越界':'文字在区内'):''
}
$('platform').onchange=()=>{$('bottom').value=$('platform').value;safeArea()}
$('bottom').oninput=$('right').oninput=safeArea
$('mark').onclick=()=>{
  if(now()>=owner().start&&now()<owner().voiceEnd)edit(focusId,{anchor:now()-owner().start,verified:false})
}
function showVersion(){
  const p=D.selected
  $('match').textContent=(p.id?(p.id===D.profile.id?'声音一致':'声音不匹配 · STALE'):'未选声音')+
    (D.stage?' · 预览中':'')+(D.stale.length?' · '+D.stale.length+' 项旧调整待重审':'')
  $('versions').replaceChildren(...D.previous.slice().reverse().map(v=>new Option(v==='original'?'原始 S06':v,v)))
  $('full').disabled=!p.id
  $('profiles').replaceChildren(new Option('选择已保存的声音',''),...lib.profiles.map(v=>
    new Option(v.name+' · r'+v.revision+(v.status==='APPROVED'?'':' · 候选'),v.id+v.status)))
  $('profiles').value=p.id?p.id+p.status:''
}
function hold(){
  clearInterval(timer);$('hold').hidden=true
  task.textContent='预览暂停自动导出 · 可调整、保存，再点「导出草稿」'
}
$('hold').onclick=hold
async function watch(action){
  while(true){
    const j=await getJSON('/job')
    task.textContent=j.elapsed+' s　'+(j.message||'')
    if(j.state==='failed')throw Error(j.message)
    if(j.state!=='running')break
    await new Promise(r=>setTimeout(r,900))
  }
  lib=await getJSON('/voices')
  const data=await getJSON('/data')
  if(action==='full' || action==='resume'){
    const script=document.createElement('script')
    script.src='/animation.js?version='+data.version
    await new Promise((ok,fail)=>{script.onload=ok;script.onerror=fail;document.head.append(script)})
  }
  init(data)
  if(action==='audition')cards()
  if(action==='full'){
    tab(true)
    await document.fonts.ready
    if(A.readyState<1)await new Promise(resolve=>A.addEventListener('loadedmetadata',resolve,{once:true}))
    seek(0)
    let left=Math.ceil(A.duration)+5
    $('hold').hidden=false
    A.play().catch(()=>{task.textContent='自动播放被阻止 · 点击播放可暂停自动导出'})
    timer=setInterval(()=>{
      task.textContent='新 WAV 预览 · '+left+' 秒后自动导出'
      if(--left<=0){clearInterval(timer);$('hold').hidden=true;act('export')}
    },1000)
  }
}
$('videoPage').addEventListener('pointerdown',e=>{
  if(!$('hold').hidden&&e.target!==$('hold'))hold()
},true)
async function operation(action,q={}){
  if(busy)return
  busy=true;task.textContent='处理中…'
  try{
    const r=await request(action,q)
    if(r.started)await watch(action)
    else{
      lib=await getJSON('/voices');init(r);cards()
      task.textContent='已保存 · 不自动生成视频'
    }
  }catch(e){task.textContent=e.message+' · 可重试'}
  finally{busy=false}
}
$('profiles').onchange=()=>{
  let v=$('profiles').value
  if(v)operation('select',{uid:v.slice(0,16),approved:v.endsWith('APPROVED')})
}
$('full').onclick=()=>{
  if(JSON.stringify(O)!==JSON.stringify(D.o)){task.textContent='请先保存调整';return}
  operation('full')
}
$('compare').onclick=()=>{
  A.pause();const v=document.querySelector('video');v.src='/movie/'+$('versions').value
  document.querySelector('dialog').showModal();v.play()
}
$('restore').onclick=async()=>{
  if(confirm('切换到所选历史版本？当前未导出的修改会退出预览。')){
    await request('restore',{version:$('versions').value});location.reload()
  }
}
function audition(uid,all=false){
  operation('audition',{uid,all,style,description:$('desc').value,text:$('script').value,
    beat:$('source').value,dict:$('convert').checked})
}
$('one').onclick=()=>audition(null)
$('four').onclick=()=>audition(null,true)
$('script').oninput=async()=>{
  const text=$('script').value
  const [reading]=await request('spoken',{text,beat:$('source').value})
  if(text===$('script').value)$('reading').textContent='术语优化　'+reading
}
$('source').onchange=()=>{
  $('script').value=lib.beats[$('source').value]||lib.text;$('script').oninput()
}
function preset(id){
  style=id;$('desc').value=lib.presets[id]
  for(const btn of $('presets').children)btn.classList.toggle('active',btn.textContent.startsWith(id))
}
function cards(){
  $('cards').replaceChildren()
  for(const p of lib.candidates){
    const el=document.createElement('article')
    const line=(tag,text)=>{
      let node=document.createElement(tag);node.textContent=text;el.append(node);return node
    }
    line('strong',p.style+'　/　'+p.id.slice(0,6)+'　'+(lib.profiles.filter(x=>x.id===p.id).map(x=>x.name).join(' · ')||'待听审'))
    const detail=line('details','')
    detail.append(line('summary','查看描述及生成信息'),line('p',p.description+' · r'+p.revision))
    for(const r of [p.reference,...p.samples]){
      const ref=r===p.reference
      line('p',(ref?'VoiceDesign 参考':'Base · '+r.spec.variant)+'　'+r.seconds.toFixed(2)+' s　/　批次耗时 '+r.elapsed.toFixed(1)+' s')
      line('div',ref?p.ref_text:r.spec.display_text)
      if(!ref&&r.spec.display_text!==r.spec.spoken_text)line('small',r.spec.spoken_text)
      const a=line('audio','');a.controls=true;a.preload='metadata'
      a.src='/sample/'+p.id+'/'+r.path.split('/').pop()
      a.onplay=()=>document.querySelectorAll('audio').forEach(v=>{if(v!==a)v.pause()})
    }
    makeButton(el,'用此参考合成左侧文本',()=>audition(p.id))
    makeButton(el,'复制描述',()=>{style=p.style;$('desc').value=p.description})
    const row=line('p',''),name=document.createElement('input')
    name.placeholder='为声音命名';row.append(name)
    function freeze(approved){
      if(approved&&!confirm('已逐条试听并核对参考文本、Base 身份、自然度和发音，确认保存为正式声音？'))return
      operation('freeze',{uid:p.id,name:name.value,approved})
    }
    makeButton(row,'存为候选',()=>freeze(false))
    makeButton(row,'听审确认并保存',()=>freeze(true),'active')
    $('cards').append(el)
  }
}
async function boot(){
  lib=await getJSON('/voices')
  init(await getJSON('/data'))
  for(const [i,k] of Object.keys(lib.presets).entries())
    makeButton($('presets'),k+' '+['沉稳导师','好奇工程师','科学导师','科技讲解者'][i],()=>preset(k))
  preset(style)
  $('source').replaceChildren(new Option('统一试听',''),...Object.keys(lib.beats).map(k=>new Option(k,k)))
  $('source').onchange();cards()
  if((await getJSON('/job')).state==='running')await watch('resume')
}
boot()

