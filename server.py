"""Local simulation host. HTTP and WS share the same timed virtual gamepad."""
import argparse,asyncio,contextlib,json,math
from aiohttp import web
from sim import Lab,ROOT,DT

def command(lab,msg):
    if not isinstance(msg,dict):raise ValueError('JSON object required')
    op=msg.get('op','pad')
    if op=='pad':
        a=msg.get('axes',[0]*5)
        ms=msg.get('ms',160)
        grip=msg.get('grip')
        if not isinstance(a,list) or len(a)!=5 or any(type(v) not in (float,int) or not -1<=v<=1 for v in a):
            raise ValueError('axes: [right, forward, up, pitch, yaw] in [-1, 1]')
        if type(ms)!=int or not 10<=ms<=2000:raise ValueError('ms: 10..2000')
        if grip not in (None,'toggle','close','open'):raise ValueError('invalid grip')
        lab.control(a,grip,ms)
    elif op in ('demo','reset'):
        scene=msg.get('scene','oven' if lab.oven else 'blocks')
        if scene not in ('oven','blocks'):raise ValueError('unknown scene')
        lab.reset(scene=='oven',op=='demo')
    elif op=='assist':lab.assist()
    elif op=='stop':lab.control([0]*5)
    else:raise ValueError('unknown op')

@web.middleware
async def local(request,handler):
    if request.host.split(':')[0] not in ('127.0.0.1','localhost'):raise web.HTTPForbidden()
    if request.headers.get('Origin','http://'+request.host)!='http://'+request.host:raise web.HTTPForbidden()
    return await handler(request)

def create():
    app=web.Application(middlewares=[local],client_max_size=4096)
    lab=Lab()
    lab.reset(True)
    clients=set()
    async def ws(req):
        sock=web.WebSocketResponse(max_msg_size=4096,heartbeat=15)
        await sock.prepare(req)
        clients.add(sock)
        try:
            async for msg in sock:
                if msg.type==web.WSMsgType.TEXT:
                    try:command(lab,json.loads(msg.data))
                    except ValueError as e:await sock.send_json({'error':str(e)})
        finally:clients.discard(sock)
        return sock
    async def api(req):
        if req.method=='POST':
            if req.content_type!='application/json':raise web.HTTPUnsupportedMediaType()
            try:command(lab,await req.json())
            except ValueError as e:return web.json_response({'error':str(e)},status=400)
        return web.json_response(lab.state(),headers={'Cache-Control':'no-store'})
    async def run():
        now=asyncio.get_running_loop().time
        due=now()
        frame=0
        while True:
            if not clients and not lab.plan and not lab.input_left and max(abs(lab.d.qvel))<.0001 and frame>100 and not any(0<n<20 for n in lab.stable):
                await asyncio.sleep(.035)
                due=now()
                continue
            lab.tick()
            frame+=1
            if clients and frame%2==0:
                packet=json.dumps(lab.state(),separators=(',',':'))
                for sock in list(clients):
                    try:await sock.send_str(packet)
                    except ConnectionError:clients.discard(sock)
            due=max(due+DT,now()-.04)
            await asyncio.sleep(max(0,due-now()))
    async def context(app):
        task=asyncio.create_task(run())
        yield
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):await task
    async def index(req):return web.FileResponse(ROOT/'static/index.html')
    app.cleanup_ctx.append(context)
    app.router.add_get('/',index)
    app.router.add_get('/ws',ws)
    app.router.add_get('/api/state',api)
    app.router.add_post('/api/pad',api)
    app.router.add_static('/static/',ROOT/'static')
    return app
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--port',type=int,default=8765)
    web.run_app(create(),host='127.0.0.1',port=p.parse_args().port)
