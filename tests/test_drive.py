import math
import unittest

import numpy as np

from drive import StickDrive, DEAD_ZONE, FINE
from server import command
from sim import DT, Lab


class StickDriveTests(unittest.TestCase):
    def speeds(self, radius, fine=False):
        drive = StickDrive()
        axes = np.array([radius, 0., 0., 0., radius])
        return np.array([drive.sample(axes, DT, fine).copy() for _ in range(20)])

    def test_larger_radius_increases_acceleration_and_speed_cap(self):
        self.assertFalse(self.speeds(DEAD_ZONE).any())
        samples = [self.speeds(r) for r in (.25, .5, .75, 1.)]
        for a,b in zip(samples, samples[1:]):
            for i in [0,4]:
                self.assertLess(a[0,i], b[0,i])
                self.assertLess(a[1,i]-a[0,i], b[1,i]-b[0,i])
                self.assertLess(a[-1,i], b[-1,i])
        np.testing.assert_allclose(samples[-1][:8,0], np.arange(1,9)/8)
        np.testing.assert_allclose(samples[-1][8:,0], 1.)
        np.testing.assert_allclose(self.speeds(.5, True), self.speeds(.5)*FINE)

    def test_radial_dead_zone_and_diagonal(self):
        drive = StickDrive()
        self.assertFalse(drive.sample(np.array([.05,.05,0.,0.,0.]), DT).any())
        for _ in range(12):
            vx,vy,z,u,v = drive.sample(np.array([.6,.8,.3,1.,1.]), DT)
            self.assertAlmostEqual(math.hypot(vx,vy), math.hypot(u,v))
            self.assertAlmostEqual(vx/vy, .75)
            self.assertAlmostEqual(z, .3)
        self.assertAlmostEqual(math.hypot(vx,vy), 1.)

    def test_brake_and_reverse(self):
        drive = StickDrive()
        for _ in range(8):
            drive.sample(np.array([1.,0.,0.,1.,0.]), DT)
        drive.sample(np.array([0.,0.,0.,-1.,0.]), DT)
        self.assertEqual(drive.levels(), [0.,12.5])
        self.assertLess(drive.velocity[3], 0)
        drive.clear()
        self.assertEqual(drive.levels(), [0.,0.])


class DriveIntegrationTests(unittest.TestCase):
    def test_step_and_repeated_commands_match_live(self):
        lab = Lab(170, blind=True)
        stick = dict(op='stick', axes=[.6,.8,0,0,0])
        command(lab, dict(stick,ms=80))
        for _ in range(8):
            lab.tick()
        position = lab.target.copy()
        self.assertEqual(lab.state()['drive'], [100.,0.])
        lab.tick()
        self.assertEqual(lab.state()['drive'], [0.,0.])
        command(lab, {'op':'reset'})
        command(lab, {'op':'clock','mode':'step'})
        for _ in range(8):
            command(lab, dict(stick,ms=10))
        np.testing.assert_allclose(lab.target, position)
        command(lab, {'op':'stop'})
        self.assertEqual(lab.state()['drive'], [0.,0.])
        command(lab, dict(stick,ms=10))
        self.assertEqual(lab.state()['drive'], [12.5,0.])

    def test_browser_controls_all_scenes_and_preserve_velocity_api(self):
        lab = Lab()
        for scene in ['blocks','board','oven','toss']:
            command(lab, {'op':'reset','scene':scene})
            command(lab, {'op':'stick','axes':[1,0,0,0,0],'ms':100})
            lab.tick()
            self.assertEqual(lab.state()['drive'], [12.5,0.])
        command(lab, {'op':'reset','scene':'blocks'})
        origin = lab.target.copy()
        command(lab, {'op':'pad','axes':[.5,0,0,0,0],'ms':500})
        for _ in range(50):
            lab.tick()
        self.assertAlmostEqual(lab.target[1]-origin[1], .06)
