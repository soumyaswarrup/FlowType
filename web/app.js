'use strict'
const $=id=>document.getElementById(id)
const draft=$('draft'),mic=$('mic'),style=$('styleChoice'),lang=$('lang')
$('home').onclick=()=>show(0)
let cleared=''
let timeout,original='',recognition=null
function notify(message){
 $('toast').textContent=message
 clearTimeout(timeout)
 timeout=setTimeout(()=>$('toast').textContent='',2600)
}
function load(key){
 try{return JSON.parse(localStorage.getItem('flowtype-'+key))||[]}catch{return []}
}
let notes=load('history'),snippets=load('snippets')
function persist(key,data){
 try{localStorage.setItem('flowtype-'+key,JSON.stringify(data))}
 catch{notify('Storage unavailable. Copy your text instead.');return false}
 if(key==='history')notes=data
 else if(key==='rules')rules=data
 else snippets=data
 render()
 return true
}
const tabs=[...document.querySelectorAll('nav button')]
function show(i){
 if(recognition && i!==0){notify('Stop dictation first.');return}
 tabs.forEach((btn,n)=>btn.classList.toggle('active',n===i))
 document.querySelectorAll('section').forEach((el,n)=>el.hidden=n!==i)
 window.scrollTo(0,0)
}
tabs.forEach((b,i)=>b.onclick=()=>show(i))
$('all').onclick=()=>show(1)
function count(){
 const n=draft.value.match(/\S+/gu)?.length||0
 if(draft.value)cleared=''
 $('restore').hidden=!cleared||!!recognition
 $('clear').hidden=!$('restore').hidden
 $('count').textContent=n+' word'+(n===1?'':'s')
 for(const id of ['copy','save','clear'])$(id).disabled=!n||!!recognition
}
function setText(t){
 style.selectedIndex=0
 original=draft.value=t
 count()
}
draft.oninput=()=>{style.selectedIndex=0;original=draft.value;count()}
style.onchange=()=>{
 let t=original
 if(['Formal','Email','Document'].includes(style.value)&&t.trim()){
  t=t.trim().replace(/\bgonna\b/gi,'going to').replace(/\bpls\b/gi,'please').replace(/\basap\b/gi,'as soon as possible')
  t=t[0].toUpperCase()+t.slice(1)
  if(!/[.!?।]$/.test(t))t+='.'
 }
 if(['Casual','Chat'].includes(style.value))t=t.replace(/\bI am\b/g,"I'm").replace(/\bcannot\b/gi,"can't").replace(/\.$/,'')
 if(style.value==='Email')t=t.replace(/^((?:Hi|Hello|Dear) [^,\n]+,)\s*/i,'$1\n\n').replace(/\s+(Regards|Best regards|Thanks),\s*/i,'\n\n$1,\n')
 if(style.value==='Document')t=t.replace(/\s+new paragraph\s+/gi,'\n\n').replace(/\s+next item\s+/gi,'\n• ')
 draft.value=t
 count()
}
async function copy(text){
 try{await navigator.clipboard.writeText(text);notify('Copied')}
 catch{notify('Select the text and copy it manually.')}
}
$('copy').onclick=()=>copy(draft.value)
$('clear').onclick=()=>{cleared=draft.value;setText('');draft.focus()}
$('restore').onclick=()=>{setText(cleared);draft.focus()}
$('save').onclick=()=>{
 if(persist('history',[{time:Date.now(),text:draft.value},...notes]))notify('Saved on this device')
}
function element(parent,tag,text,cls=''){
 const e=document.createElement(tag)
 e.textContent=text;e.className=cls;parent.append(e);return e
}
function list(id,items,isSnippet=false){
 const root=$(id)
 root.replaceChildren()
 if(!items.length)element(root,'div',id==='historyList'&&$('search').value?'No matches.':isSnippet?'No snippets yet.':'Save a transcript to see it here.','note')
 for(const item of items){
  const card=element(root,'article','','card pad')
  const top=element(card,'div','','row')
  element(top,'strong',isSnippet?item.name:new Date(item.time).toLocaleString(),'small')
  const buttons=element(top,'div','','row')
  element(buttons,'button','Copy').onclick=()=>copy(item.text)
  element(buttons,'button',isSnippet?'Insert':'Open').onclick=()=>{
   if(recognition)return notify('Stop dictation first.')
   if(!isSnippet&&draft.value&&draft.value!==item.text&&!confirm('Replace your draft?'))return
   setText(isSnippet?[draft.value,item.text].filter(Boolean).join(' '):item.text)
   show(0);draft.focus()
  }
  if(id!=='recent')element(buttons,'button','Delete','danger').onclick=()=>{
   if(confirm('Delete this entry?'))persist(isSnippet?'snippets':'history',(isSnippet?snippets:notes).filter(x=>x!==item))
  }
  element(card,'div',item.text,'entry')
 }
}
function render(){
 activity();renderRules()
 list('recent',notes.slice(0,3))
 list('historyList',notes.filter(n=>n.text.toLowerCase().includes($('search').value.toLowerCase())))
 list('snips',snippets,true)
}
$('search').oninput=render
$('form').onsubmit=e=>{
 e.preventDefault()
 const name=$('name').value.trim().toLowerCase(),text=$('body').value
 if(!name||!text.trim())return notify('Enter a name and text.')
 if(snippets.some(s=>s.name===name)&&!confirm('Replace this snippet?'))return
 if(persist('snippets',[{name,text},...snippets.filter(s=>s.name!==name)]))e.target.reset()
}
let rules=load('rules')
function theme(dark){
 document.documentElement.classList.toggle('dark',dark)
 $('theme').innerHTML=dark?'<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><path d="M7 12a5 5 0 1 0 10 0 5 5 0 1 0-10 0M12 1v2m0 18v2M1 12h2m18 0h2M4 4l2 2m12 12 2 2M4 20l2-2M18 6l2-2"/></svg>':'<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><path d="M21 14A9 9 0 0 1 10 3a9 9 0 1 0 11 11Z"/></svg>'
 $('theme').title=dark?'Use light mode':'Use dark mode'
 try{localStorage.setItem('flowtype-dark',JSON.stringify(dark))}catch{}
}
theme(load('dark')===true)
$('theme').onclick=()=>theme(!document.documentElement.classList.contains('dark'))
$('example').onclick=()=>{if(!recognition){setText(draft.value+'\n\n');draft.focus()}}
$('custom').onclick=()=>{$('kind').value='Command';show(3)}
$('shortcut').onclick=()=>{show(2);$('name').value='signature';$('body').focus()}
lang.onchange=()=>{$('beta').hidden=lang.value!=='mix'}
$('rules').onsubmit=e=>{
 e.preventDefault()
 const key=$('heard').value.trim().toLowerCase(),value=$('written').value,kind=$('kind').value
 if(!key||!value.trim())return notify('Enter a phrase and text.')
 if(rules.some(x=>x.key===key)&&!confirm('Replace this rule?'))return
 if(persist('rules',[{key,value,kind},...rules.filter(x=>x.key!==key)]))e.target.reset()
}
function renderRules(){
 const root=$('savedRules')
 root.replaceChildren()
 for(const rule of rules){
  const row=element(root,'article','','card pad')
  const top=element(row,'div','','row')
  element(top,'strong',rule.kind+' · '+rule.key)
  element(top,'button','Delete','danger').onclick=()=>{
   if(confirm('Remove this rule?'))persist('rules',rules.filter(x=>x!==rule))
  }
  element(row,'div',rule.value,'entry')
 }
}
// Lightweight Devanagari transliteration for mixed Hindi/English dictation.
function romanize(text){
 const common={'मैं':'main','हूँ':'hoon','हूं':'hoon','नहीं':'nahi','है':'hai','हैं':'hain','में':'mein','और':'aur','क्या':'kya','अच्छा':'accha','ठीक':'theek','क्यों':'kyun','करना':'karna','करते':'karte','मेरा':'mera','मुझे':'mujhe','आज':'aaj','आप':'aap','भाई':'bhai','चाहिए':'chahiye','लेकिन':'lekin','मीटिंग':'meeting','ऑफिस':'office','कॉल':'call','मैसेज':'message','प्लीज':'please','ईमेल':'email','रिपोर्ट':'report','सेंड':'send'}
 const map=(letters,sounds)=>Object.fromEntries([...letters].map((l,i)=>[l,sounds.split(' ')[i]]))
 const consonants=map('कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसह','k kh g gh ng ch chh j jh ny t th d dh n t th d dh n p ph b bh m y r l v sh sh s h')
 const vowels=map('अआइईउऊएऐओऔऋऑािीुूेैोौृॉंँः','a aa i ee u oo e ai o au ri o aa i ee u oo e ai o au ri o n n h')
 return text.replace(/[ऀ-ॣ]+/gu,word=>{
  if(common[word])return common[word]
  let out=''
  for(let i=0;i<word.length;i++){
   const c=word[i],next=word[i+1]
   if(consonants[c])out+=consonants[c]+(consonants[next]?'a':'')
   else if(c!=='्'&&c!=='़')out+=vowels[c]??c
  }
  return out
 }).replace(/।/g,'.')
}
function expand(t){
 const phrase=t.trim().replace(/[.!?।]+$/,'').toLowerCase()
 const command=rules.find(x=>x.kind==='Command'&&x.key===phrase)
 if(command)return command.value
 if(phrase==='new paragraph')return '\n\n'
 if(phrase==='new line')return '\n'
 const snippet=phrase.startsWith('insert ')&&snippets.find(s=>s.name===phrase.slice(7))
 if(snippet)return snippet.text
 const fixes=rules.filter(x=>x.kind==='Correction').sort((a,b)=>b.key.length-a.key.length)
 if(!fixes.length)return t
 const keys=fixes.map(x=>x.key.replace(/[.*+?^${}()|[\]\\]/g,'\\$&'))
 const pattern=new RegExp('(^|[^\\p{L}\\p{M}\\p{N}])('+keys.join('|')+')(?![\\p{L}\\p{M}\\p{N}])','giu')
 return t.replace(pattern,(_,prefix,word)=>prefix+(fixes.find(x=>x.key===word.toLowerCase())?.value??word))
}
function activity(){
 const chart=$('chart'),days=Number($('range').value)
 const series=Array.from({length:days},(_,i)=>{
  const d=new Date();d.setHours(0,0,0,0);d.setDate(d.getDate()-days+i+1)
  return {d,words:0}
 })
 let words=0,total=0
 for(const n of notes){
  if(n.time<series[0].d||n.time>Date.now())continue
  const day=series.findLast(x=>n.time>=x.d)
  if(!day)continue
  const amount=n.text.match(/\S+/gu)?.length||0
  words+=amount;total++;day.words+=amount
 }
 $('total').textContent=total;$('words').textContent=words.toLocaleString()
 chart.replaceChildren()
 const max=Math.max(1,...series.map(x=>x.words))
 const label=d=>d.toLocaleDateString(undefined,{month:'short',day:'numeric'})
 $('since').textContent=label(series[0].d)
 chart.hidden=!total
 $('since').parentElement.hidden=!total
 $('detail').textContent=total?'Select a day for details.':'Save a transcript to start tracking.'
 for(const day of series){
  const b=element(chart,'button','')
  b.title=label(day.d)+' · '+day.words+' words'
  b.setAttribute('aria-label',b.title)
  b.onclick=()=>{$('detail').textContent=b.title}
  element(b,'i','').style.height=(day.words?Math.max(5,100*day.words/max):0)+'%'
 }
}
$('range').onchange=activity
let audio,stream,frame,clock
function stopMeter(){
 clearInterval(clock);cancelAnimationFrame(frame)
 stream?.getTracks().forEach(t=>t.stop());stream=null
 audio?.close().catch(()=>{});audio=null
 $('meter').hidden=true
}
async function meter(session){
 const start=Date.now()
 $('timer').textContent='00:00'
 clock=setInterval(()=>{
  const secs=Math.floor((Date.now()-start)/1000)
  $('timer').textContent=[Math.floor(secs/60),secs%60].map(n=>String(n).padStart(2,'0')).join(':')
 },500)
 try{
  if(!window.AudioContext||!navigator.mediaDevices)return
  const input=await navigator.mediaDevices.getUserMedia({audio:true})
  if(recognition!==session){input.getTracks().forEach(t=>t.stop());return}
  stream=input
  audio=new AudioContext()
  const analyzer=audio.createAnalyser()
  analyzer.fftSize=256
  audio.createMediaStreamSource(input).connect(analyzer)
  const bins=new Uint8Array(analyzer.frequencyBinCount)
  const canvas=$('meter'),ctx=canvas.getContext('2d')
  canvas.hidden=false
  function draw(){
   analyzer.getByteFrequencyData(bins)
   ctx.clearRect(0,0,640,100);ctx.fillStyle='#89ffdb'
   for(let i=0;i<30;i++){
    const h=2+bins[i]*.35
    for(const x of [200-i*6,440+i*6])ctx.fillRect(x,50-h/2,3,h)
   }
   frame=requestAnimationFrame(draw)
  }
  draw()
 }catch{stream?.getTracks().forEach(t=>t.stop());audio?.close().catch(()=>{});audio=null}
}
const Speech=window.SpeechRecognition||window.webkitSpeechRecognition
function sayStatus(t){$('state').textContent=t}
if(!Speech){mic.disabled=true;sayStatus('Voice unavailable here. Try Chrome or type below.')}
function active(on){
 draft.readOnly=style.disabled=lang.disabled=on
 $('action').textContent=on?'Stop dictation':'Start dictation'
 mic.classList.toggle('live',on)
 $('wave').classList.toggle('running',on)
 $('example').disabled=on
 count()
}
mic.onclick=()=>{
 if(recognition){stopMeter();recognition.stop();sayStatus('Finishing…');return}
 const r=recognition=new Speech()
 const base=draft.value
 r.lang=lang.value==='mix'?'hi-IN':lang.value;r.continuous=true;r.interimResults=true
 let error=false
 r.onstart=()=>{sayStatus('Listening…');meter(r)}
 r.onresult=e=>{
  const parts=Array.from(e.results,res=>{
   let t=res[0].transcript.trim()
   if(lang.value==='mix')t=romanize(t)
   return res.isFinal?expand(t):t
  })
  setText(parts.reduce((out,t)=>out+(out&&t&&!/\s$/.test(out)&&!/^\s/.test(t)?' ':'')+t,base))
  draft.scrollTop=draft.scrollHeight
 }
 r.onerror=e=>{
  error=true
  sayStatus(e.error==='not-allowed'?'Allow microphone access in your browser.':e.error==='no-speech'?'No speech detected. Try again.':'Voice input failed. Try again or type below.')
 }
 r.onend=()=>{stopMeter();recognition=null;active(false);if(!error)sayStatus('Stopped. Review your transcript below.')}
 active(true);sayStatus('Starting microphone…')
 try{r.start()}catch{r.onerror({});r.onend()}
}
window.addEventListener('pagehide',()=>{stopMeter();recognition?.abort()})
render();count()
