import json
import unittest
from aiohttp.test_utils import TestClient, TestServer
from evaluator import validate
from sim import Lab
from server import command, create
from toss import CENTER, HALF


class TossTests(unittest.TestCase):
    def tick(self, lab, count):
        for _ in range(count):
            lab.tick()

    def test_no_waypoints_or_auto_release(self):
        lab = Lab(250, blind=True)
        start = lab.target.copy()
        command(lab, {'grip':'close'})
        self.tick(lab, 300)
        self.assertEqual(lab.target.tolist(), start.tolist())
        self.assertEqual(lab.toss.phase, 'idle')
        self.assertTrue(lab.closed)
        self.assertFalse(lab.plan)
        command(lab, {'axes':[0,0,0,1,1], 'ms':40})
        self.tick(lab, 4)
        moved = lab.target.copy()
        self.assertGreater(moved[0], start[0])
        self.assertGreater(moved[2], start[2])
        self.tick(lab, 300)
        self.assertTrue(lab.closed)
        self.assertEqual(lab.target.tolist(), moved.tolist())
        self.assertIsNone(lab.toss.release)
        self.assertFalse(lab.plan)

    def test_drop_and_retry(self):
        lab = Lab(200, blind=True)
        command(lab, {'op':'clock','mode':'step'})
        command(lab, {'axes':[0,0,-1,0,0], 'ms':670})
        command(lab, {'ms':250})
        before = lab.d.time
        command(lab, {'grip':'close'})
        self.assertEqual(lab.d.time, before)
        command(lab, {'ms':350})
        self.assertEqual(lab.held, 'ball')
        json.dumps(lab.state())
        command(lab, {'axes':[0,0,1,0,0], 'ms':500})
        command(lab, {'ms':500})
        self.assertTrue(lab.done[0])
        json.dumps(lab.state())
        command(lab, {'grip':'open'})
        command(lab, {'ms':1500})
        self.assertEqual(lab.toss.phase, 'miss')
        self.assertEqual(lab.toss.feedback, '未向上抛出')
        self.assertFalse(lab.done[1])
        command(lab, {'op':'reset'})
        self.assertEqual(lab.toss.attempts, 1)
        self.assertEqual(lab.toss.clock, 'step')
        self.assertAlmostEqual(lab.m.body('ball').mass[0], .2)
        self.assertEqual(lab.done, [False, False])

    def test_workspace_and_manual_axes(self):
        lab = Lab(300, blind=True)
        command(lab, {'op':'clock','mode':'step'})
        command(lab, {'axes':[1,0,0,0,0], 'ms':2000})
        self.assertLessEqual(lab.target[0], .64)
        self.assertGreater(CENTER[0]-HALF-lab.d.site_xpos[0,0], .32)
        self.assertFalse(lab.done[1])
        self.assertFalse(lab.plan)

    def test_input_limits(self):
        for value in ['49','501','300.5','NaN','']:
            with self.assertRaises(ValueError):
                validate(value)
        lab = Lab(300, blind=True)
        for msg in [{'op':'aim'}, {'op':'throw'}, {'op':'demo'}, {'op':'assist'},
                    {'op':'clock','mode':'auto'}, {'axes':[0,0,0,0,2]}]:
            with self.assertRaises(ValueError):
                command(lab, msg)

    def test_switch_scenes(self):
        lab = Lab(400)
        command(lab, {'op':'reset','scene':'toss'})
        command(lab, {'op':'reset','scene':'board'})
        self.assertIsNone(lab.toss)
        command(lab, {'op':'reset','scene':'toss'})
        self.assertAlmostEqual(lab.m.body('ball').mass[0], .4)


class BlindInterfaceTests(unittest.IsolatedAsyncioTestCase):
    def check_public(self, state):
        self.assertEqual(set(state), {'scene','blind','drive','done','bodies','toss','time','closed','held','tcp','width','limit'})
        self.assertEqual(set(state['toss']), {'phase','attempts','feedback','trace','clock','ball','velocity','center','rim'})
        self.assertTrue(state['blind'])

    async def test_http_and_ws(self):
        async with TestClient(TestServer(create(327, blind=True))) as client:
            self.check_public(await (await client.get('/api/state')).json())
            for path in ['/api/ink','/api/mass','/evaluator.py','/toss.py']:
                self.assertEqual((await client.get(path)).status, 404)
            for msg in [{'op':'throw'}, {'op':'demo'}, {'op':'reset','scene':'blocks'},
                        {'op':'reset','grams':100}, {'op':'aim','mass':111},
                        {'op':'set_mass'}, {'op':'pad','mass':88}]:
                self.assertEqual((await client.post('/api/pad', json=msg)).status, 400)
            async with client.ws_connect('/ws') as ws:
                self.check_public(await ws.receive_json(timeout=2))
                await ws.send_json({'op':'reset','mass':222})
                for _ in range(20):
                    packet = await ws.receive_json(timeout=2)
                    if 'error' in packet:
                        self.assertEqual(packet, {'error':'invalid toss command'})
                        break
                    self.check_public(packet)
                else:
                    self.fail('WebSocket accepted mass change')
