"""Local simulation host. HTTP and WS share the same timed virtual gamepad."""
import argparse,asyncio,contextlib,json,math
from aiohttp import web
from sim import Lab,ROOT,DT
from drawing import COLORS, MODES

def command(lab,msg):
    if not isinstance(msg,dict):raise ValueError('JSON object required')
    op=msg.get('op','pad')
    if lab.toss or msg.get('scene')=='toss':
        allowed={'pad':{'axes','ms','grip'}, 'stick':{'axes','ms','grip','fine'}, 'reset':{'scene'}, 'clock':{'mode'},
                 'stop':set()}
        if not isinstance(op,str) or op not in allowed or set(msg)-{'op'}-allowed[op]:
            raise ValueError('invalid toss command')
        if lab.blind and msg.get('scene','toss')!='toss':
            raise ValueError('scene locked')
    if op in ('pad','stick'):
        fine=msg.get('fine',False) if op=='stick' else False
        if type(fine)!=bool:raise ValueError('fine must be boolean')
        a=msg.get('axes',[0]*5)
        ms=msg.get('ms',160)
        grip=msg.get('grip')
        if not isinstance(a,list) or len(a)!=5 or any(type(v) not in (float,int) or not -1<=v<=1 for v in a):
            raise ValueError('axes: [right, forward, up, pitch, yaw] in [-1, 1]')
        if type(ms)!=int or not 10<=ms<=2000:raise ValueError('ms: 10..2000')
        if grip not in (None,'toggle','close','open'):raise ValueError('invalid grip')
        if lab.toss and lab.toss.phase in ('hit','miss'):return
        lab.control(a,grip,ms,analog=op=='stick',fine=fine)
        if lab.toss and lab.toss.clock=='step':
            if 'axes' in msg or 'ms' in msg:
                for _ in range(lab.input_left):lab.tick()
            lab.input_left=0
    elif op=='clock':
        if not lab.toss or msg.get('mode') not in ('live','slow','step'):
            raise ValueError('invalid clock')
        lab.drive.clear()
        lab.toss.clock=msg['mode']
        lab.input_left=0
    elif op in ('demo','reset'):
        scene=msg.get('scene',lab.scene)
        mode=msg.get('mode')
        if scene not in ('oven','blocks','board','toss'):raise ValueError('unknown scene')
        if mode is not None and mode not in MODES:raise ValueError('unknown template')
        lab.reset(scene,op=='demo',mode)
    elif op in ('ink','undo','clear','trace','plot'):
        board=lab.board
        if board is None:raise ValueError('select board first')
        if op=='ink':
            color=msg.get('color')
            if type(color)!=int or not 0<=color<len(COLORS):raise ValueError('invalid color index')
            if board.motion:lab.control([0]*5)
            board.color=color
        elif op=='plot':
            path=msg.get('points')
            if not isinstance(path,list) or not 1<=len(path)<=256:raise ValueError('expected 1..256 points')
            for pt in path:
                if not isinstance(pt,list) or len(pt)!=2 or any(type(x) not in (int,float) or not -r<=x<=r for x,r in zip(pt,[206,136])):
                    raise ValueError('expected board coordinates in mm')
            if sum(math.dist(a,b) for a,b in zip(path,path[1:]))>4000:raise ValueError('path too long')
            if board.motion:raise ValueError('wait for the pen or stop first')
            lab.input_left=0
            board.plot([(board.color,path)],board.point)
        elif op=='trace':
            if msg.get('mode') not in MODES:raise ValueError('unknown template')
            board.set_mode(msg['mode'])
        else:
            lab.input_left=0
            board.undo(op=='clear')
    elif op=='stop':
        lab.drive.clear()
        lab.control([0]*5)
        if lab.board:lab.board.down=False
    elif op=='assist':lab.assist()
    else:raise ValueError('unknown op')

