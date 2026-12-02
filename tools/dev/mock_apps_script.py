# Tiruan Apps Script: POST JSON {action, secret, ...} -> data dari sheet.json
import json,sys
from http.server import BaseHTTPRequestHandler,HTTPServer
D=json.load(open(sys.argv[1]));SECRET='rahasia123'
class H(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def do_POST(self):
        req=json.loads(self.rfile.read(int(self.headers['Content-Length'])) or b'{}')
        if req.get('secret')!=SECRET: out={'ok':False,'error':'Wrong secret code'}
        elif req['action']=='ping': out={'ok':True,'file':'KDKMP Project (tiruan)','sheet':'Master','rows':len(D['rows']),'headers':D['headers'],'folder':''}
        elif req['action']=='read':
            cols=req.get('columns',[]);rows=[{'row':i+2,'v':{c:r.get(c,'') for c in cols}} for i,r in enumerate(D['rows'])]
            out={'ok':True,'file':'KDKMP Project (tiruan)','sheet':'Master','headers':D['headers'],'missing':[c for c in cols if c not in D['headers']],'rows':rows}
        elif req['action']=='update':
            done=[];skipped=[]
            for u in req.get('updates',[]):
                r=D['rows'][u['row']-2]
                if str(r.get(req['key_col'],''))!=str(u['key']): skipped.append({'row':u['row'],'key':u['key'],'found':r.get(req['key_col'])});continue
                for h,v in u['values'].items():
                    if h in D['headers']: r[h]=v
                done.append(u['row'])
            json.dump(D,open(sys.argv[1],'w'));out={'ok':True,'updated':len(done),'skipped':skipped}
        elif req['action']=='upload':
            import base64,os,hashlib
            os.makedirs(sys.argv[3],exist_ok=True);data=base64.b64decode(req['data']);open(os.path.join(sys.argv[3],req['name']),'wb').write(data)
            fid=hashlib.md5(req['name'].encode()).hexdigest()[:12];out={'ok':True,'id':fid,'url':'https://drive.google.com/file/d/'+fid+'/view'}
        else: out={'ok':False,'error':'Unknown action'}
        b=json.dumps(out).encode();self.send_response(200);self.send_header('Content-Type','application/json');self.end_headers();self.wfile.write(b)
HTTPServer(('127.0.0.1',int(sys.argv[2])),H).serve_forever()
