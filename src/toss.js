import * as T from 'three'

const $ = id => document.getElementById(id)
const phases={idle:'待抓取',held:'夹住球',lift:'已提球',flight:'飞行中',hit:'命中',miss:'未命中'}
const mm=v=>Math.round(v*1000)

export function tossUI(s){
 const t=s.toss,p=t.phase,end=p==='hit'||p==='miss',flight=p==='flight'
 const step=t.clock==='step'
 $('status').textContent=phases[p]
 $('grip').querySelector('span').textContent=s.closed?'松开夹爪':'闭合夹爪'
 $('grip').disabled=end
 $('task').textContent=end?t.feedback:'手动投篮'
 $('progress').textContent=t.attempts+' 次出手'
 $('targets').hidden=$('assist').hidden=true
 $('doorhint').hidden=false
 const [x,y,z]=s.tcp
 $('doorhint').textContent='夹爪 '+[x,y,z].map(mm).join(' / ')+' mm · '+(s.closed?'闭合':'张开')+ (step?' · '+s.time.toFixed(2)+' s':'')
 $('notice').hidden=!(end||s.limit)
 $('notice').textContent=p==='hit'?'投篮成功':end?t.feedback+' · 按 R 重试':'已到运动边界'
 document.querySelector('.wrist').classList.toggle('goalCam',flight||end)
 $('cameraTitle').textContent=flight||end?'篮筐相机':'腕部相机'
 $('steps').hidden=!step
 for(const b of document.querySelectorAll('[data-clock]'))b.classList.toggle('on',b.dataset.clock===t.clock)
 $('tossZ').textContent=mm(z)+' mm'
 $('ballSpeed').textContent=Math.hypot(...t.velocity).toFixed(2)+' m/s'
 $('tossPos').textContent='球心 '+t.ball.map(mm).join(' / ')+' mm'
 $('guide').textContent=end?'R 重试，球的质量保持不变。':step?'摇杆和升降可锁定，选时长推进。回中后可空走。':flight?'观察轨迹和落点。':p==='lift'?'右摇杆快速挥臂，空格松手。F 可切换时间模式。':p==='held'?'手动提起球，调整位置。':'对准球心，Q 下降，空格夹紧。F 切换时间模式。'
}

export function createToss({group,mesh,box,cyl,mat,black,steel,pose}){
 const court=group(),ball=group(court),hoop=group(court)
 const teal=mat(0x22dab1,.35,.22),white=mat(0xedfffc),dark=mat(0x163541)
 const orange=mat(0xff681b,.58)
 mesh(ball,new T.SphereGeometry(.030,48,32),orange)
 for(const xyz of [[0,0,0],[Math.PI/2,0,0],[0,Math.PI/2,0]]){
  const seam=mesh(ball,new T.TorusGeometry(.0298,.00072,6,72),black)
  seam.rotation.set(...xyz)
 }
 const halo=mesh(court,new T.RingGeometry(.044,.047,64),white,.345,0,.0006)
 halo.castShadow=false
 // Mark the end of the reachable work area and the open gap to the basket.
 for(let i=-9;i<=9;i++)box(court,white,.64,i*.045,.0005,.005,.024,.001)
 for(let i=0;i<3;i++)for(const sign of [-1,1]){
  const mark=box(court,dark,.705+i*.035,sign*.014,.0005,.009,.037,.001)
  mark.rotation.z=sign*.62
 }
 hoop.position.set(1.09,.13,0)
 box(hoop,black,0,0,-.209,.29,.29,.022,.009)
 box(hoop,steel,0,0,-.101,.077,.077,.20,.009)
 box(hoop,dark,0,0,.0125,.212,.212,.025,.004)
 box(hoop,teal,0,0,.026,.188,.188,.002)
 const glass=new T.MeshStandardMaterial({color:0x64ddd1,roughness:.33,transparent:true,opacity:.19,depthWrite:false,side:T.DoubleSide})
 for(const sign of [-1,1]){
  for(const horizontal of [true,false]){
   const wall=group(hoop)
   wall.rotation.z=horizontal?0:Math.PI/2
   const y=sign*.099
   box(wall,glass,0,y,.105,.19,.009,.16).castShadow=false
   box(wall,teal,0,y,.182,.208,.012,.016,.003)
   box(wall,white,0,y,.171,.204,.011,.004)
   box(wall,steel,0,y,.032,.208,.011,.009)
   for(const x of [-.05,0,.05])box(wall,white,x,y,.10,.002,.003,.136)
  }
  for(const y of [-.099,.099])box(hoop,dark,sign*.099,y,.10,.009,.009,.15,.002)
 }
 const trail=Array.from({length:64},()=>mesh(court,new T.SphereGeometry(.005,10,8),new T.MeshBasicMaterial({color:0xffda8d})))
 return s=>{
  const t=s.toss
  court.visible=!!t
  if(!t)return
  pose(ball,s.bodies[11])
  for(let i=0;i<trail.length;i++){
   const p=t.trace[i*2]
   trail[i].visible=!!p
   if(p)trail[i].position.set(...p)
  }
 }
}
