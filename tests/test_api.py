import os,tempfile,unittest,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
TMP=tempfile.TemporaryDirectory();os.environ['UNICLOUD_DATA']=TMP.name;os.environ['DB_MODE']='sqlite';os.environ['STORAGE_MODE']='local';os.environ.pop('JWT_SECRET',None)
from backend import core
class TestAPI(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  core.initialize();core.seed_accounts('Admin-Unique-12345','Customer-Unique-12345')
 def call(self,m,p,b=None,t='',query=None,status=200):
  r=core.handle(m,'/api/'+p,query or {},t,b if isinstance(b,bytes) else json.dumps(b or {}).encode());
  if hasattr(r[1],'read'):
   with r[1] as stream:r=(r[0],stream.read(),r[2])
  self.assertEqual(r[0],status,r[1][:300]);return r
 def login(self,role):
  r=self.call('POST','login',{'email':role+'@unicloud.local','password':role.title()+'-Unique-12345','role':role});return r[2]['Set-Cookie'].split(';')[0].split('=',1)[1]
 def obj(self,*args,**kwargs):return json.loads(self.call(*args,**kwargs)[1])
 def test_01_auth_and_role(self):
  self.call('GET','state',status=401);self.call('POST','login',{'email':'customer@unicloud.local','password':'bad','role':'customer'},status=401)
  c=self.login('customer');a=self.login('admin');self.assertEqual(self.obj('GET','state',t=a)['user']['role'],'admin');self.call('POST','admin/user',{},t=c,status=403);self.call('POST','logout',t=c);self.call('GET','state',t=c,status=401)
 def test_02_file_lifecycle_and_permissions(self):
  c=self.login('customer');a=self.login('admin');f=self.obj('POST','folder',{'name':'Projects'},t=c,status=201)['id'];sub=self.obj('POST','folder',{'name':'Nested','parent':f},t=c,status=201)['id'];self.call('POST','action',{'id':f,'action':'move','parent':sub},t=c,status=400)
  raw=b'Actual file content';r=self.obj('POST','upload',raw,t=c,query={'name':'notes.txt','parent':sub},status=201)['id'];self.assertEqual(self.call('GET','items/'+r+'/download',t=c)[1],raw);self.call('GET','items/'+r+'/download',t=a,status=403);self.call('GET','items/'+r+'/download',status=401)
  self.call('POST','action',{'id':r,'action':'rename','name':'renamed.txt'},t=c);self.call('POST','action',{'id':r,'action':'copy','name':'copy.txt'},t=c);self.call('POST','action',{'id':r,'action':'move','parent':''},t=c);self.call('POST','action',{'id':r,'action':'pin'},t=c)
  share=self.obj('POST','share',{'id':r,'days':1,'download':True},t=c,status=201)['id'];self.assertEqual(self.call('GET','public/'+share+'/download')[1],raw);self.call('POST','revoke',{'id':share},t=c);self.call('GET','public/'+share+'/download',status=404)
  self.call('POST','action',{'id':r,'action':'trash'},t=c);self.call('GET','items/'+r+'/download',t=c,status=404);self.call('POST','action',{'id':r,'action':'restore'},t=c);self.assertEqual(self.call('GET','items/'+r+'/download',t=c)[1],raw);self.call('POST','action',{'id':r,'action':'trash'},t=c);self.call('POST','action',{'id':r,'action':'purge'},t=c);self.call('GET','items/'+r+'/download',t=c,status=404)
 def test_chunk_upload_bytes_and_metadata_survive_reinitialization(self):
  c=self.login('customer');raw=b'Persisted through the real upload flow'
  job=self.obj('POST','uploads/start',{'name':'persistent-upload.txt','size':len(raw),'parent':'','path':'','replace':False},t=c,status=201)['id']
  self.obj('POST','uploads/chunk',raw,t=c,query={'id':job,'offset':'0'})
  item=self.obj('POST','uploads/finish',{'id':job},t=c,status=201)['id']
  core.initialize()
  state=self.obj('GET','state',t=c)
  self.assertIn(item,{row['id'] for row in state['items']})
  self.assertEqual(self.call('GET','items/'+item+'/download',t=c)[1],raw)
 def test_archive_persists_and_restores_folder_contents(self):
  c=self.login('customer');a=self.login('admin')
  folder=self.obj('POST','folder',{'name':'Archive lifecycle'},t=c,status=201)['id']
  file=self.obj('POST','upload',b'keep me',t=c,query={'name':'saved.txt','parent':folder},status=201)['id']
  share=self.obj('POST','share',{'id':file,'days':1,'download':True},t=c,status=201)['id']
  self.call('POST','action',{'id':folder,'action':'archive'},t=a,status=403)
  self.call('POST','action',{'id':folder,'action':'archive'},t=c)
  items={r['id']:r for r in self.obj('GET','state',t=c)['items']}
  self.assertEqual((items[folder]['archived'],items[file]['archived']),(1,1))
  self.assertEqual(self.call('GET','public/'+share+'/download')[1],b'keep me')
  self.call('POST','action',{'id':folder,'action':'unarchive'},t=c)
  items={r['id']:r for r in self.obj('GET','state',t=c)['items']}
  self.assertEqual((items[folder]['archived'],items[file]['archived']),(0,0))
  self.assertEqual(items[file]['parent'],folder)
 def test_archive_child_returns_to_visible_ancestor(self):
  c=self.login('customer')
  root=self.obj('POST','folder',{'name':'Visible ancestor'},t=c,status=201)['id']
  folder=self.obj('POST','folder',{'name':'Archived child folder','parent':root},t=c,status=201)['id']
  nested=self.obj('POST','folder',{'name':'Nested archive','parent':folder},t=c,status=201)['id']
  file=self.obj('POST','upload',b'visible',t=c,query={'name':'visible.txt','parent':nested},status=201)['id']
  self.call('POST','action',{'id':folder,'action':'archive'},t=c)
  self.call('POST','action',{'id':file,'action':'unarchive'},t=c)
  items={r['id']:r for r in self.obj('GET','state',t=c)['items']}
  self.assertEqual(items[file]['parent'],root);self.assertEqual(items[file]['archived'],0)
  self.assertEqual(items[folder]['archived'],1)
  self.assertEqual(self.call('GET','items/'+file+'/download',t=c)[1],b'visible')
 def test_archived_folder_inheritance(self):
  c=self.login('customer');folder=self.obj('POST','folder',{'name':'Inheritance'},t=c,status=201)['id']
  self.call('POST','action',{'id':folder,'action':'archive'},t=c)
  nested=self.obj('POST','folder',{'name':'New nested','parent':folder},t=c,status=201)['id']
  file=self.obj('POST','upload',b'inherited',t=c,query={'name':'new.txt','parent':nested},status=201)['id']
  self.call('POST','action',{'id':file,'action':'copy','name':'copied.txt'},t=c)
  moved=self.obj('POST','folder',{'name':'Move into archive'},t=c,status=201)['id']
  child=self.obj('POST','upload',b'moved',t=c,query={'name':'moved.txt','parent':moved},status=201)['id']
  self.call('POST','action',{'id':moved,'action':'move','parent':folder},t=c)
  items=self.obj('GET','state',t=c)['items']
  for r in items:
   if r['id'] in (folder,nested,file,moved,child) or r['name']=='copied.txt':self.assertEqual(r['archived'],1)
  self.call('POST','action',{'id':folder,'action':'unarchive'},t=c)
  items={r['id']:r for r in self.obj('GET','state',t=c)['items']}
  for id in (folder,nested,file,moved,child):self.assertEqual(items[id]['archived'],0)
 def test_unarchive_conflict_preserves_original(self):
  c=self.login('customer');folder=self.obj('POST','folder',{'name':'Conflict archive'},t=c,status=201)['id']
  file=self.obj('POST','upload',b'archived',t=c,query={'name':'conflict.txt','parent':folder},status=201)['id']
  self.obj('POST','upload',b'original',t=c,query={'name':'conflict.txt'},status=201)
  self.call('POST','action',{'id':folder,'action':'archive'},t=c)
  self.call('POST','action',{'id':file,'action':'unarchive'},t=c,status=409)
  items={r['id']:r for r in self.obj('GET','state',t=c)['items']}
  self.assertEqual(items[file]['parent'],folder);self.assertEqual(items[file]['archived'],1)
 def test_backup_and_session_controls(self):
  import io,zipfile
  c=self.login('customer');other=self.login('customer');admin=self.login('admin')
  folder=self.obj('POST','folder',{'name':'Backup check'},t=c,status=201)['id']
  file=self.obj('POST','upload',b'backup bytes',t=c,query={'name':'image.png','parent':folder},status=201)['id']
  trash=self.obj('POST','upload',b'not included',t=c,query={'name':'exclude.txt','parent':folder},status=201)['id']
  self.call('POST','action',{'id':trash,'action':'trash'},t=c)
  self.call('POST','action',{'id':file,'action':'archive'},t=c)
  self.call('GET','backup',status=401);self.call('GET','backup',t=admin,status=403)
  response=self.call('GET','backup',t=c)
  self.assertEqual(response[2]['Content-Type'],'application/zip')
  with zipfile.ZipFile(io.BytesIO(response[1])) as archive:
   self.assertEqual(archive.read('Backup check/image.png'),b'backup bytes')
   self.assertNotIn('Backup check/exclude.txt',archive.namelist())
  sessions=self.obj('GET','state',t=c)['sessions']
  self.assertEqual(sum(x['current'] for x in sessions),1)
  self.call('POST','sessions/revoke',t=c)
  self.call('GET','state',t=other,status=401)
  self.assertEqual(len(self.obj('GET','state',t=c)['sessions']),1)
 def test_backup_streams_without_holding_application_lock(self):
  import threading,zipfile
  from unittest.mock import patch
  from contextlib import contextmanager
  c=self.login('customer');self.obj('POST','upload',b'streamed',t=c,query={'name':'stream-check.txt'},status=201)
  original=core.store_open;checked=[]
  @contextmanager
  def checked_open(key):
   acquired=[]
   def probe():
    with core.LOCK:acquired.append(True)
   thread=threading.Thread(target=probe);thread.start();thread.join(2)
   self.assertTrue(acquired,'Backup held the application lock during file IO')
   with original(key) as source:yield source
   checked.append(True)
  with patch.object(core,'store_open',checked_open),patch.object(core,'store_get',side_effect=AssertionError('Whole-file read used')):
   response=core.handle('GET','/api/backup',{},c)
  self.assertEqual(response[0],200);self.assertTrue(hasattr(response[1],'fileno'));self.assertTrue(checked)
  with response[1] as stream:
   with zipfile.ZipFile(stream) as archive:self.assertEqual(archive.read('stream-check.txt'),b'streamed')
  self.assertTrue(response[1].closed)
 def test_backup_failure_closes_temporary_file(self):
  from unittest.mock import patch
  c=self.login('customer');self.obj('POST','upload',b'failure check',t=c,query={'name':'failure-check.txt'},status=201)
  original=core.tempfile.TemporaryFile;created=[]
  def capture(*args,**kwargs):
   file=original(*args,**kwargs);created.append(file);return file
  with patch.object(core.tempfile,'TemporaryFile',capture),patch.object(core,'store_open',side_effect=OSError('Storage unavailable')):
   with self.assertRaises(OSError):core.backup_response(c)
  self.assertTrue(created);self.assertTrue(all(file.closed for file in created))
 def test_03_quota_suspend(self):
  c=self.login('customer');a=self.login('admin');d=self.obj('GET','state',t=c);id=d['user']['id'];self.call('POST','admin/user',{'id':id,'quota':d['used'],'status':'active'},t=a);self.call('POST','upload',b'x',t=c,query={'name':'large.txt'},status=413);self.call('POST','admin/user',{'id':id,'quota':1024**3,'status':'suspended'},t=a);self.call('GET','state',t=c,status=401);self.call('POST','admin/user',{'id':id,'quota':1024**3,'status':'active'},t=a)
 def test_04_tamper_and_expiry(self):
  c=self.login('customer');self.call('GET','state',t=c[:-3]+'xxx',status=401)
 def test_05_no_third_account(self):
  core.seed_accounts('Changed-Admin-12345','Changed-Customer-12345');a=self.login('admin');self.assertEqual(len(self.obj('GET','state',t=a)['users']),2)
 def test_06_http_transport(self):
  import threading,urllib.request,urllib.error,http.cookiejar
  from backend.local_server import Handler,ThreadingHTTPServer
  server=ThreadingHTTPServer(('127.0.0.1',0),Handler);t=threading.Thread(target=server.serve_forever,daemon=True);t.start();base='http://127.0.0.1:'+str(server.server_port)
  try:
   jar=http.cookiejar.CookieJar();opener=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
   self.assertIn(b'Unicloud',opener.open(base).read());self.assertEqual(opener.open(base+'/vendor/react.js').status,200)
   def request(path,body=None,origin=None):
    headers={'Content-Type':'application/json'}
    if origin:headers['Origin']=origin
    return opener.open(urllib.request.Request(base+path,data=None if body is None else json.dumps(body).encode(),headers=headers))
   with self.assertRaises(urllib.error.HTTPError) as e:request('/api/state')
   self.assertEqual(e.exception.code,401)
   with self.assertRaises(urllib.error.HTTPError) as e:request('/api/login',{'email':'customer@unicloud.local','password':'Customer-Unique-12345'},'http://foreign.example')
   self.assertEqual(e.exception.code,403)
   response=request('/api/login',{'email':'customer@unicloud.local','password':'Customer-Unique-12345','role':'customer'},base);self.assertIn('HttpOnly',response.headers['Set-Cookie']);self.assertEqual(json.load(response)['role'],'customer')
   self.assertEqual(json.load(request('/api/state'))['user']['role'],'customer')
   import io,zipfile
   with request('/api/backup') as response:
    data=response.read();self.assertEqual(int(response.headers['Content-Length']),len(data));self.assertEqual(response.headers['Content-Type'],'application/zip')
    with zipfile.ZipFile(io.BytesIO(data)) as archive:self.assertIsNone(archive.testzip())
   request('/api/logout',{})
   with self.assertRaises(urllib.error.HTTPError) as e:request('/api/state')
   self.assertEqual(e.exception.code,401)
  finally:server.shutdown();server.server_close();t.join()
 def test_07_nested_trash_independence(self):
  c=self.login('customer');folder=self.obj('POST','folder',{'name':'Independent'},t=c,status=201)['id'];f=self.obj('POST','upload',b'old',t=c,query={'name':'old.txt','parent':folder},status=201)['id'];self.call('POST','action',{'id':f,'action':'trash'},t=c);self.call('POST','action',{'id':folder,'action':'trash'},t=c);self.call('POST','action',{'id':folder,'action':'restore'},t=c);self.call('GET','items/'+f+'/download',t=c,status=404)
if __name__=='__main__':unittest.main(verbosity=2)