@web.middleware
async def local(request,handler):
    if request.host.split(':')[0] not in ('127.0.0.1','localhost'):raise web.HTTPForbidden()
    if request.headers.get('Origin','http://'+request.host)!='http://'+request.host:raise web.HTTPForbidden()
    return await handler(request)

def create(grams=None,blind=False,console=False):
    app=web.Application(middlewares=[local],client_max_size=16384)
    lab=Lab(grams,blind)
    if not blind:lab.reset(True)
    def new_round(value):
        nonlocal lab
        lab=Lab(value,True)
    clients={}
    async def ws(req):
        sock=web.WebSocketResponse(max_msg_size=16384,heartbeat=15)
        await sock.prepare(req)
        clients[sock]=None
        try:
            async for msg in sock:
                if msg.type==web.WSMsgType.TEXT:
                    try:command(lab,json.loads(msg.data))
                    except ValueError as e:await sock.send_json({'error':str(e)})
        finally:clients.pop(sock,None)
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
            if not clients:
                if lab.toss:
                    idle=lab.toss.phase in ('hit','miss') or (
                        lab.toss.phase=='idle' and max(abs(lab.d.qvel))<.0001 and not lab.input_left and lab.d.time>1)
                else:
                    idle=(not lab.board and not lab.plan and not lab.input_left
                          and max(abs(lab.d.qvel))<.0001 and frame>100
                          and not any(0<n<20 for n in lab.stable))
                if idle:
                    await asyncio.sleep(.035)
                    due=now()
                    continue
            if not lab.toss or lab.toss.clock!='step':
                lab.tick()
            frame+=1
            if clients and (frame%2==0 or (lab.toss and lab.toss.clock=='slow')):
                state=lab.state()
                board=lab.board
                cursor=(board,board.revision) if board else None
                if board and board.delta:
                    state['inkDelta']=board.delta
                packet=json.dumps(state,separators=(',',':'))
                if board:board.delta.clear()
                for sock in list(clients):
                    if sock not in clients:continue
                    try:
                        # A new connection, template, reset or undo needs a complete canvas.
                        if board and clients[sock]!=cursor:
                            await sock.send_json({**state,'ink':board.snapshot()})
                        else:await sock.send_str(packet)
                        if sock in clients:clients[sock]=cursor
                    except ConnectionError:clients.pop(sock,None)
            elif not clients and lab.board:lab.board.delta.clear()
            slow=lab.toss and lab.toss.clock=='slow'
            due=max(due+(DT*10 if slow else DT),now()-.04)
            await asyncio.sleep(max(0,due-now()))
    async def context(app):
        task=asyncio.create_task(run())
        if blind and console:
            from evaluator import live_settings
            with live_settings(new_round):
                yield
        else:
            yield
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):await task
    async def ink(req):
        if not lab.board:raise web.HTTPNotFound()
        return web.json_response(lab.board.snapshot(),headers={'Cache-Control':'no-store'})
    async def index(req):return web.FileResponse(ROOT/'static/index.html')
    app.cleanup_ctx.append(context)
    app.router.add_get('/',index)
    app.router.add_get('/ws',ws)
    app.router.add_get('/api/state',api)
    app.router.add_get('/api/ink',ink)
    app.router.add_post('/api/pad',api)
    app.router.add_static('/static/',ROOT/'static')
    return app
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--port',type=int,default=8765)
    p.add_argument('--blind',action='store_true',help='start evaluator-controlled toss session')
    p.add_argument('--open',action='store_true',help='open the browser on startup')
    args=p.parse_args()
    grams=None
    if args.blind:
        from evaluator import prompt
        grams=prompt()
    app=create(grams,args.blind,args.blind)
    if args.open:
        import webbrowser
        async def launch(app):
            asyncio.get_running_loop().call_later(.6,webbrowser.open,f'http://127.0.0.1:{args.port}/')
        app.on_startup.append(launch)
    web.run_app(app,host='127.0.0.1',port=args.port)
