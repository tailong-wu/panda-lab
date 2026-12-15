import unittest
from server import command
from sim import Lab

class SimulationTests(unittest.TestCase):
    def setUp(self):
        self.lab=Lab()

    def advance(self,frames):
        for _ in range(frames):self.lab.tick()
        return self.lab.state()

    def drive(self,axes=None,ms=1000,grip=None):
        command(self.lab,{'axes':axes or [0]*5,'ms':ms,'grip':grip})
        return self.advance(ms//10+55)

    def test_blocks(self):
        command(self.lab,{'op':'demo','scene':'blocks'})
        for obj in ['orange','blue']:
            for _ in range(1000):
                self.lab.tick()
                if self.lab.held==obj and self.lab.d.body(obj).xpos[2]>.12:break
            else:self.fail('no lift: '+obj)
        s=self.advance(800)
        self.assertEqual(s['done'],[True,True])
        self.assertFalse(s['demo'])

    def test_oven(self):
        command(self.lab,{'op':'demo','scene':'oven'})
        self.assertEqual(self.advance(500)['held'],'handle')
        s=self.advance(520)
        self.assertGreater(s['door'],70)
        self.assertEqual(s['done'],[True,False])
        self.assertFalse(s['extracted'])
        s=self.advance(790)
        self.assertEqual(s['held'],'can')
        self.assertGreater(s['can'][2],.11)
        s=self.advance(250)
        self.assertTrue(s['extracted'])
        self.assertLess(s['can'][1],0)
        self.assertEqual(s['done'],[True,False])
        s=self.advance(400)
        self.assertTrue(all(s['done']))
        self.assertFalse(s['demo'])
        self.assertAlmostEqual(s['can'][2],.055,places=3)
        self.assertIsNone(s['held'])

    def test_stick_oven(self):
        self.lab.reset(True)
        self.drive([0,0,0,1,0])
        self.drive([.13/.24,0,-.055/.18,0,0])
        self.drive([0,.14/.24,0,0,0])
        self.assertEqual(self.drive(grip='close',ms=100)['held'],'handle')
        self.assertGreater(self.drive([0,0,0,0,1],ms=2000)['door'],70)
        self.assertTrue(self.drive(grip='open',ms=100)['done'][0])

    def test_assisted_pickup(self):
        for duration in (1700,2000):
            self.lab.reset(True)
            def assist(name):
                self.assertEqual(self.lab.state()['assist'],name)
                command(self.lab,{'op':'assist'})
                self.assertTrue(self.lab.state()['assisting'])
                while self.lab.plan:self.lab.tick()
                return self.lab.state()
            assist('handle')
            self.assertEqual(self.drive(grip='close',ms=100)['held'],'handle')
            self.drive([0,0,0,0,1],ms=duration)
            self.assertEqual(self.drive(grip='open',ms=100)['done'],[True,False])
            assist('align')
            self.assertEqual(self.drive(grip='close',ms=100)['held'],'can')
            s=assist('extract')
            self.assertTrue(s['extracted'])
            self.assertEqual(s['done'],[True,False])
            self.assertEqual(self.drive(grip='open',ms=100)['done'],[True,True])
            self.lab.reset(True)
            self.assertFalse(self.lab.state()['extracted'])
            self.assertEqual(self.lab.state()['done'],[False,False])

    def test_stop_and_limits(self):
        command(self.lab,{'op':'demo'})
        self.advance(40)
        s=self.drive([1,0,0,0,0],100)
        self.assertFalse(s['demo'])
        self.assertEqual(s['target'],self.advance(100)['target'])
        self.assertGreaterEqual(self.drive([0,0,-1,0,0],1500)['target'][2],.021)
        for axes in [[2]*5,[0]*4,[float('nan')]*5]:
            with self.assertRaises(ValueError):command(self.lab,{'axes':axes})
