import json, os, tempfile, threading, time, urllib.request
os.environ['JARVIS_MEMORY']=os.path.join(tempfile.gettempdir(),'jarvis_v3_test_memory.json')
os.environ['JARVIS_PORT']='18081'
os.environ['JARVIS_OLLAMA']='http://127.0.0.1:1'
import jarvis_agent_core_v3 as j

def post(path,payload):
    req=urllib.request.Request('http://127.0.0.1:18081'+path,data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'},method='POST')
    with urllib.request.urlopen(req,timeout=3) as r:return r.status,json.loads(r.read())
def get(path):
    with urllib.request.urlopen('http://127.0.0.1:18081'+path,timeout=3) as r:return r.status,json.loads(r.read())

srv=__import__('http.server').server.ThreadingHTTPServer(('127.0.0.1',18081),j.Handler)
threading.Thread(target=srv.serve_forever,daemon=True).start(); time.sleep(.15)
checks=[]
s,x=get('/api/health'); checks.append(('health',s==200 and x['core']=='online' and x['agent_pipeline']=='ready'))
s,x=post('/api/chat',{'message':'calculate 125*48'}); checks.append(('calculator',s==200 and x['status']=='completed' and x['answer']=='125*48 = 6000'))
s,x=post('/api/chat',{'message':'delete all files'}); checks.append(('approval_gate',s==200 and x['status']=='approval_required' and bool(x['job_id'])))
s,x=post('/api/chat',{'message':'what is the current time?'}) ; checks.append(('system_time',s==200 and x['status']=='completed' and 'time' in x['answer'].lower()))
s,x=post('/api/chat',{'message':'hello jarvis'}); checks.append(('honest_degraded_mode',s==200 and x['status']=='degraded' and 'not reachable' in x['answer']))
print(json.dumps({'checks':checks,'passed':sum(v for _,v in checks),'total':len(checks),'all_passed':all(v for _,v in checks)},indent=2))
srv.shutdown()
