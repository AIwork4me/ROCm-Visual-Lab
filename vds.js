const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)]
let data,p,busy=false,library=false,saving=Promise.resolve(),dirty={},timer,choice,raw=false,tab=0
const esc=s=>String(s??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('"','&quot;').replaceAll('>','&gt;')
const btn=(a,t,cls='',val='',disable=false)=>`<button data-action="${a}" data-value="${esc(val)}" class="${cls}" ${disable?'disabled':''}>${esc(t)}</button>`
const detail=(title,body)=>`<details><summary>${esc(title)}</summary>${body}</details>`
const pre=x=>`<pre>${esc(typeof x==='string'?x:JSON.stringify(x,null,2))}</pre>`
const area=(k,v,rows=4)=>`<textarea id="${k}" aria-label="${k}" rows="${rows}">${esc(v)}</textarea>`
const audio=(id,listen=false)=>`<audio controls preload="metadata" src="/audio/${id}?listen=${listen}"></audio>`
const row=(s)=>`<div class="row line">${s}</div>`
const field=(k,t,v)=>`<label>${esc(t)} <input id="${k}" value="${esc(v)}"></label>`
const check=(k,t,v)=>`<label><input type="checkbox" id="${k}" ${v?'checked':''}> ${esc(t)}</label>`
const select=(k,opts,v)=>`<select id="${k}" aria-label="${k}">${opts.map((t,i)=>`<option value="${i}" ${i===v?'selected':''}>${esc(t)}</option>`).join('')}</select>`
function error(e){$('#alert').textContent=e.message||e}
async function post(q,url='/do'){
 const r=await fetch(url,{method:'POST',headers:{'x-vds':'1'},body:url==='/do'?JSON.stringify({...q,voice:p.id}):q})
 const v=await r.json()
 if(!r.ok)throw Error(v.error||'操作失败')
 return v
}
function flush(){
 clearTimeout(timer)
 if(Object.keys(dirty).length){
 const fields=dirty;dirty={}
 saving=saving.catch(()=>{}).then(async()=>{await post({action:'edit',fields});await read();if($('#preview'))$('#preview').textContent=data.preview;if($('#savehint'))$('#savehint').textContent='草稿已保存'})
 }
 return saving
}
function edit(fields){Object.assign(dirty,fields);clearTimeout(timer);timer=setTimeout(()=>flush().catch(error),300)}
async function read(){
 const r=await fetch('/state');data=await r.json();p=data.p;busy=data.job.state==='RUNNING'
}
async function refresh(){
 await read();render()
}
function showJob(){
 const j=data.job
 $('#job').innerHTML=busy?row(`<b>${esc(j.message)} · 完成 ${j.done}/${j.keys.length} · ${Math.floor(j.elapsed)} 秒</b>`+btn('cancel','安全取消'))+'<small>当前合成结束后停止。已完成的声音可以试听。</small>':j.state==='FAILED'||j.state==='CANCELLED'?row(esc(j.message)+btn('retry','重试下一项'))+'<small>已保留完成的录音。请检查模型和 GPU 可用内存后重试。</small>'+detail('技术日志',pre(j.log)):''
}
setInterval(async()=>{
 if(!busy)return
 try{const n=data.job.done;await read();if(!busy||n!==data.job.done)render();else showJob()}catch(e){error(e)}
},1200)
const titles=['你希望听到怎样的声音？','哪一个声音最打动你？','让这位讲解者陪伴你更久。','换一段文字，还是熟悉的声音吗？','你的声音候选已经保存，还需要完成以下验证。']
const hints=['描述讲解者的年龄感、音色、语言和表达风格。我们将使用同一段文案，为你创造多个候选声音。','先听完每个候选，再选择你最愿意长期听的那一位。试听副本只调整响度，固化时使用原音。','我们将使用你选定的声音作为参考，让她以后也能够朗读新的内容。','先对比原音和新稿，听完再评价。遇到错读时，展开术语清单即可修正。','确认名称、用途和听审记录。你随时可以保存草稿，稍后再回来。']
function footer(a,t,disabled=false){
 return `<footer>${p.step>1?btn('step','← 上一步','',p.step-1):''}${btn('save','保存草稿','link')}<small id="savehint"></small>${btn(a,t,'primary end','',busy||disabled)}</footer>`
}
function prepare(k){
 return data.models[k]?'':`<div class="notice warning">${k} 尚未准备。${k==='Base'?'前两步可继续。':''}需约 4.6 GB，剩余 ${(data.free/1e9).toFixed(1)} GB。${btn('prepare','准备模型','',k)}${detail('模型位置',pre(data.cache))}</div>`
}
function setup(){
 const c=p.params
 const num=(k)=>`<input type="number" aria-label="${k}" step="any" id="${k}" value="${c[k]}">`
 return prepare('VoiceDesign')+prepare('Base')+
 `<small>从描述到可复用声音，共五步。你只需要描述、试听、确认。其他操作由工具完成。</small>
 ${row('<strong>声音描述 · Voice Description</strong><div>'+btn('example','使用 F01 示例','link')+btn('file','导入文本','link','description')+btn('clear','清空','link')+'</div>')}
 ${area('description',p.description,5)}
 ${row('<strong>试听文案 · Text</strong>'+btn('file','导入文本','link','text'))}
 ${area('text',p.text,3)}
 <div class="cols"><div><b>Temperature · 变化程度</b>
 ${row('<input aria-label="变化程度" id="range" type="range" min=".05" max="2" step=".01" value="'+c.temperature+'">'+num('temperature')+btn('reset','恢复默认','link'))}
 <small>较高通常带来更多变化，较低通常更集中，不能保证固定音色。</small></div>
 <div><b>Seed · 随机种子</b>${row(select('mode',['自动生成（推荐）','指定 Seed'],p.seed===null?0:1)+`<input type="number" aria-label="Seed" id="seed" value="${p.seed??0}" ${p.seed===null?'hidden':''}>`)}
 <small id="seeds"></small><small>有助于复现相同条件下的实验，不能保证换稿后仍是同一位讲解者。</small></div></div>
 ${row('发音词典 · '+esc(p.dictionary.version||'自定义')+btn('file','导入已确认词典','link','dictionary'))}
 ${detail('预览实际朗读文本','<pre id="preview">'+esc(data.preview)+'</pre>')}
 ${detail('高级设置与运行详情',`<div class="grid"><label>候选数 ${select('count',[1,2,3,4,5],p.count-1)}</label><label>Language <select id="language">${['Auto','Chinese','English','Japanese','Korean','French','Spanish','German','Italian','Portuguese','Russian'].map(x=>`<option ${x===c.language?'selected':''}>${x}</option>`).join('')}</select></label>
 ${check('do_sample','Talker Sampling',c.do_sample)}${check('subtalker_dosample','SubTalker Sampling',c.subtalker_dosample)}
 ${['top_k','top_p','repetition_penalty','subtalker_top_k','subtalker_top_p','subtalker_temperature'].map(k=>`<label>${k} ${num(k)}</label>`).join('')}</div>`+pre({models:data.revs,gpu:data.hardware,defaults:data.defaults})+pre(data.job.log||''))}
 ${footer('design','生成 '+p.count+' 个候选声音')}`
}
function seeds(){
 $('#seed').hidden=$('#mode').value==='0'
 const n=+$('#count').value+1
 $('#seeds').textContent=$('#seed').hidden?'':Array.from({length:n},(_,i)=>(+$('#seed').value+i)%4294967296).join(' / ')
 $('[data-action=design]').textContent='生成 '+n+' 个候选声音'
}
function cast(){
 return row('<b>'+p.candidates.length+' 个候选</b>'+btn('raw',raw?'当前为原音 · 切换等响度':'当前为等响度 · 切换原音','link'))+p.candidates.map((r,i)=>`<section class="card ${choice===r.id?'selected':''}"><div class="row"><b class="letter">${i<26?String.fromCharCode(65+i):i+1}</b><strong>候选 ${i+1}<small>${r.seconds.toFixed(2)} 秒</small></strong></div>
 ${audio(r.id,!raw&&!!r.listen)}${btn('pick',choice===r.id?'已选择 ✓':'我喜欢这个声音','',''+r.id)}
 ${r.listen?'':'未生成等响度副本，播放原音'}${detail('反馈与生成详情',field('note'+i,'简短反馈',p.feedback[r.id])+btn('repeat','复现此候选','',r.id)+pre(r))}</section>`).join('')+
 `<div class="buttons">${btn('more','生成更多候选')+btn('step','调整描述','link',1)}</div>`+footer('choose','选定并继续',!choice)
}
function render(){
 const s=p.step
 $('#alert').textContent=''
 $('nav').innerHTML=['描述声音','试听选角','固定身份','新稿验证','保存声音'].map((t,i)=>`<button data-action="step" data-value="${i+1}" class="${i+1===s&&!library?'active':''}" ${i>0&&!p.candidates.length||i>1&&!p.selected||i>2&&!p.identity?'disabled':''}><b>${i+1}</b>${t}</button>`).join('')
 showJob()
 if(!p.candidates.some(v=>v.id===choice))choice=p.selected
 $('article').innerHTML=library?voices():`<div class="eyebrow">第 ${s} 步 / 共 5 步</div><h1>${s===5&&data.ready?'你的专属讲解者已经准备好了。':titles[s-1]}</h1><p>${hints[s-1]}</p>`+[setup,cast,fix,review,finish][s-1]()
 if(s===1&&!library)seeds()
 if(busy)$$('article button,article input,article textarea,article select,nav button,#library').forEach(el=>el.disabled=true)
}
document.addEventListener('play',e=>$$('audio').forEach(x=>{if(x!==e.target)x.pause()}),true)
document.addEventListener('input',e=>{
 const el=e.target,k=el.id
 if(['description','text','name','transcript','purpose','notes','custom'].includes(k))edit({[k]:el.value})
 if(k.startsWith('note')&&k!=='notes'){p.feedback[p.candidates[+k.slice(4)].id]=el.value;edit({feedback:p.feedback})}
 if(k==='range')$('#temperature').value=el.value
 if(k==='temperature')$('#range').value=el.value
 if(k==='range'||k in p.params||['mode','seed','count'].includes(k)){
 seeds()
 const params={...p.params}
 for(const key of Object.keys(params)){
 const x=$('#'+key)
 if(x)params[key]=x.type==='checkbox'?x.checked:x.type==='number'?+x.value:x.value
 }
 edit({params,count:+$('#count').value+1,seed:$('#seed').hidden?null:+$('#seed').value})
 }
 if(p.step>=4)reviewInput(el)
})
function file(k){
 const f=document.createElement('input');f.type='file';f.accept=k==='identity'?'.zip':k==='dictionary'?'.json':'.txt,.md'
 f.onchange=async()=>{try{
 const bytes=await f.files[0].arrayBuffer()
 if(k==='identity'){await post(bytes,'/import');library=false;return refresh()}
 const v=new TextDecoder('utf-8',{fatal:true}).decode(bytes)
 if(k==='dictionary'){await post({action:'dictionary',raw:v});return refresh()}
 $('#'+k).value=v;edit({[k]:v});await flush()
 }catch(e){error(e)}}
 f.click()
}
let sending=false
$('#library').onclick=async()=>{try{await flush();library=!library;render()}catch(e){error(e)}}
document.addEventListener('click',async e=>{
 const b=e.target.closest('[data-action]');if(!b||sending)return
 const a=b.dataset.action,v=b.dataset.value
 sending=true
 try{
 $('#alert').textContent=''
 if(a==='reset'){$('#temperature').value=data.defaults.temperature;return $('#temperature').dispatchEvent(new Event('input',{bubbles:true}))}
 if(a==='example'||a==='clear'){$('#description').value=a==='example'?data.example.description:'';edit({description:$('#description').value});return}
 await flush()
 if(a==='file')return file(v)
 if(a==='save'){$('#savehint').textContent='草稿已保存';return}
 if(a==='pick'){choice=v;return render()}
 if(a==='raw'){raw=!raw;return render()}
 if(a==='prepare'&&!confirm('从 Hugging Face 下载约 4.6 GB 的模型文件？'))return
 if(a==='choose'&&!confirm('已完整试听并选择这段声音？'))return
 let q={action:a,id:a==='choose'?choice:v,step:+v,kind:v}
 if(p.step>=3||library)q=await extraAction(q,v)
 if(!q)return
 await post(q)
 library=a==='archive'
 await refresh();window.scrollTo(0,0)
 }catch(e){error(e)}finally{sending=false}
})

function fix(){} function review(){} function finish(){} function voices(){} function extraAction(q){return q} function reviewInput(){} refresh().catch(error)
