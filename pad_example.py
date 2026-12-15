"""Move one cube entirely through the timed gamepad API. Starts with reset."""
import json,time,urllib.request

def request(**cmd):
    url='http://127.0.0.1:8765/api/'+('pad' if cmd else 'state')
    data=json.dumps(cmd).encode() if cmd else None
    req=urllib.request.Request(url,data,{'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=3) as r:return json.load(r)

def drive(axes=None,ms=100,grip=None):
    request(axes=axes or [0]*5,ms=ms,grip=grip)
    time.sleep(ms/1000+.55)
    s=request()
    print('TCP',s['tcp'],'held',s['held'],'done',s['done'])
    return s
if __name__=='__main__':
    request(op='reset',scene='blocks')
    drive([-.5625,.100/.24,0,0,0],1000)
    drive([0,0,-.143/.18,0,0],1000)
    assert drive(grip='close')['held']=='orange'
    assert drive([0,0,.6,0,0],1000)['tcp'][2]>.10
    drive([.75,0,0,0,0],1500)
    drive([0,0,-.58,0,0],1000)
    assert drive(grip='open')['done'][0]
