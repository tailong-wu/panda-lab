"""A contact-driven throw. Only the evaluator configures the ball, never the pad."""
import secrets

import numpy as np

MIN_GRAMS, MAX_GRAMS = 50, 500
RADIUS = .03
RIM = .19
HALF = .094
CENTER = np.array([1.09, .13])
FLOOR = .025
START = np.array([.345, 0., .15, 0., 0.])


def arena(grams):
    if grams is None:
        grams = MIN_GRAMS + secrets.randbelow(MAX_GRAMS - MIN_GRAMS + 1)
    if type(grams) is not int or not MIN_GRAMS <= grams <= MAX_GRAMS:
        raise ValueError('invalid ball setting')
    x, y = CENTER
    scene = f"""
    <geom name="ground" type="plane" pos="0 0 -.22" size="0 0 .01"/>
    <geom name="base" type="box" pos="{x} {y} {FLOOR/2}" size="{HALF+.01} {HALF+.01} {FLOOR/2}"/>
    <body name="ball" pos=".345 0 {RADIUS}">
      <freejoint/>
      <geom name="ball" type="sphere" size="{RADIUS}" mass="{grams/1000}"
         friction="2 .008 .001" condim="6" solref=".005 1"/>
    </body>"""
    for sign in [-1, 1]:
        offset = sign * (HALF + .005)
        scene += f"""
        <geom type="box" pos="{x+offset} {y} {RIM/2}" size=".005 {HALF+.01} {RIM/2}"/>
        <geom type="box" pos="{x} {y+offset} {RIM/2}" size="{HALF} .005 {RIM/2}"/>"""
    return scene


class Toss:
    def __init__(self, model, previous=None):
        self.ball = model.geom('ball').id
        self.fingers = {model.body(name).id for name in ('left_finger', 'right_finger')}
        self.clock = previous.clock if previous else 'live'
        self.attempts = previous.attempts if previous else 0
        self.phase = 'idle'
        self.feedback = ''
        self.trace = []
        self.release = None
        self.peak = 0.
        self.stable = self.frames = 0
        self.crossed = self.entered = self.grasped = self.grounded = False
        self.error = None
        self.slipped = False

    @staticmethod
    def move(target, axes, dt):
        # Only integrate the current input. No waypoints, release timer or aim assist.
        dx, dy, dz, vertical, horizontal = axes
        fast = 3.65 / max(1., np.hypot(horizontal, vertical))
        return target + dt * np.array([.24*dx + fast*horizontal, .24*dy,
                                       .18*dz + fast*vertical, 0., 0.])

    def finish(self, success, message):
        self.phase = 'hit' if success else 'miss'
        self.feedback = message

    def observe(self, lab):
        # Called at the contact solver's 2 ms rate. No position or velocity writes.
        d, m = lab.d, lab.m
        p, v = d.qpos[9:12], d.qvel[9:12]
        touching = set()
        for c in d.contact:
            a, b = c.geom
            if self.ball in (a,b) and c.dist <= 0:
                other = b if a == self.ball else a
                touching.add(m.geom_bodyid[other])
                if m.geom(other).name in ('desk', 'ground') and self.release is not None:
                    self.grounded = True
        lab.held = 'ball' if lab.closed and self.fingers <= touching else None
        if self.phase in ('idle', 'held', 'lift'):
            if lab.held:
                self.grasped = self.grasped or bool(p[2] > .05)
                self.phase = 'lift' if self.grasped else 'held'
            elif self.grasped and not (self.fingers & touching):
                self.slipped = lab.closed
                self.phase = 'release'
            elif not self.grasped:
                self.phase = 'idle'
        if self.phase == 'release':
            self.attempts += 1
            self.release = p.copy()
            self.trace.append(p.round(4).tolist())
            self.phase = 'flight'
        if self.phase != 'flight':
            return
        self.peak = max(self.peak, p[2])
        if not self.crossed and v[2] < 0 and p[2] <= RIM:
            self.crossed = True
            self.error = (p[:2]-CENTER).copy()
            self.entered = bool(not self.slipped and not self.grounded and self.release[0] < .70
                                and self.peak > max(RIM + RADIUS, self.release[2] + .04)
                                and p[0]-self.release[0] > .35
                                and max(abs(self.error)) <= HALF)
        inside = (self.entered and not self.grounded and max(abs(p[:2]-CENTER)) < HALF
                  and abs(p[2]-FLOOR-RADIUS) < .003 and np.linalg.norm(v) < .04)
        self.stable = self.stable + 1 if inside else 0

    def update(self, lab):
        if self.phase == 'flight':
            self.frames += 1
            if not self.crossed:
                self.trace.append(lab.d.qpos[9:12].round(4).tolist())
            if self.stable >= 125:
                self.finish(True, '命中并停稳')
            elif self.grounded or self.frames >= 175:
                reason = '擦框弹出'
                if self.error is not None:
                    x, y = self.error
                    if abs(x) >= abs(y):
                        reason = '距离不足' if x < 0 else '投得太远'
                    else:
                        reason = '偏左' if y > 0 else '偏右'
                if self.peak < self.release[2] + .04:
                    reason = '未向上抛出'
                self.finish(False, '球已滑脱' if self.slipped else reason)
        lab.done = [self.grasped, self.phase == 'hit']

    def status(self, lab):
        p = lab.d.qpos[9:12]
        velocity = lab.d.qvel[9:12]
        return dict(phase=self.phase, attempts=self.attempts, feedback=self.feedback,
                    trace=self.trace, clock=self.clock, ball=p.round(4).tolist(),
                    velocity=velocity.round(2).tolist(), center=CENTER.tolist(), rim=RIM)
