// The texture and the PNG use the same measured tip positions. Guides and pointer
// previews are separate from the ink, so they never appear in exported artwork.
import * as T from 'three'
const $=id=>document.getElementById(id)
const canvas=()=>Object.assign(document.createElement('canvas'),{width:1680,height:1120})
const sheet=canvas(),art=canvas()
const ink=art.getContext('2d'),paper=sheet.getContext('2d')
const texture=new T.CanvasTexture(sheet)
texture.colorSpace=T.SRGBColorSpace
texture.anisotropy=8
const pos=([x,y])=>[840+4*x,560-4*y]
let colors=[],lines=[],last=null,sketch=null,command,feedback='',until=0
const alertPen=text=>{feedback=text;until=performance.now()+2100}
function draw(ctx,path,color,size){
 if(!path.length)return
 ctx.strokeStyle=ctx.fillStyle=color;ctx.lineWidth=size;ctx.lineCap=ctx.lineJoin='round'
 ctx.beginPath();ctx.moveTo(...pos(path[0]))
 if(path.length===1){ctx.arc(...pos(path[0]),size/2,0,Math.PI*2);ctx.fill();return}
 for(let i=1;i<path.length;i++)ctx.lineTo(...pos(path[i]))
 ctx.stroke()
}
function refresh(){
 paper.fillStyle='white';paper.fillRect(0,0,sheet.width,sheet.height)
 paper.setLineDash([16,17])
 for(const [,path] of lines)draw(paper,path,'#99a9be',9)
 paper.setLineDash([])
 paper.drawImage(art,0,0)
 if(sketch)draw(paper,sketch,'#64758b99',10)
 texture.needsUpdate=true
}
export function receiveInk(s){
 if(s.ink){
  const data=s.ink
  colors=data.colors;lines=data.lines;last=null
  ink.fillStyle='white';ink.fillRect(0,0,art.width,art.height)
  ink.clearRect(0,0,art.width,art.height)
  for(const [index,path] of data.strokes){
   draw(ink,path,colors[index],20)
   last={index,p:path.at(-1)}
  }
  refresh()
 }else if(s.inkDelta){
  for(let [index,x,y] of s.inkDelta){
   const p=[x,y]
   if(index===null&&last){index=last.index;draw(ink,[last.p,p],colors[index],20)}
   else draw(ink,[p],colors[index],20)
   last={index,p}
  }
  refresh()
 }
}
export function createBoard({group,mesh,box,cyl,mat,black,steel,cam,main,orbit}){
 const board=group(),pen=group()
 box(board,black,.45,0,.006,.308,.448,.012,.005)
 box(board,steel,.45,0,.012,.302,.442,.012,.005)
 const face=mesh(board,new T.PlaneGeometry(.42,.28),new T.MeshStandardMaterial({map:texture,roughness:.9}),.45,0,.0182)
 face.rotation.z=Math.PI/2;face.castShadow=false
 for(let x of [.306,.594])for(let y of [-.214,.214])cyl(board,black,x,y,.017,.003,.003)
 const cursor=mesh(board,new T.RingGeometry(.006,.0075,48),new T.MeshBasicMaterial({color:0x2962ff,depthTest:false}),.45,0,.019)
 cursor.castShadow=false;cursor.renderOrder=2
 const tint=mat(0x2466e8,.38)
 cyl(pen,0xf5f8fc,0,0,.117,.009,.091)
 cyl(pen,tint,0,0,.081,.0096,.018)
 cyl(pen,tint,0,0,.154,.0095,.016)
 cyl(pen,black,0,0,.166,.007,.008)
 const nib=mesh(pen,new T.CylinderGeometry(.003,.007,.01,32),tint,0,0,.175)
 nib.rotation.x=Math.PI/2
 cyl(pen,tint,0,0,.181,.003,.005)
 mesh(pen,new T.SphereGeometry(.003,20,12),tint,0,0,.182)
 let state,top=false
 const ray=new T.Raycaster(),el=main.domElement
 function point(e){
  const r=el.getBoundingClientRect()
  ray.setFromCamera(new T.Vector2(2*(e.clientX-r.left)/r.width-1,1-2*(e.clientY-r.top)/r.height),cam)
  const p=ray.intersectObject(face)[0]?.point
  return p?[Math.min(206,Math.max(-206,Math.round(p.y*1000))),Math.min(136,Math.max(-136,Math.round((.45-p.x)*1000)))]:null
 }
 el.addEventListener('pointerdown',e=>{
  if(!state||e.button!==0||sketch||!command)return
  const p=point(e);if(!p)return
  e.stopImmediatePropagation()
  if(state.plotting){alertPen('正在走笔，可先停止再画');return}
  el.setPointerCapture(e.pointerId);sketch=[p];refresh()
 },true)
 el.addEventListener('pointermove',e=>{
  if(!sketch||!el.hasPointerCapture(e.pointerId))return
  const p=point(e)
  if(!p||Math.hypot(p[0]-sketch.at(-1)[0],p[1]-sketch.at(-1)[1])<2)return
  if(sketch.length>=240)sketch=sketch.filter((_,i)=>i%2===0)
  sketch.push(p);refresh()
 })
 el.addEventListener('pointerup',e=>{
  if(!sketch||!el.hasPointerCapture(e.pointerId))return
  const path=sketch;sketch=null;refresh()
  command({op:'plot',points:path})
 })
 el.addEventListener('lostpointercapture',()=>{if(sketch){sketch=null;refresh()}})
 return (s,hand,view)=>{
  state=s.board;top=view==='top'
  board.visible=!!state;pen.visible=!!state&&!top
  if(!state){sketch=null;return}
  pen.position.copy(hand.position);pen.quaternion.copy(hand.quaternion)
  tint.color.set(colors[state.color]||'#2466e8')
  cursor.position.set(.45-state.pos[1]/1000,state.pos[0]/1000,.019)
  cursor.material.color.copy(tint.color)
  cursor.visible=top||!state.contact
 }
}
export function bindTools(send){
 command=send
 for(const b of document.querySelectorAll('[data-mode]'))b.onclick=()=>send({op:'trace',mode:b.dataset.mode})
 for(const b of document.querySelectorAll('[data-color]'))b.onclick=()=>send({op:'ink',color:+b.dataset.color})
 $('undo').onclick=()=>send({op:'undo'})
 $('wipe').onclick=()=>send({op:'clear'})
 $('save').onclick=()=>{
  const png=canvas(),ctx=png.getContext('2d')
  ctx.fillStyle='#fff';ctx.fillRect(0,0,png.width,png.height);ctx.drawImage(art,0,0)
  const link=document.createElement('a')
  link.href=png.toDataURL('image/png');link.download='panda-drawing.png';link.click()
 }
}
export function boardUI(s){
 const b=s.board,free=b.mode==='free',complete=s.done.every(Boolean)&&!b.plotting
 $('status').textContent=b.contact?'笔尖接触':b.down?'正在落笔':'已抬笔'
 $('grip').querySelector('span').textContent=b.down?'抬笔':'落笔'
 $('notice').hidden=performance.now()>=until&&!b.plotting&&!complete&&!s.limit
 $('notice').textContent=performance.now()<until?feedback:complete?'描线完成':s.limit?'已到画板边缘':s.demo?'演示中 · 操作即可接管':'机械臂走笔中'
 for(const el of document.querySelectorAll('[data-mode]'))el.classList.toggle('on',b.mode===el.dataset.mode)
 for(const el of document.querySelectorAll('[data-color]')){
  el.style.setProperty('--ink',colors[+el.dataset.color])
  el.classList.toggle('chosen',b.color===+el.dataset.color)
 }
 $('scoreText').textContent=free?b.count+' 笔 · 距板 '+b.gap+' mm':'覆盖 '+b.coverage+'%　准确 '+b.accuracy+'%'
 $('pos').textContent=b.pos.map(Math.round).join(', ')+' mm'
 $('guide').textContent=b.plotting?'机械臂正沿路径走笔，移动摇杆可接管。':complete?'描线完成，点击下载图标保存画作。':b.down?'移动笔尖画线，按 A 或空格抬笔。':free?'在白板上拖画，或按空格落笔。':'沿虚线拖画，或按空格落笔后用摇杆描线。'
 $('undo').disabled=$('wipe').disabled=$('save').disabled=!b.count
}
