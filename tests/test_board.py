import unittest

from server import command
from sim import Lab


class DrawingTests(unittest.TestCase):
    def setUp(self):
        self.lab = Lab()
        self.send(op='reset', scene='board', mode='free')

    def send(self, **msg):
        command(self.lab, msg)

    def advance(self, frames):
        for _ in range(frames):
            self.lab.tick()
        return self.lab.state()

    def test_templates(self):
        for mode, count in [('star', 1), ('cat', 13)]:
            with self.subTest(mode=mode):
                self.send(op='demo', scene='board', mode=mode)
                self.assertTrue(self.lab.state()['demo'])
                for _ in range(4000):
                    self.lab.tick()
                    if not self.lab.board.motion:
                        break
                state = self.advance(50)
                self.assertEqual(state['done'], [True, True])
                self.assertFalse(state['demo'])
                self.assertFalse(state['board']['contact'])
                self.assertEqual(state['board']['count'], count)

    def test_contact_and_lift(self):
        self.send(axes=[1, 0, 0, 0, 0], ms=250)
        self.assertEqual(self.advance(80)['board']['count'], 0)
        self.send(grip='close')
        self.advance(60)
        self.send(axes=[0, 1, 0, 0, 0], ms=300)
        self.assertEqual(self.advance(80)['board']['count'], 1)
        self.send(grip='open')
        self.assertFalse(self.advance(60)['board']['contact'])
        path = self.lab.board.strokes[0][1]
        self.assertGreater(path[-1][1] - path[0][1], 35)
        size = len(path)
        self.send(axes=[-1, 0, 0, 0, 0], ms=300)
        self.advance(80)
        self.assertEqual(len(path), size)

    def test_plot_and_edit(self):
        self.send(op='demo', mode='cat')
        self.advance(250)
        self.send(op='stop')
        self.send(op='clear')
        self.advance(50)
        self.send(op='ink', color=2)
        self.send(op='plot', points=[[-50, 10], [50, 10]])
        self.assertFalse(self.lab.state()['demo'])
        with self.assertRaises(ValueError):
            self.send(op='plot', points=[[0, 0]])
        self.assertFalse(self.advance(400)['board']['plotting'])
        strokes = self.lab.board.snapshot()['strokes']
        self.assertEqual(strokes[0][0], 2)
        self.assertAlmostEqual(strokes[0][1][-1][0], 50, delta=4)
        self.send(op='trace', mode='star')
        self.assertEqual(len(strokes), 1)
        self.send(op='undo')
        self.assertEqual(self.advance(10)['board']['coverage'], 0)
        self.assertEqual(self.lab.board.snapshot()['strokes'], [])

    def test_invalid_inputs(self):
        for points in [[], [[207, 0]], [[0, float('nan')]], [[0, 0]] * 257,
                       [[-200, 0], [200, 0]] * 6]:
            with self.assertRaises(ValueError):
                self.send(op='plot', points=points)
        self.send(op='reset', scene='oven')
        with self.assertRaises(ValueError):
            self.send(op='clear')
