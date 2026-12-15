"""Panda Lab: MuJoCo rigid-body simulation and Cartesian gamepad controller."""
from pathlib import Path
from math import sin,cos,radians,degrees
import mujoco as mj
import numpy as np
from drive import StickDrive
from toss import Toss, arena, START as TOSS_START
from drawing import Board, BOARD_XML, PEN_XML, template, UP

ROOT=Path(__file__).resolve().parent
DT=.01
START=[[.36,-.135],[.56,-.135]]
GOALS=[[.36,.135],[.56,.135]]
HINGE=np.array([.38,.14,.12])
CAN_GOAL=np.array([.595,-.085])
SPEED=np.array([.24,.24,.18,95.,95.])
def rz(a):
    c,s=cos(radians(a)),sin(radians(a))
    return np.array([[c,-s,0],[s,c,0],[0,0,1.]])
def handle(angle):
    return HINGE+rz(-angle)@[.22,-.06,0]
def orientation(oven,pitch,yaw):
    c,s=cos(radians(pitch)),sin(radians(pitch))
    local=np.array([[0.,1,0],[c,0,s],[s,0,-c]])
    return rz(-yaw if oven else -90-yaw)@local

def model(oven,drawing=False,throwing=False,grams=None):
    xml=(ROOT/'model/panda.xml').read_text().replace('meshdir="assets"',f'meshdir="{ROOT}/model/assets"')
    scene='<geom name="desk" type="box" pos=".34 0 -.024" size=".51 .46 .024"/>'
    if throwing:
        scene+=arena(grams)
    elif drawing:
        scene+=BOARD_XML
        xml=xml.replace('<site name="tcp"',PEN_XML+'<site name="tcp"')
    elif oven:
        scene+="""
        <geom type="box" pos=".5475 .36 .12" size=".1675 .01 .12"/>
        <geom type="box" pos=".5475 .26 .009" size=".1675 .1 .009"/>
        <geom type="box" pos=".5475 .26 .231" size=".1675 .1 .009"/>
        <geom type="box" pos=".389 .26 .12" size=".009 .1 .111"/>
        <geom type="box" pos=".668 .26 .12" size=".045 .1 .111"/>
        <geom type="box" pos=".676 .155 .12" size=".032 .009 .113"/>
        <geom name="tray" type="cylinder" pos=".532 .211 .023" size=".051 .005"/>
        <body name="door" pos=".38 .14 .12">
          <joint name="hinge" type="hinge" axis="0 0 -1" range="0 1.38" damping=".048" frictionloss=".045"/>
          <geom name="glass" type="box" pos=".13 0 0" size=".13 .011 .113" mass=".42"/>
          <geom name="handle" type="box" pos=".22 -.06 0" size=".013 .012 .077" mass=".07" friction="2 .01 .001"/>
          <geom type="box" pos=".22 -.034 .074" size=".013 .024 .008" mass=".01"/>
          <geom type="box" pos=".22 -.034 -.074" size=".013 .024 .008" mass=".01"/>
        </body>
        <body name="can" pos=".532 .194 .083">
          <freejoint/>
          <geom name="can" type="cylinder" size=".027 .055" mass=".085"
            solref=".005 1" condim="4" friction="1.6 .006 .001"/>
        </body>"""
    else:
        for name,(x,y) in zip(['orange','blue'],START):
            scene+=f"""<body name="{name}" pos="{x} {y} .022">
              <freejoint/><geom name="{name}" type="box" size=".022 .022 .022"
              mass=".052" solref=".006 1" friction="1.35 .004 .001" condim="4"/>
            </body>"""
    return mj.MjModel.from_xml_string(xml.replace('</worldbody>',scene+'</worldbody>'))

