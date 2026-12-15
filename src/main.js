import {tossUI} from './toss.js'
import {bindTools,boardUI,receiveInk} from './ink.js'
import {load,render,changeView} from './view.js'
import icons from './icons.json'
const $=id=>document.getElementById(id)
document.querySelectorAll('[data-i]').forEach(i=>i.outerHTML=icons[i.dataset.i])
let fine=false,ws,state,ready=false,manual=false,previous='',pressed={},game=null,axes=[0,0,0,0,0],last=0,sticks=[[0,0],[0,0]],keys=new Set(),holds=new Set(),local=false,lastUI=""
function send(cmd){if(ws?.readyState===1)ws.send(JSON.stringify(cmd))}
function connect(){
 ws=new WebSocket('ws://'+location.host+'/ws')
 ws.onmessage=e=>{
  const s=JSON.parse(e.data);if(s.error)return
  receiveInk(s)
  for(const [i,id] of ['left','right'].entries()){
   const level=s.drive?.[i]||0
   if(level!==state?.drive?.[i]){
    $(id+'Speed').textContent=Math.round(level)+'%'
    $(id+'Bar').style.transform='scaleX('+level/100+')'
   }
  }
  if(s.demo!==state?.demo||s.assisting!==state?.assisting||s.board?.plotting!==state?.board?.plotting){
   $('demo').innerHTML=icons[s.demo||s.board?.plotting?'square':'play']+'<span>'+(s.assisting?'停止辅助':s.demo?'停止演示':s.board?.plotting?'停止走笔':'自动演示')+'</span>'
  }
  if(state?.toss?.clock!==s.toss?.clock||s.toss&&s.time<state?.time)clearInputs()
  state=s
  const stamp=JSON.stringify([s.scene,s.tcp,s.width,s.target,s.closed,s.held,s.demo,s.limit,s.door,s.done,s.can,s.assist,s.assisting,s.extracted,s.board,s.toss,s.blind,s.toss?.clock==='step'?s.time:0,ready])
  if(lastUI!==stamp){lastUI=stamp;update()}
 }
 ws.onclose=()=>{lastUI='';state=null;$('live').textContent='离线';$('notice').hidden=false;$('notice').textContent='仿真断开，正在重连…';setTimeout(connect,1200)}
}
function update(){
 const s=state,oven=s.scene==='oven',all=s.done.every(Boolean),t=s.target
 $('live').textContent='实时'
 $('notice').hidden=ready&&!s.demo&&!s.limit&&!all
 $('notice').textContent=!ready?'正在载入仿真…':all?'任务完成':s.limit?'已到运动边界':s.assisting?'辅助中 · 操作即可接管':'演示中 · 操作即可接管'
 document.querySelectorAll('[data-scene]').forEach(b=>b.classList.toggle('on',b.dataset.scene===s.scene))
 const drawing=!!s.board,toss=!!s.toss
 document.body.classList.toggle('throwing',toss)
 for(const b of document.querySelectorAll('[data-scene]'))b.hidden=s.blind&&b.dataset.scene!=='toss'
 $('demo').hidden=toss
 $('tossTools').hidden=!toss
 if(!toss){$('cameraTitle').textContent='腕部相机';document.querySelector('.wrist').classList.remove('goalCam')}
 $('grip').disabled=false
 document.querySelector('#left + div h3').textContent='平面移动'
 document.body.classList.toggle('drawing',drawing)
 $('drawingTools').hidden=!drawing;$('mission').hidden=drawing
 document.querySelector('.metrics').hidden=drawing||toss
 $('infoTitle').textContent=toss?'手动控制':drawing?'白板工具':'机械臂状态'
 document.querySelector('[data-view="top"]').textContent=drawing?'画板':'俯视'
 document.querySelector('#right + div h3').textContent=toss?'快速 X / Z':drawing?'精细移动':'俯仰 / 偏航'
 if(toss){tossUI(s);return}
 if(drawing){boardUI(s);return}
 $('task').textContent=oven?(all?'橙罐已放稳':s.done[0]?'取出橙罐':'拉开炉门'):'搬运方块'
 $('progress').textContent=s.done.filter(Boolean).length+' / 2'
 $('doorhint').textContent=all?'已在绿色圆圈内放稳':s.done[0]?'夹出橙罐，放进桌面绿色圆圈':'炉门 '+Math.max(0,Math.round(s.door))+'° / 70°　打开后松开把手'
 $('assist').hidden=!s.assist
 $('assist').querySelector('span').textContent=({handle:'对准把手',align:'绕门对准橙罐',extract:'取出并移至绿圈'})[s.assist]||''
 $('targets').hidden=oven;$('doorhint').hidden=!oven
 ;[...$('targets').children].forEach((el,i)=>el.classList.toggle('ok',!!s.done[i]))
 $('height').textContent=Math.round(s.tcp[2]*1000)
 $('width').textContent=Math.max(0,Math.round(s.width))
 $('pitch').textContent=Math.round(t[3]);$('yaw').textContent=Math.round(t[4])
 $('grip').querySelector('span').textContent=s.closed?'松开夹爪':'闭合夹爪'
 $('status').textContent=s.held?({blue:'已夹住蓝块',orange:'已夹住橙块',handle:'已夹住把手',can:'已夹住橙罐'})[s.held]:s.closed?'夹爪闭合':s.assisting?'辅助中':s.demo?'演示中':'夹爪张开'
 let hint
 if(all)hint=oven?'橙罐已取出，任务完成。':'方块已全部就位，可切换到取物任务。'
 else if(oven){
  const [x,y,z]=s.tcp
  if(s.held==='handle')hint=s.door>=70?'按 A 松开把手，准备取物。':'向右推右摇杆，拉开至 70°。'
  else if(s.held==='can'){
   if(s.assist==='extract')hint='按 RB 提起橙罐并移至绿圈。'
   else if(s.extracted&&Math.hypot(s.can[0]-s.goal[0],s.can[1]-s.goal[1])<.035)hint=s.can[2]<.07?'按 A 松开夹爪，放稳橙罐。':'缓慢下降至 63 mm 后松开。'
   else hint='提至 128 mm，向后退出并绕过门板。'
  }else if(s.closed)hint='检查夹爪，未夹住时按 A 松开。'
  else if(s.done[0]){
   if(s.assist==='align')hint='按 RB 绕开炉门，对准橙罐。'
   else if(Math.hypot(x-s.can[0],y-s.can[1])<.009&&Math.abs(z-s.can[2])<.025)hint='已对准橙罐，按 A 夹紧。'
   else if(s.extracted)hint='把橙罐直立放到绿色圆圈内。'
   else hint='水平伸入炉内，对准罐身中部。'
  }else if(Math.hypot(x-.6,y-.08,z-.12)<.012)hint='按 A 夹住把手。'
  else if(s.assist==='handle')hint='按 RB 对准把手，或手动抬腕至 90°。'
  else hint=t[3]<88?'向上推右摇杆，抬腕至 90°。':Math.abs(z-.12)>.01?'调节高度至 120 mm。':'对准把手，向前靠近后夹紧。'
 }else if(s.held)hint='提起至 100 mm，移到'+(s.held==='blue'?'黄':'绿')+'区后下降松开。'
 else if(s.closed)hint='未夹住物体，松开后重新对准。'
 else{
  const p=s.tcp,b=s.bodies.slice(11).filter((_,i)=>!s.done[i]).sort((a,b)=>Math.hypot(p[0]-a[0],p[1]-a[1])-Math.hypot(p[0]-b[0],p[1]-b[1]))[0]
  const x=b[1]-p[1],y=p[0]-b[0]
  hint=Math.max(Math.abs(x),Math.abs(y))<.012?(p[2]>.032?'已对准，按住 LT 降至 22 mm。':'按 A 闭合夹爪。'):'对准'+(b===s.bodies[11]?'橙':'蓝')+'块　'+(x>0?'右':'左')+Math.round(Math.abs(x)*1000)+' · '+(y>0?'前':'后')+Math.round(Math.abs(y)*1000)+' mm'
 }
 $('guide').textContent=hint
}
const stepped=()=>state?.toss?.clock==='step'
const clocks=['live','slow','step']
function clearInputs(){
 fine=false;keys.clear();holds.clear();sticks=[[0,0],[0,0]];axes=[0,0,0,0,0];local=false;previous=''
}
function clockMode(mode){clearInputs();send({op:'clock',mode})}
function advance(ms){
 if(stepped())send({op:'stick',axes,fine,ms})
}
for(const b of document.querySelectorAll('[data-clock]'))b.onclick=()=>clockMode(b.dataset.clock)
for(const b of document.querySelectorAll('[data-ms]'))b.onclick=()=>advance(+b.dataset.ms)
$('centerPad').onclick=()=>{clearInputs();send({op:'stop'})}
function act(action){
 if(state?.toss){
  if(action==='assist'){clockMode(clocks[(clocks.indexOf(state.toss.clock)+1)%3]);return}
  if(action==='undo'){advance(10);return}
  if(action==='grip'&&stepped()){send({grip:'toggle'});return}
  if(action==='reset')clearInputs()
 }
 if(action==='assist'&&state?.board)send({op:'ink',color:(state.board.color+1)%5})
 if(action==='undo'&&state?.board)send({op:'undo'})
 if(action==='assist'&&state?.assist)send({op:'assist'})
 if(action==='grip')send({op:'stick',axes,fine,grip:'toggle',ms:state?.toss?.clock==='slow'?30:160})
 if(action==='reset')send({op:'reset'})
 if(action==='view')changeView(['orbit','top','side'][([...document.querySelectorAll('[data-view]')].findIndex(b=>b.classList.contains('on'))+1)%3])
}
$('help').onclick=()=>{clear();manual=true;$('manual').showModal()}
$('close').onclick=()=>$('manual').close()
$('manual').onclose=()=>manual=false
$('demo').onclick=()=>send({op:state?.demo||state?.board?.plotting?'stop':'demo'})
$('assist').onclick=()=>act('assist')
$('reset').onclick=()=>act('reset');$('grip').onclick=()=>act('grip')
document.querySelectorAll('[data-view]').forEach(b=>b.onclick=()=>changeView(b.dataset.view))
document.querySelectorAll('[data-scene]').forEach(b=>b.onclick=()=>{if(b.dataset.scene!==state?.scene)send({op:'reset',scene:b.dataset.scene})})
function pointer(el,move,end){
 el.onpointerdown=e=>{el.setPointerCapture(e.pointerId);move(e)}
 el.onpointermove=e=>{if(el.hasPointerCapture(e.pointerId))move(e)}
 el.onlostpointercapture=end
}
;['up','down','slow'].forEach(id=>{
 const el=$(id)
 el.onpointerdown=e=>{
  el.setPointerCapture(e.pointerId)
  if(stepped()&&holds.has(id))holds.delete(id)
  else{
   if(id!=='slow')holds.delete(id==='up'?'down':'up')
   holds.add(id)
  }
 }
 el.onlostpointercapture=()=>{if(!stepped())holds.delete(id)}
})
;['left','right'].forEach((id,i)=>pointer($(id),e=>{
 const r=$(id).getBoundingClientRect(),x=e.clientX-r.left-r.width/2,y=r.top+r.height/2-e.clientY,n=Math.max(Math.hypot(x,y),r.width*.38)
 sticks[i]=[x/n,y/n]
},()=>{if(!stepped())sticks[i]=[0,0]}))
const mapping={Space:'grip',KeyZ:'undo',KeyF:'assist',KeyR:'reset',KeyV:'view'}
window.onkeydown=e=>{
 if(manual||e.metaKey||e.ctrlKey||e.altKey)return
 if(e.code.startsWith('Arrow')||e.code==='Space')e.preventDefault()
 if(!e.repeat&&mapping[e.code])act(mapping[e.code]);keys.add(e.code)
}
window.onkeyup=e=>keys.delete(e.code)
function clear(){
 if(local)send({op:'stop'})
 clearInputs()
}
window.onblur=clear
document.addEventListener('visibilitychange',clear)
const k=key=>Number(keys.has(key)),clamp=n=>Math.max(-1,Math.min(1,n))
function input(time){
 let pad=null
 try{pad=Array.from(navigator.getGamepads?.()||[]).find(p=>p?.mapping==='standard')}catch{}
 if(game!==pad?.id){
  game=pad?.id;$('pad').textContent=game?'手柄已连接':'手柄未连接';$('connection').style.color=game?'var(--mint)':'';$('connection').title=game||'连接后按任意手柄按键';pressed={}
 }
 if(manual||document.hidden||!document.hasFocus())return
 const btn=i=>pad?.buttons[i]?.value||0
 // Suppress idle drift before merging inputs. The simulator shapes the radius once.
 function pair(i){
  const x=pad?.axes[i]||0,y=-(pad?.axes[i+1]||0)
  return Math.hypot(x,y)<=.08?[0,0]:[x,y]
 }
 const [lx,ly]=pair(0),[rx,ry]=pair(2)
 const slow=holds.has('slow')||k('ShiftLeft')||k('ShiftRight')||btn(4)>.5
 const raw=[sticks[0][0]+lx+k('KeyD')-k('KeyA'),sticks[0][1]+ly+k('KeyW')-k('KeyS'),btn(7)-btn(6)+k('KeyE')-k('KeyQ')+Number(holds.has('up'))-Number(holds.has('down')),sticks[1][1]+ry+k('ArrowUp')-k('ArrowDown'),sticks[1][0]+rx+k('ArrowRight')-k('ArrowLeft')].map(clamp)
 for(const i of [0,3]){
  const r=Math.hypot(raw[i],raw[i+1])
  if(r<=.08)raw[i]=raw[i+1]=0
  else if(r>1){raw[i]/=r;raw[i+1]/=r}
 }
 axes=raw;fine=slow
 for(let [i,what] of [[0,'grip'],[1,'undo'],[2,'view'],[5,'assist'],[9,'reset']]){
  const on=btn(i)>.55;if(on&&!pressed[i])act(what);pressed[i]=on
 }
 const moving=raw.some(v=>v!==0),id=raw.toString()+slow
 if(!stepped()&&((moving&&(time-last>48||id!==previous&&time-last>15))||!moving&&local)){
  send({op:'stick',axes,fine,ms:state?.toss?.clock==='slow'?30:160});local=moving;last=time
 }
 if(previous!==id){
  previous=id
  for(let [el,x,y] of [['left',raw[0],raw[1]],['right',raw[4],raw[3]]]){
   $(el).classList.toggle('moving',!!(x||y));const n=45/Math.max(1,Math.hypot(x,y));$(el).firstElementChild.style.transform='translate('+x*n+'%,'+(-y*n)+'%)'
  }
  $('up').classList.toggle('active',raw[2]>0);$('down').classList.toggle('active',raw[2]<0);$('slow').classList.toggle('active',!!slow)
 }
}
function frame(time){input(time);if(ready&&state)render(state);requestAnimationFrame(frame)}
bindTools(send);connect();load().then(()=>ready=true);requestAnimationFrame(frame)
