import {createToss} from './toss.js'
import {createBoard} from './ink.js'
import * as T from 'three'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js'
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js'
T.Object3D.DEFAULT_UP.set(0,0,1)
const $=id=>document.getElementById(id),V=T.Vector3, scene=new T.Scene(),cam=new T.PerspectiveCamera(32,1,.008,15),wcam=new T.PerspectiveCamera(68,1,.004,5)
const group=(root=scene)=>{let g=new T.Group();root.add(g);return g}
function renderer(el,shadows){
 const r=new T.WebGLRenderer({antialias:true,alpha:true});r.setPixelRatio(Math.min(devicePixelRatio,2));r.shadowMap.enabled=shadows;r.shadowMap.type=T.PCFShadowMap;$(el).appendChild(r.domElement);return r
}
const main=renderer('main',true),wrist=renderer('wrist',false)
const orbit=new OrbitControls(cam,main.domElement)
orbit.enablePan=false;orbit.enableDamping=true;orbit.minDistance=.45;orbit.maxDistance=4;orbit.maxPolarAngle=1.53
let toss=false,board=false,oven=false,view='orbit',dirty=true,lastPose=''
orbit.addEventListener('change',()=>dirty=true)
export function changeView(id){
 dirty=true;view=id
 document.querySelectorAll('[data-view]').forEach(b=>b.classList.toggle('on',b.dataset.view===id))
 const center=oven?new V(.375,.01,.234):new V(.33,0,.269)
 let pos=oven?new V(.70,-1.65,.94):new V(1.47,.88,.95)
 if(id==='top'){center.set(.385,0,0);pos=oven?new V(0,-.001,1.7):new V(.001,0,1.7)}
 if(board){
  center.set(.365,0,.195);pos=new V(1.18,.49,1.29)
  if(id==='top'){center.set(.45,0,.018);pos=new V(.00001,0,.71)}
 }
 if(id==='side')pos=oven?new V(1.68,0,.06):new V(0,1.68,.06)
 if(toss){
  center.set(.54,.025,.273);pos=new V(.45,-2.24,1.34)
  if(id==='top'){center.set(.56,.04,0);pos=new V(0,-.0001,2.25)}
  if(id==='side'){center.set(.60,.02,.254);pos=new V(0,-2.13,.21)}
  pos.multiplyScalar(Math.max(.81,1.30/cam.aspect)/Math.max(id==='orbit'?1.045:.99,1.18/cam.aspect))
 }
 cam.position.copy(center).addScaledVector(pos,Math.max(id==="orbit"?1.045:.99,1.18/cam.aspect))
 orbit.target.copy(center);orbit.enabled=id==='orbit';orbit.update()
}
function resize(){
 for(const [id,r,c] of [['main',main,cam],['wrist',wrist,wcam]]){
  let {clientWidth:w,clientHeight:h}=$(id);r.setSize(w,h,false);c.aspect=w/h;c.updateProjectionMatrix()
 }
 changeView(view)
}
new ResizeObserver(resize).observe($('main'));new ResizeObserver(resize).observe($('wrist'));resize()
const mat=(color,roughness=.54,metalness=.08)=>new T.MeshStandardMaterial({color,roughness,metalness})
function mesh(parent,geo,m,x=0,y=0,z=0){
 const obj=new T.Mesh(geo,m.isMaterial?m:mat(m));obj.position.set(x,y,z);obj.castShadow=obj.receiveShadow=true;parent.add(obj);return obj
}
function box(p,m,x,y,z,w,h,d,r=0){return mesh(p,r?new RoundedBoxGeometry(w,h,d,3,r):new T.BoxGeometry(w,h,d),m,x,y,z)}
function cyl(p,m,x,y,z,r,h){const o=mesh(p,new T.CylinderGeometry(r,r,h,64),m,x,y,z);o.rotation.x=Math.PI/2;return o}
const hemi=new T.HemisphereLight(0xf4f8ff,0xb1bac6,1.72);hemi.position.set(0,0,1);scene.add(hemi)
const sun=new T.DirectionalLight(0xfff8ed,2.05);sun.position.set(1.25,-1.45,2.8);sun.target.position.set(.33,0,0);scene.add(sun,sun.target);sun.castShadow=true
Object.assign(sun.shadow.camera,{left:-.85,right:.85,top:.85,bottom:-.85,near:.1,far:6});sun.shadow.mapSize.set(2048,2048);sun.shadow.bias=-.00015;sun.shadow.normalBias=.0008;sun.shadow.radius=3
const fill=new T.DirectionalLight(0xb8daff,1.65);fill.position.set(-1,2,1);scene.add(fill)
const robot=Array.from({length:11},()=>group())
const paints=[mat(0xf3f5f8,.34,.18),mat(0xd6dce0,.33,.25),mat(0x262932,.42,.24),mat(0x52ffc1),mat(0x24b7db)]
export async function load(){
 const buf=await (await fetch('/static/panda.bin')).arrayBuffer()
 let off=0
 while(off<buf.byteLength){
  const [id,col,n,k]=new Uint32Array(buf,off,4);off+=16
  const geo=new T.BufferGeometry()
  for(let key of ['position','normal']){geo.setAttribute(key,new T.BufferAttribute(new Float32Array(buf,off,n*3),3));off+=12*n}
  geo.setIndex(new T.BufferAttribute(new Uint32Array(buf,off,k),1));off+=4*k
  const obj=mesh(robot[id],geo,paints[col])
  if(id===9)robot[10].add(obj.clone())
 }
 for(let i=0;i<9;i++)robot[i].traverse(o=>o.layers.set(1))
 cam.layers.enable(1);sun.shadow.camera.layers.enable(1)
}
function texture(w,h,fn){
 const c=document.createElement('canvas');c.width=w;c.height=h;fn(c.getContext('2d'),w,h)
 const t=new T.CanvasTexture(c);t.colorSpace=T.SRGBColorSpace;t.anisotropy=8;return t
}
const table=group(),steel=mat(0x657180,.34,.58),black=mat(0x222933)
box(table,black,.34,0,-.043,1.012,.912,.033,.012)
box(table,steel,.34,0,-.02,1.02,.92,.04,.011)
const grid=texture(2040,1840,(ctx,w,h)=>{
 ctx.fillStyle='#aeb8c3';ctx.fillRect(0,0,w,h)
 for(let i=0;i<21;i++)for(let j=0;j<19;j++){
   ctx.fillStyle=(i+j)%2?'#b2bcc7':'#aeb8c3';ctx.fillRect(20+i*100,20+j*100,100,100)
   ctx.fillStyle='#8693a1';ctx.fillRect(19+i*100,19+j*100,3,3)
 }
 ctx.strokeStyle='#8794a2';ctx.lineWidth=2;ctx.strokeRect(17,17,w-34,h-34)
 for(let i=0;i<=100;i++){
  ctx.fillStyle='#788490';ctx.fillRect(20+i*20,19,2,i%5?9:18)
  ctx.fillRect(20+i*20,h-19,2,i%5?-9:-18)
 }
})
const surface=mesh(table,new T.PlaneGeometry(1.005,.905),new T.MeshStandardMaterial({map:grid,roughness:.78}),.34,0,.00015);surface.castShadow=false
for(let x of [-.139,.819])for(let y of [-.429,.429]){
 cyl(table,steel,x,y,0,.009,.001);cyl(table,black,x,y,.0006,.004,.001)
}
cyl(table,steel,0,0,0,.097,.006)
function blob(parent,x,y,size){
 const t=texture(128,128,(c)=>{const g=c.createRadialGradient(64,64,2,64,64,64);g.addColorStop(0,'#182030b0');g.addColorStop(1,'#18203000');c.fillStyle=g;c.fillRect(0,0,128,128)})
 const o=mesh(parent,new T.PlaneGeometry(size,size),new T.MeshBasicMaterial({map:t,transparent:true,depthWrite:false}),x,y,.001)
 o.castShadow=false;return o
}
blob(table,0,0,.34)
const updateToss=createToss({group,mesh,box,cyl,mat,black,steel,pose})
const updateBoard=createBoard({group,mesh,box,cyl,mat,black,steel,cam,main,orbit})
const blocks=group(),appliance=group(),door=group(appliance),shadows=[]
const cubes=[0xff6413,0x1f65ff].map((color,i)=>{
 const x=.36+.2*i,y=.135
 const t=texture(256,256,(c,w,h)=>{
  c.fillStyle=i?'#ffc21d':'#14b674';c.fillRect(0,0,w,h)
  c.strokeStyle='#ffffff55';c.lineWidth=2
  for(let l=0;l<512;l+=18){c.beginPath();c.moveTo(l,0);c.lineTo(l-256,256);c.stroke()}
  c.strokeStyle='white';c.lineWidth=5
  for(let k=0;k<4;k++){c.beginPath();c.moveTo(12,50);c.lineTo(12,12);c.lineTo(50,12);c.stroke();c.translate(256,0);c.rotate(Math.PI/2)}
 })
 const mark=mesh(blocks,new T.PlaneGeometry(.112,.112),new T.MeshBasicMaterial({map:t}),x,y,.00045);mark.castShadow=false
 shadows.push(blob(blocks,0,0,.094))
 return box(blocks,mat(color,.36),0,0,0,.044,.044,.044,.003)
})
const silver=mat(0x97a5b2,.29,.38),glass=mat(0x172333,.22,.37)
box(appliance,silver,.5475,.36,.12,.335,.02,.24,.004)
for(const z of [.009,.231])box(appliance,silver,.5475,.26,z,.335,.2,.018,.003)
for(const x of [.389,.632])box(appliance,silver,x,.26,.12,.018,.2,.222,.003)
box(appliance,silver,.676,.26,.12,.078,.2,.236,.005)
box(appliance,black,.51,.345,.12,.227,.01,.21,.006)
box(appliance,glass,.676,.149,.12,.073,.02,.226,.005)
for(let i=0;i<8;i++)box(appliance,black,.415+i*.009,.31,.2401,.004,.076,.001)
for(let i=0;i<9;i++)box(appliance,silver,.66+(i%3)*.016,.138,.1+Math.floor(i/3)*.018,.011,.003,.006)
const display=texture(256,110,c=>{c.fillStyle='#61fbd4';c.font='bold 76px monospace';c.fillText('0:00',34,80)})
const screen=mesh(appliance,new T.PlaneGeometry(.064,.027),new T.MeshBasicMaterial({map:display,transparent:true}),.676,.138,.18);screen.rotation.x=Math.PI/2
const dial=cyl(appliance,silver,.676,.135,.052,.021,.016);dial.rotation.x=0
const can=group(appliance),landing=group(appliance)
cyl(can,mat(0xff731f,.34),0,0,0,.027,.105)
cyl(can,0xffbf54,0,0,.051,.027,.008)
cyl(can,0xffce82,0,0,.055,.024,.001)
for(let z of [-.053,.043])cyl(can,0xffbb69,0,0,z,.027,.004)
cyl(appliance,0xd2d9e0,.532,.211,.023,.051,.01)
const zone=texture(384,384,(c,w,h)=>{
 c.translate(w/2,h/2)
 c.beginPath();c.arc(0,0,187,0,Math.PI*2);c.fillStyle='#129965';c.fill()
 c.lineWidth=7;c.strokeStyle='#d5fff2';c.setLineDash([26,12]);c.beginPath();c.arc(0,0,168,0,Math.PI*2);c.stroke()
 c.lineWidth=4;c.setLineDash([]);c.beginPath();c.arc(0,0,74,0,Math.PI*2);c.stroke()
 c.fillStyle='#eafff8';c.fillRect(-32,-4,64,8);c.fillRect(-4,-32,8,64)
})
const marker=mesh(landing,new T.PlaneGeometry(.15,.15),new T.MeshBasicMaterial({map:zone,transparent:true,depthWrite:false}),0,0,.0005)
marker.castShadow=false
const shadow=blob(appliance,0,0,.105)
box(door,black,.13,0,0,.26,.022,.226,.004)
box(door,glass,.122,-.011,0,.20,.003,.175,.003)
box(door,silver,.22,-.06,0,.026,.024,.155,.004)
for(let z of [-.074,.074])box(door,silver,.22,-.034,z,.026,.052,.016,.003)
const ring=mesh(scene,new T.RingGeometry(.008,.010,40),new T.MeshBasicMaterial({color:0x143533}),0,0,.0018);ring.castShadow=false
const dot=cyl(scene,0x53ffca,0,0,0,.003,.001);dot.castShadow=false
function axes(){
 const c=$('axis').getContext('2d');c.clearRect(0,0,164,164);c.lineWidth=3
 const rot=cam.quaternion.clone().invert()
 for(let [a,color,label] of [[new V(1,0,0),'#ff887c','X'],[new V(0,1,0),'#78efbd','Y'],[new V(0,0,1),'#7ebaff','Z']]){
  a.applyQuaternion(rot);let x=82+51*a.x,y=82-51*a.y;c.strokeStyle=c.fillStyle=color;c.beginPath();c.moveTo(82,82);c.lineTo(x,y);c.stroke();c.beginPath();c.arc(x,y,14,0,7);c.fill();c.fillStyle='#202630';c.font='bold 19px monospace';c.textAlign='center';c.fillText(label,x,y+7)
 }
}
function pose(obj,p){obj.position.set(...p.slice(0,3));obj.quaternion.set(p[4],p[5],p[6],p[3])}
const tilt=new T.Quaternion().setFromAxisAngle(new V(1,0,0),Math.PI)
export function render(s){
 if(toss!==!!s.toss||oven!==(s.scene==='oven')||board!==!!s.board){
  toss=!!s.toss;oven=s.scene==='oven';board=!!s.board;changeView('orbit')
 }
 orbit.update()
 const stamp=s.bodies.flat().map(x=>Math.round(x*50000)).join()+':'+(s.toss?.trace.length||0)
 if(!dirty&&lastPose===stamp&&!board)return
 dirty=false;lastPose=stamp
 blocks.visible=ring.visible=dot.visible=!oven&&!board&&!toss;appliance.visible=oven
 robot.forEach((o,i)=>{o.visible=!(board&&view==='top');pose(o,s.bodies[i])})
 updateToss(s)
 updateBoard(s,robot[8],view)
 if(oven){
  pose(door,s.bodies[11])
  pose(can,s.bodies[12])
  landing.position.set(...s.goal,0)
  shadow.position.set(...s.can.slice(0,2),.001)
  shadow.material.opacity=Math.max(0,1-(s.can[2]-.055)*13)
 }else if(!board&&!toss)cubes.forEach((o,i)=>{
  pose(o,s.bodies[i+11]);shadows[i].position.set(o.position.x,o.position.y,.001);shadows[i].material.opacity=Math.max(0,1-(o.position.z-.022)*10)
 })
 if(!toss){ring.position.set(s.tcp[0],s.tcp[1],.0017);dot.position.copy(ring.position)}
 const hand=robot[8]
 wcam.position.copy(hand.position).add(new V(0,0,.017).applyQuaternion(hand.quaternion))
 wcam.quaternion.copy(hand.quaternion).multiply(tilt).multiply(new T.Quaternion().setFromAxisAngle(new V(0,0,1),oven?-Math.PI/2:Math.PI/2))
 if(board){
  const [x,y,z]=s.tcp
  wcam.position.set(x+.086,y,z+.039)
  wcam.lookAt(x,y,z-.082)
 }
 if(toss&&['flight','miss','hit'].includes(s.toss.phase)){
  wcam.position.set(.77,.13,.40)
  wcam.lookAt(1.09,.13,.14)
 }
 main.render(scene,cam)
 if(board)robot.forEach(o=>o.visible=true)
 wrist.render(scene,wcam);axes()
}
