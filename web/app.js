'use strict'
const $=id=>document.getElementById(id)
const draft=$('draft'),mic=$('mic'),style=$('styleChoice'),lang=$('lang')
for(let i=0;i<44;i++){
 const p=document.createElementNS('http://www.w3.org/2000/svg','path')
 p.setAttribute('d', 'M0 80 C160 '+(80+i)+' 176 '+(-135+i*7)+' 297 '+(76+i*.5)+' S450 '+(i*6-95)+' 540 '+(i*4))
 p.setAttribute('fill','none')
 p.setAttribute('stroke','hsla('+(260+i*2)+',60%,48%,.52)')
 p.style.animationDelay=(-i*.035)+'s'
 $('wave').append(p)
}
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
 $('count').textContent=n+' word'+(n===1?'':'s')
 for(const id of ['copy','save','clear'])$(id).disabled=!n||!!recognition
}
function setText(t){
 style.selectedIndex=0
 original=draft.value=t
 count()
}
draft.oninput=()=>setText(draft.value)
style.onchange=()=>{
 let t=original
 if(style.value==='Formal'&&t.trim()){
  t=t.trim().replace(/\bgonna\b/gi,'going to').replace(/\bpls\b/gi,'please').replace(/\basap\b/gi,'as soon as possible')
  t=t[0].toUpperCase()+t.slice(1)
  if(!/[.!?।]$/.test(t))t+='.'
 }
 if(style.value==='Casual')t=t.replace(/\bI am\b/g,"I'm").replace(/\bcannot\b/gi,"can't").replace(/\.$/,'')
 draft.value=t
 count()
}
async function copy(text){
 try{await navigator.clipboard.writeText(text);notify('Copied')}
 catch{notify('Select the text and copy it manually.')}
}
$('copy').onclick=()=>copy(draft.value)
$('clear').onclick=()=>{if(confirm('Clear this draft?'))setText('')}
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
function expand(t){
 const key=t.trim().match(/^insert\s+(.+?)[.!?]*$/i)?.[1]?.toLowerCase()
 return snippets.find(s=>s.name===key)?.text||t
}
const Speech=window.SpeechRecognition||window.webkitSpeechRecognition
function status(t){$('state').textContent=t}
if(!Speech){mic.disabled=true;status('Voice unavailable here. Try Chrome or type below.')}
function active(on){
 draft.readOnly=style.disabled=lang.disabled=on
 $('action').textContent=on?'Stop dictation':'Start dictation'
 mic.classList.toggle('live',on)
 $('wave').classList.toggle('running',on)
 count()
}
mic.onclick=()=>{
 if(recognition){recognition.stop();status('Finishing…');return}
 const r=recognition=new Speech()
 const base=draft.value
 r.lang=lang.value;r.continuous=true;r.interimResults=true
 let error=false
 r.onstart=()=>status('Listening…')
 r.onresult=e=>{
  const parts=Array.from(e.results,res=>res.isFinal?expand(res[0].transcript.trim()):res[0].transcript.trim())
  setText([base,...parts].filter(Boolean).join(' '))
  draft.scrollTop=draft.scrollHeight
 }
 r.onerror=e=>{
  error=true
  status(e.error==='not-allowed'?'Allow microphone access in your browser.':e.error==='no-speech'?'No speech detected. Try again.':'Voice input failed. Try again or type below.')
 }
 r.onend=()=>{recognition=null;active(false);if(!error)status('Stopped. Review your transcript below.')}
 active(true);status('Starting microphone…')
 try{r.start()}catch{r.onerror({});r.onend()}
}
render();count()
