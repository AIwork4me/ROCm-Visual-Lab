const task=$('task')
let lib,style='M40',timer
const getJSON=async path=>{
  const res=await fetch(path)
  if(!res.ok)throw Error('读取失败 '+res.status)
  return res.json()
}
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
function voiceBusy(mode,uid){
  const running=Boolean(mode)
  const active=mode==='reuse'?document.querySelector('article[data-id="'+uid+'"] .reuse'):$(mode)
  for(const el of document.querySelectorAll('#voicePage button:not(#listenNew),#voicePage textarea,#voicePage select,#convert')){
    el.disabled=running
    if(el===active){
      el.dataset.idle??=el.textContent
      el.setAttribute('aria-busy','true')
      el.textContent='生成中…'
    }else if(el.dataset.idle){
      el.removeAttribute('aria-busy')
      el.textContent=el.dataset.idle
    }
  }
}
function voiceStatus(state,title,note='',j={}){
  const box=$('voiceStatus'),bar=$('voiceBar')
  box.hidden=false;box.dataset.state=state
  $('voiceStep').textContent=title
  $('voiceNote').textContent=note
  $('voiceElapsed').textContent=j.elapsed==null?'':Math.floor(j.elapsed/60)+' 分 '+Math.floor(j.elapsed%60)+' 秒'
  $('listenNew').hidden=state!=='done'
  bar.hidden=state==='failed'
  bar.max=j.steps||1
  if(state==='done')bar.value=bar.max
  else if(j.step>1)bar.value=j.step-1
  else bar.removeAttribute('value')
}
async function watchVoice(first){
  let j=first, misses=0
  while(true){
    try{
      j=await getJSON('/job')
      misses=0
    }catch(e){
      if(++misses>=5)throw Error('无法获取进度，任务可能仍在运行。请刷新页面检查。')
      voiceStatus('running','正在重新连接…','请勿重复提交',j)
      await new Promise(resolve=>setTimeout(resolve,1200))
      continue
    }
    if(j.action!=='audition'||j.start!==first.start)throw Error('任务状态已改变，请刷新查看候选。')
    if(j.state==='failed'){
      const note=j.message.replace(/^ValueError: /,'')+(j.gpu_error?'':' · 可重新生成')
      voiceStatus('failed',j.step?'第 '+j.step+' 步生成失败':'生成失败',note,j)
      task.textContent=j.gpu_error?'声音生成失败 · 请先恢复 GPU':'声音生成失败 · 可重试'
      return
    }
    if(j.state==='done')break
    const step=j.step?'第 '+j.step+' / '+j.steps+' 步':'准备中'
    task.textContent='声音生成中 · '+step+' · '+j.elapsed+' s'
    voiceStatus('running',step+'　'+j.message,'进度条按完成的步骤更新，每步耗时不同。',j)
    await new Promise(resolve=>setTimeout(resolve,900))
  }
  lib=await getJSON('/voices')
  cards()
  const targets=[...$('cards').children].filter(el=>j.results.includes(el.dataset.id))
  if(!targets.length)throw Error('候选列表未更新，请刷新后查看。')
  for(const el of targets)el.classList.add('fresh')
  $('listenNew').onclick=()=>{
    tab(false)
    const el=document.querySelector('article.fresh')
    el.scrollIntoView({block:'center'})
    const players=el.querySelectorAll('audio')
    players[j.mode==='reuse'?players.length-1:0].play()
  }
  task.textContent='声音生成完成 · '+j.elapsed+' s'
  voiceStatus('done',j.mode==='reuse'?'新试听已生成':'已生成 '+targets.length+' 个新候选',
    '已在右侧标出本次结果，可直接试听。',j)
}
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
  if(busy){task.textContent='已有任务在运行，请等待完成';return}
  busy=true;task.textContent='处理中…'
  const generating=action==='audition'
  if(generating){
    try{sessionStorage.setItem('voiceDraft',JSON.stringify(q))}catch{/* Storage may be disabled. */}
    voiceBusy(q.uid?'reuse':q.all?'four':'one',q.uid)
    voiceStatus('running','正在提交…')
    $('voiceStatus').scrollIntoView({block:'nearest'})
  }
  try{
    const r=await request(action,q)
    if(generating)await watchVoice(await getJSON('/job'))
    else if(r.started)await watch(action)
    else{
      lib=await getJSON('/voices');init(r);cards()
      task.textContent='已保存 · 不自动生成视频'
    }
  }catch(e){
    task.textContent=e.message+' · 可重试'
    if(generating)voiceStatus('failed','生成未完成',task.textContent)
  }finally{
    if(generating)voiceBusy()
    busy=false
  }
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
  if($('voiceStatus').dataset.state==='done')$('voiceStatus').hidden=true
  $('cards').replaceChildren()
  for(const p of lib.candidates){
    const el=document.createElement('article');el.dataset.id=p.id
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
    makeButton(el,'用此参考合成左侧文本',()=>audition(p.id),'reuse')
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
  let draft
  try{draft=JSON.parse(sessionStorage.getItem('voiceDraft'))}catch{/* No restorable draft. */}
  preset(draft?.style||style)
  $('source').replaceChildren(new Option('统一试听',''),...Object.keys(lib.beats).map(k=>new Option(k,k)))
  if(draft){
    $('desc').value=draft.description;$('source').value=draft.beat
    $('script').value=draft.text;$('convert').checked=draft.dict
    $('script').oninput()
  }else $('source').onchange()
  cards()
  const j=await getJSON('/job')
  if(j.state==='running'){
    busy=true
    try{
      if(j.action==='audition'){
        if(draft)tab(false)
        voiceBusy(j.mode,j.uid)
        await watchVoice(j)
      }else await watch('resume')
    }catch(e){
      task.textContent=e.message
      if(j.action==='audition')voiceStatus('failed','进度不可用',e.message)
    }finally{busy=false;voiceBusy()}
  }else voiceBusy()
}
boot()

