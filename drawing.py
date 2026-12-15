"""Drawing coordinates are millimetres from the centre of the board, +Y up."""
from math import cos, sin, pi, hypot, ceil
import numpy as np

# The board surface is at 18 mm. Tip radius + offset below TCP is 82 mm.
BOARD_XML = '<geom name="board" type="box" pos=".45 0 .009" size=".15 .22 .009" friction=".08 .001 .0001"/>'
PEN_XML = '''<geom name="nib" type="sphere" size=".003" pos="0 0 .182"
    mass=".012" friction=".06 .001 .0001" solref=".008 1" solimp=".55 .75 .001" priority="1"/>'''
UP=.128
DOWN=.0986
COLORS=['#22375b','#2466e8','#059a79','#f05272','#f18a22']
MODES=('cat','star','free')

def curve(*points):
    out=[points[0]]
    for a,b,c,d in zip(points[::3],points[1::3],points[2::3],points[3::3]):
        for i in range(1,17):
            t=i/16
            out.append(tuple(round((1-t)**3*w+3*t*(1-t)**2*x+3*t*t*(1-t)*y+t**3*z,2)
                             for w,x,y,z in zip(a,b,c,d)))
    return out

def template(mode):
    if mode=='free':return []
    if mode=='star':
        return [(1,[(round(r*cos(pi/2+i*pi/5),2),round(r*sin(pi/2+i*pi/5),2))
                    for i in range(11) for r in [114 if i%2==0 else 51]])]
    # One outline, two inner ears, sleeping eyes, nose, mouth and whiskers.
    return [
        (0,curve((-107,23),(-111,53),(-110,91),(-104,104),
                 (-94,105),(-61,79),(-47,64),(-17,72),(17,72),(47,64),
                 (61,79),(94,105),(104,104),(110,91),(111,53),(107,23),
                 (149,-44),(109,-99),(0,-99),(-109,-99),(-149,-44),(-107,23))),
        (3,[(-91,48),(-90,76),(-68,58)]),(3,[(68,58),(90,76),(91,48)]),
        (0,curve((-76,-4),(-68,17),(-43,17),(-35,-4))),
        (0,curve((35,-4),(43,17),(68,17),(76,-4))),
        (3,[(-11,-14),(11,-14),(0,-24),(-11,-14)]),
        (0,curve((-29,-34),(-22,-48),(-4,-43),(0,-27),(4,-43),(22,-48),(29,-34))),
        (4,[(-69,-26),(-53,-26)]),(4,[(53,-26),(69,-26)]),
        (0,[(-88,-21),(-161,-8)]),(0,[(-87,-40),(-155,-53)]),
        (0,[(88,-21),(161,-8)]),(0,[(87,-40),(155,-53)])]

def samples(path):
    yield path[0]
    for (x,y),(u,v) in zip(path,path[1:]):
        n=max(1,ceil(hypot(u-x,v-y)/2))
        for i in range(1,n+1):yield (x+(u-x)*i/n,y+(v-y)*i/n)

def pose(x,y,z):
    return np.array([.45-y*.001,x*.001,z,0.,0.])

class Board:
    def __init__(self,mode):
        self.mode=mode
        self.lines=template(mode)
        self.reference=np.array([pt for _,line in self.lines for pt in samples(line)])
        self.color=1
        self.strokes=[]
        self.down=False
        self.contact=False
        self.active=False
        self.hits=np.zeros(len(self.reference),bool)
        self.good=self.total=0
        self.version=0
        self.motion=[]
        self.gap=28.
        self.point=[0,0]
        self.revision=0
        self.delta=[]
        self.running_demo=False

    def set_mode(self,mode):
        self.mode=mode
        self.lines=template(mode)
        self.reference=np.array([pt for _,line in self.lines for pt in samples(line)])
        self.hits=np.zeros(len(self.reference),bool)
        self.rescore()

    def rescore(self):
        self.hits.fill(False)
        self.good=self.total=0
        for _,path in self.strokes:
            for pt in path:self.score(pt)
        self.version+=1
        self.revision+=1
        self.delta.clear()

    def plot(self,paths,start,demo=False):
        # Every segment is executed through the same IK and servos as the sticks.
        self.running_demo=demo
        self.motion=[]
        self.down=False
        x,y=start
        def add(p,z,steps,color):
            self.motion.append((pose(*p,z),steps,color))
        add((x,y),UP,28,self.color)
        for color,path in paths:
            a,b=path[0]
            add((a,b),UP,max(20,ceil(hypot(a-x,b-y)/2.5)),color)
            add((a,b),UP,24,color)
            add((a,b),DOWN,22,color)
            add((a,b),DOWN,24,color)
            for (x1,y1),(x2,y2) in zip(path,path[1:]):
                add((x2,y2),DOWN,max(1,ceil(hypot(x2-x1,y2-y1)/1.45)),color)
            x,y=path[-1]
            add((x,y),DOWN,23,color)
            add((x,y),UP,23,color)
        self.motion.reverse()
        self.elapsed=0

    def target(self,current,axes):
        if self.motion:
            dest,n,color=self.motion[-1]
            if not self.elapsed:self.origin=current.copy()
            self.color=color
            self.down=bool(dest[2]==DOWN)
            self.elapsed+=1
            t=self.elapsed/n
            if self.elapsed==n:
                self.motion.pop()
                if not self.motion:self.running_demo=False
                self.elapsed=0
            return self.origin+(dest-self.origin)*t
        dx,dy,dz,fy,fx=axes
        if abs(dz)>.12:self.down=bool(dz<0)
        z=DOWN if self.down else UP
        delta=np.array([-(dy+.25*fy)*.00145,(dx+.25*fx)*.00145,np.clip(z-current[2],-.0018,.0018),0,0])
        return current+delta

    def cancel(self):
        self.motion=[]
        self.running_demo=False

    def score(self,pt):
        if not len(self.reference):return
        dist=self.reference-pt
        near=dist[:,0]**2+dist[:,1]**2<=9**2
        self.hits|=near
        self.total+=1
        self.good+=int(near.any())

    def undo(self,clear=False):
        self.cancel()
        self.down=False
        self.active=False
        if clear:self.strokes.clear()
        elif self.strokes:self.strokes.pop()
        self.rescore()

    def record(self,nib,touch):
        self.point=[round(float(nib[1]*1000),1),round(float((.45-nib[0])*1000),1)]
        self.gap=round(float(max(0,nib[2]-.021)*1000),1)
        self.contact=touch
        if not touch or not self.down:
            if not self.down or self.gap>.15:self.active=False
            return
        if not self.active or self.strokes[-1][0]!=self.color:
            self.strokes.append((self.color,[]))
            self.active=True
        path=self.strokes[-1][1]
        if path and hypot(self.point[0]-path[-1][0],self.point[1]-path[-1][1])<.7:return
        self.delta.append([self.color if not path else None,*self.point])
        path.append(self.point)
        self.score(self.point)
        self.version+=1

    def status(self):
        coverage=int(100*self.hits.sum()/max(len(self.hits),1))
        accuracy=int(100*self.good/max(self.total,1))
        return dict(mode=self.mode,color=self.color,down=self.down,contact=self.contact,
                    pos=self.point,gap=self.gap,count=len(self.strokes),version=self.version,
                    coverage=coverage,accuracy=accuracy,plotting=bool(self.motion))

    def snapshot(self):
        return dict(colors=COLORS,lines=self.lines,strokes=self.strokes,version=self.version)