class Lab:
    def __init__(self,grams=None,blind=False):
        self.blind=blind
        self.toss=None
        self.models={"blocks":model(False),"oven":model(True),"board":model(False,True),"toss":model(False,throwing=True,grams=grams)}
        self.models["toss"].actuator_biasprm[:7,2]*=.26
        # A shorter servo response keeps corners crisp on the board.
        self.models["board"].actuator_biasprm[:7,2]*=.48
        self.reset("toss" if blind else False)
    def reset(self,oven=None,demo=False,mode=None):
        if oven is not None:
            self.scene=oven if isinstance(oven,str) else ('oven' if oven else 'blocks')
        self.oven=self.scene=='oven'
        if mode is None:mode=self.board.mode if getattr(self,'board',None) else 'cat'
        self.board=Board(mode) if self.scene=='board' else None
        self.m=m=self.models[self.scene]
        self.toss=Toss(m,self.toss) if self.scene=='toss' else None
        self.d=d=mj.MjData(m)
        self.ik=mj.MjData(m)
        self.jac=np.zeros((6,m.nv))
        self.target=np.array([.47,-.06,.175,0.,0.] if self.oven else [.46,0,.165,0.,0.])
        self.q=np.array([-.1,.03,-.03,-2.48,0,2.51,-.91] if self.oven else [0,.01,0,-2.53,0,2.53,.785])
        if self.toss:self.target=TOSS_START.copy()
        if self.board:
            self.target=np.array([.45,0,UP,0.,0.])
            self.nib=m.geom('nib').id
            self.surface=m.geom('board').id
            if demo:
                self.board.plot(self.board.lines or template('cat'),(0,0),demo=True)
        for _ in range(12):self.solve(self.target)
        d.qpos[:7]=d.ctrl[:7]=self.q
        d.qpos[7:9]=d.ctrl[7:9]=.009 if self.board else .04
        mj.mj_forward(m,d)
        self.closed=False
        self.held=None
        self.arc=None
        self.limited=False
        self.drive=StickDrive()
        self.analog=self.fine=False
        self.axes=np.zeros(5)
        self.input_left=0
        self.plan=self.make_plan() if demo and not self.board and not self.toss else []
        self.elapsed=0
        self.assisting=False
        self.done=[False,False]
        self.extracted=False
        self.stable=[0]*len(self.done)
        self.contacts=[set(),set()]
    def solve(self,t):
        # Damped least-squares IK. An independent scratch Data never moves the simulated arm.
        m,d=self.m,self.ik
        goal=orientation(self.oven,*t[3:])
        for _ in range(4):
            d.qpos[:7]=self.q
            mj.mj_kinematics(m,d)
            mj.mj_comPos(m,d)
            i=m.body('hand').id
            rot=d.xmat[i].reshape(3,3)
            point=d.xpos[i]+rot[:,2]*.103
            a=goal@rot.T
            err=np.array([*(t[:3]-point),(a[2,1]-a[1,2])*.5,(a[0,2]-a[2,0])*.5,(a[1,0]-a[0,1])*.5])
            if err@err<1e-11:return True
            mj.mj_jac(m,d,self.jac[:3],self.jac[3:],point,i)
            j=self.jac[:,:7]
            step=j.T@np.linalg.solve(j@j.T+.00025*np.eye(6),err)
            self.q=np.clip(self.q+np.clip(step,-.06,.06),m.jnt_range[:7,0]+.004,m.jnt_range[:7,1]-.004)
        return err@err<1e-7
    def oven_path(self,phase,angle=75):
        """Cartesian waypoints. The handle and can move only through contact."""
        plan=[]
        def move(t,seconds,close=False):
            plan.append((np.array(t,dtype=float),round(seconds/DT),close))
        def reach(x,y,z,secs,grip=False,yaw=0):
            move([x,y,z,90,yaw],secs,grip)
        if phase=='handle':
            reach(.47,-.06,.175,1.35)
            reach(.6,-.05,.12,1.05)
            reach(.6,.08,.12,1.1)
            reach(.6,.08,.12,.4)
        elif phase=='open':
            reach(.6,.08,.12,.58,True)
            for a in range(1,76):
                move([*handle(a),90,a],.04,True)
            move([*handle(75),90,75],.45,True)
            move([*handle(75),90,75],.55)
        elif phase=='align':
            move([*(handle(angle)-rz(-angle)@[0,.042,0]),90,angle],.6)
            reach(.34,-.193,.123,1,False,angle)
            reach(.39,-.193,.123,1.5)
            reach(.595,-.193,.105,1.24)
            reach(.595,.085,.088,1.85)
            reach(.532,.132,.088,.65)
            reach(.532,.194,.088,1.25)
            reach(.532,.194,.088,.38)
        elif phase=='extract':
            reach(.532,.194,.088,.48,True)
            reach(.532,.194,.128,.65,True)
            reach(.532,.132,.128,1.1,True)
            reach(.595,.085,.128,.65,True)
            reach(*CAN_GOAL,.128,1.1,True)
            reach(*CAN_GOAL,.063,.85,True)
            reach(*CAN_GOAL,.063,.36,True)
        elif phase=='release':
            reach(*CAN_GOAL,.063,.55)
            reach(.595,-.18,.08,1.0)
        return plan
    def assist_option(self):
        if not self.oven or self.plan or self.done[1]:return None
        angle=degrees(self.d.qpos[9])
        if not self.done[0] and not self.closed and angle<3 and np.linalg.norm(self.target[:3]-[.47,-.06,.175])<.036:
            return 'handle'
        if not self.done[0] or angle<69:return None
        if not self.closed and np.linalg.norm(self.target[:3]-handle(angle))<.055 and abs(self.target[4]-angle)<12:
            return 'align'
        if self.held=='can' and np.linalg.norm(self.d.body('can').xpos-[.532,.194,.083])<.024:
            return 'extract'
        return None
    def assist(self):
        phase=self.assist_option()
        if not phase:return
        self.plan=self.oven_path(phase,degrees(self.d.qpos[9]))
        self.elapsed=self.input_left=0
        self.assisting=True
    def make_plan(self):
        plan=[]
        def move(t,seconds,close=False):plan.append((np.array(t,dtype=float),round(seconds/DT),close))
        if self.oven:
            for phase in ('handle','open','align','extract','release'):
                plan.extend(self.oven_path(phase))
        else:
            for (x,y),(gx,gy) in zip(START,GOALS):
                def pose(x,y,z):return [x,y,z,0,0]
                move(pose(x,y,.145),1.35)
                move(pose(x,y,.022),1.12)
                move(pose(x,y,.022),.32)
                move(pose(x,y,.022),.48,True)
                move(pose(x,y,.145),1.08,True)
                move(pose(gx,gy,.145),1.84,True)
                move(pose(gx,gy,.024),1.04,True)
                move(pose(gx,gy,.024),.32,True)
                move(pose(gx,gy,.024),.42)
                move(pose(gx,gy,.155),1.08)
        return plan
    def control(self,axes,grip=None,ms=160,*,analog=False,fine=False):
        self.analog=analog or self.toss is not None
        self.fine=fine
        if not self.analog:self.drive.clear()
        self.plan=[]
        self.assisting=False
        self.axes=np.clip(axes,-1,1)
        self.input_left=round(ms/10)
        if self.board:
            self.board.cancel()
            if grip is not None:self.board.down=not self.board.down if grip=='toggle' else grip=='close'
            return
        if grip is not None:
            self.closed=not self.closed if grip=='toggle' else grip=='close'
            if not self.closed:self.arc=None
    def next_target(self):
        axes=None
        if self.input_left>0:
            self.input_left-=1
            axes=self.drive.sample(self.axes,DT,self.fine) if self.analog else self.axes
        else:
            self.drive.clear()
        if self.toss:
            return self.target if axes is None else self.toss.move(self.target,axes,DT)
        if self.board:
            return self.board.target(self.target,axes if axes is not None else (0,0,0,0,0))
        if self.plan:
            end,n,self.closed=self.plan[0]
            if not self.elapsed:self.origin=self.target.copy()
            self.elapsed+=1
            u=self.elapsed/n
            if n>5:u=u*u*(3-2*u)
            t=self.origin+(end-self.origin)*u
            if self.elapsed>=n:self.plan.pop(0);self.elapsed=0
            return t
        if axes is None:return self.target
        dx,dy,dz,dp,dr=axes*SPEED*DT
        if self.oven and self.held=='handle' and self.closed:
            # Project the stick onto the handle arc while both pads are engaged.
            if self.arc is None:self.arc=degrees(self.d.qpos[9])
            a=radians(self.arc)
            self.arc=np.clip(self.arc+dr*.45-degrees((dx*sin(a+.266)+dy*cos(a+.266))/.228),0,76)
            return np.array([*handle(self.arc),90,self.arc])
        self.arc=None
        return self.target+([dx,dy,dz,dp,dr] if self.oven else [-dy,dx,dz,dp,dr])
    def tick(self):
        d,m=self.d,self.m
        if self.toss and self.toss.phase in ('miss','hit'):
            self.drive.clear()
            return
        t=self.next_target()
        lo=[.31,-.23,.022,0,-82] if self.oven else [.24,-.31,.021,0,-85]
        hi=[.69,.302,.365,90,85] if self.oven else [.68,.31,.365,90,85]
        if self.board:lo,hi=[.314,-.206,.097,0,0],[.586,.206,.135,0,0]
        if self.toss:lo,hi=[.27,-.16,.025,0,0],[.64,.16,.39,0,0]
        bound=np.clip(t,lo,hi)
        self.limited=not np.allclose(t,bound,atol=1e-6)
        if not np.array_equal(self.target,bound):
            prev=self.q.copy()
            if self.solve(bound) and max(abs(self.q-prev))<(.15 if self.toss else .09):
                self.target=bound
            else:self.q=prev;self.limited=True
        d.ctrl[:7]=self.q
        d.ctrl[7:9]=0 if self.closed else .04
        if self.toss:
            for _ in range(5):
                mj.mj_step(m,d)
                self.toss.observe(self)
            self.toss.update(self)
            return
        if self.board:d.ctrl[7:9]=.009
        if self.board:
            contact=None
            for _ in range(5):
                mj.mj_step(m,d)
                if any(set(c.geom)=={self.nib,self.surface} and c.dist<=0 for c in d.contact):
                    contact=d.geom_xpos[self.nib].copy()
            self.board.record(contact if contact is not None else d.geom_xpos[self.nib],contact is not None)
            info=self.board.status()
            self.done=[info['coverage']>=90,info['accuracy']>=80 and not self.board.down and contact is None]
            return
        mj.mj_step(m,d,nstep=5)
        contacts=[set(),set()]
        for c in d.contact:
            a,b=c.geom
            for g,o in [(a,b),(b,a)]:
                i=m.geom_bodyid[g]-m.body('left_finger').id
                if i in (0,1) and m.geom(o).name in ('orange','blue','handle','can'):contacts[i].add(m.geom(o).name)
        self.contacts=contacts
        both=contacts[0]&contacts[1]
        self.held=next(iter(both),None) if self.closed else None
        if self.oven:
            can=d.body('can')
            p=can.xpos
            opened=self.done[0] or (degrees(d.qpos[9])>=70 and not self.closed)
            if self.done[0] and self.held=='can' and p[1]<.10 and p[2]>.066:
                self.extracted=True
            placed=(self.extracted and not self.closed and p[2]<.057 and can.xmat[8]>.97
                    and np.linalg.norm(p[:2]-CAN_GOAL)<.042 and np.linalg.norm(d.qvel[10:])<.04)
            passed=[opened,placed]
        else:
            passed=[]
            for i,name in enumerate(['orange','blue']):
                p=d.body(name).xpos
                passed.append(max(abs(p[:2]-GOALS[i]))<.034 and p[2]<.024 and self.held!=name and np.linalg.norm(d.qvel[9+6*i:12+6*i])<.02)
        for i,ok in enumerate(passed):
            self.stable[i]=self.stable[i]+1 if ok else 0
            self.done[i]=self.stable[i]>=20
    def state(self):
        d=self.d
        if self.blind:
            # Only render poses and task observations leave the evaluator process.
            return dict(scene='toss',blind=True,drive=self.drive.levels(),toss=self.toss.status(self),done=self.done.copy(),
                        tcp=d.site_xpos[0].round(4).tolist(),closed=self.closed,held=self.held,
                        width=round(1000*sum(d.qpos[7:9]),1),limit=self.limited,time=round(d.time,3),
                        bodies=np.column_stack((d.xpos[1:],d.xquat[1:])).round(4).tolist())
        return dict(scene=self.scene,blind=self.blind,drive=self.drive.levels(),toss=self.toss.status(self) if self.toss else None,board=self.board.status() if self.board else None,time=round(d.time,3),
            bodies=np.column_stack((d.xpos[1:],d.xquat[1:])).round(6).tolist(),
            tcp=d.site_xpos[0].round(5).tolist(),target=self.target.round(5).tolist(),
            width=round(1000*sum(d.qpos[7:9]),1),closed=self.closed,held=self.held,
            assist=self.assist_option(),assisting=self.assisting and bool(self.plan),
            can=d.body('can').xpos.round(5).tolist() if self.oven else None,
            goal=CAN_GOAL.tolist() if self.oven else None,extracted=self.extracted,
            door=round(degrees(d.qpos[9]),1) if self.oven else None,
            done=[bool(x) for x in self.done],demo=bool((self.plan and not self.toss) or (self.board and self.board.motion and self.board.running_demo)),limit=self.limited,
            joints=d.qpos[:7].round(6).tolist())
