import os, pathlib, json, subprocess, ssl, socketserver, threading, http.client, base64, time, traceback, re
ROOT=pathlib.Path.cwd()
WORK=pathlib.Path('/tmp/fm-live.SgMfeN')/('live-'+os.environ.get('LIVE_ONLY','all'))
EVID=pathlib.Path('~/.no-mistakes/evidence/01M99V29XXRW9X2ZGBETY5TAJA/turn2')
WORK.mkdir(exist_ok=True)
ENV=os.environ.copy()
for k in list(ENV):
    if k.startswith(('FM_', 'HERDR_', 'GIT_', 'TASKS_AXI', 'GH_', 'GITHUB_', 'BITBUCKET_')) or k in ('TMUX','CLAUDECODE','PI_CODING_AGENT','AGENT'):
        ENV.pop(k,None)
ENV.update(GIT_CONFIG_GLOBAL='/dev/null',GIT_CONFIG_NOSYSTEM='1',GIT_AUTHOR_NAME='Local verifier',GIT_AUTHOR_EMAIL='verify@example.invalid',GIT_COMMITTER_NAME='Local verifier',GIT_COMMITTER_EMAIL='verify@example.invalid',TMPDIR='/tmp/fm-live.SgMfeN/tmp')
TRANS=[]; EVENTS=[]; RESULTS=[]
def run(cmd,env=None,expect=None,timeout=90):
    r=subprocess.run([str(x) for x in cmd],cwd=ROOT,env=env or ENV,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=timeout)
    TRANS.append('$ '+' '.join(str(x) for x in cmd)+'\n'+r.stdout+f'[exit={r.returncode}]\n')
    if expect is not None and r.returncode!=expect: raise AssertionError(f'{cmd[0]} exit {r.returncode}, expected {expect}: {r.stdout}')
    return r

def git(*args): return run(['git',*args],expect=0).stdout.strip()

def make_home(name, linked=False):
    d=WORK/name; d.mkdir(); home=d/'home'
    run(['bash','bin/fm-lab-home.sh','create',home],expect=0)
    user=d/'user'; user.mkdir()
    project=d/'project'; project.mkdir()
    git('init','-q','-b','main',str(project)); (project/'demo.txt').write_text('synthetic fixture\n')
    git('-C',str(project),'add','demo.txt');git('-C',str(project),'commit','-qm','fixture')
    wt=d/'worker'
    git('-C',str(project),'worktree','add','-q','-b','worker',str(wt))
    head=git('-C',str(wt),'rev-parse','HEAD')
    git('-C',str(wt),'update-ref','refs/remotes/origin/main',head)
    (home/'state/task-lab.meta').write_text(f'window=fm-task-lab\nworktree={wt}\nproject={project}\nkind=ship\nmode=no-mistakes\n')
    env=ENV.copy();env.update(FM_HOME=str(home),HOME=str(user),GH_CONFIG_DIR=str(user/'gh'),XDG_CONFIG_HOME=str(user/'config'),GH_TOKEN='synthetic-local-token',GH_PROMPT_DISABLED='1')
    return d,home,wt,project,env,head

# The proxy terminates TLS only on loopback. It has no network forwarding path.
# Real curl and real gh retain their request/JSON behavior against synthetic APIs.
CERT=WORK/'cert.pem'; KEY=WORK/'key.pem'
run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-keyout',KEY,'-out',CERT,'-days','1','-subj','/CN=Local verification','-addext','subjectAltName=DNS:api.bitbucket.org,DNS:api.github.com,DNS:github.com','-addext','basicConstraints=critical,CA:TRUE'],expect=0)
CTX=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); CTX.load_cert_chain(CERT,KEY);CTX.set_alpn_protocols(['http/1.1'])
STATE={}
def selection(query):
    tokens=re.findall(r'\.\.\.|[_A-Za-z][_0-9A-Za-z]*|[{}():@]|"(?:[^"\\]|\\.)*"|[^\s,]',query)
    i=tokens.index('{')
    def group():
        nonlocal i
        assert tokens[i]=='{';i+=1;fields=[]
        while tokens[i]!='}':
            if tokens[i]=='...':
                i+=1
                if tokens[i]=='on':
                    i+=1;typ=tokens[i];i+=1;fields.append(('...'+typ,'',group()));continue
            key=tokens[i];i+=1;field=key
            if tokens[i]==':':i+=1;field=tokens[i];i+=1
            if tokens[i]=='(':
                depth=1;i+=1
                while depth:
                    if tokens[i]=='(':depth+=1
                    elif tokens[i]==')':depth-=1
                    i+=1
            sub=group() if tokens[i]=='{' else None
            fields.append((key,field,sub))
        i+=1;return fields
    return group()
def project(data,fields):
    if isinstance(data,list):return [project(x,fields) for x in data]
    if not isinstance(data,dict):return data
    out={}
    for key,field,sub in fields:
        if key.startswith('...'):
            if data.get('__typename')==key[3:]:out.update(project(data,sub))
        elif key in data:
            out[key]=project(data[key],sub) if sub else data[key]
        elif field in data:
            out[key]=project(data[field],sub) if sub else data[field]
        else:out[key]=None
    return out

def reply(host,method,path,body,headers):
    obj=json.loads(body) if body else {}
    event={'scenario':STATE.get('name'),'host':host,'method':method,'path':path}
    if host=='api.bitbucket.org':
        auth='Basic '+base64.b64encode(STATE['auth'].encode()).decode()
        event['auth_matches_synthetic_credentials']=headers.get('Authorization')==auth
        EVENTS.append(event)
        if not event['auth_matches_synthetic_credentials']:return 401,{'error':{'message':'synthetic credential mismatch'}}
        if '/pullrequests/' in path:
            if method=='POST':
                event['body']=obj;STATE['writes']+=1;STATE['merged']=True
            else:
                STATE['reads']+=1
                if STATE.get('drift') and STATE.get('drift_armed'):STATE['head']='d'*40
            return 200,{'type':'pullrequest','id':5,'state':'MERGED' if STATE.get('merged') else 'OPEN','draft':False,'source':{'commit':{'hash':STATE['head'][:12]}}}
        if '/statuses' in path:
            STATE['drift_armed']=True
            return 200,{'values':[{'type':'build','state':STATE.get('status','SUCCESSFUL'),'key':'pipeline'}],'pagelen':100,'next':None}
        if '/commit/' in path:return 200,{'type':'commit','hash':STATE['head']}
    elif host in ('api.github.com','github.com'):
        EVENTS.append(event)
        if path.endswith('/graphql'):
            query=obj.get('query','');event['query']=query;event['variables']=obj.get('variables')
            if '__type(' in query:
                names=['isInMergeQueue','autoMergeRequest','mergeQueueEntry','headRefOid','headRepository','headRepositoryOwner','isCrossRepository','reviewDecision','statusCheckRollup','url','id','state','number','name','workflow','contexts','nodes','fields']
                data={key:{'fields':[{'name':n} for n in names]} for key,field,sub in selection(query)}
                return 200,{'data':data}
            if 'mutation' in query:
                inputs=obj.get('variables',{}).get('input',{})
                expected=inputs.get('expectedHeadOid')
                event['expectedHeadOid']=expected
                if expected!=STATE['head'] or STATE.get('race'):
                    return 200,{'errors':[{'type':'UNPROCESSABLE','message':'Head branch was modified. Review and try the merge again.'}]}
                STATE['writes']+=1;STATE['merged']=True
                return 200,{'data':project({'mergePullRequest':{'clientMutationId':None,'pullRequest':{'id':'PR_local','merged':True,'state':'MERGED','url':'https://github.com/lab/fork/pull/5'}}},selection(query))}
            checks=STATE.get('checks',[])
            pr={'id':'PR_local','number':5,'url':'https://github.com/lab/fork/pull/5','title':'Local synthetic PR','body':'Local verification','state':'MERGED' if STATE.get('merged') else 'OPEN','isDraft':False,'mergeable':'MERGEABLE','mergeStateStatus':'CLEAN','headRefOid':STATE['head'],'headRefName':'worker','baseRefName':'main','isInMergeQueue':False,'merged':bool(STATE.get('merged')),'viewerCanDeleteHeadRef':False,'commits':{'nodes':[{'commit':{'oid':STATE['head'],'statusCheckRollup':{'contexts':{'nodes':checks,'pageInfo':{'hasNextPage':False,'endCursor':None}}}}}]},'statusCheckRollup':{'nodes':[{'commit':{'statusCheckRollup':{'contexts':{'nodes':checks,'pageInfo':{'hasNextPage':False,'endCursor':None}}}}}]},'repository':{'id':'R_local','name':'fork','owner':{'login':'lab'},'defaultBranchRef':{'name':'main'}},'headRepository':{'id':'R_local','name':'fork','owner':{'login':'lab'}}}
            repo={'id':'R_local','name':'fork','owner':{'login':'lab'},'defaultBranchRef':{'name':'main'},'pullRequest':pr,'mergeCommitAllowed':True,'squashMergeAllowed':True,'rebaseMergeAllowed':True,'viewerPermission':'ADMIN','hasIssuesEnabled':True}
            return 200,{'data':project({'repository':repo,'viewer':{'login':'local-verifier'}},selection(query))}
        if '/check-runs' in path:return 200,{'total_count':len(STATE.get('checks',[])),'check_runs':[{'name':x['name'],'app':{'id':15368}} for x in STATE.get('checks',[])]}
        if '/rules/' in path:return 200,[]
        if '/branches/' in path:return 200,{'name':'main','protected':False,'protection':{'required_status_checks':{'contexts':[],'checks':[]}}}
        if path.startswith('/repos/lab/fork'):return 200,{'id':1,'name':'fork','full_name':'lab/fork','owner':{'login':'lab'},'default_branch':'main','allow_squash_merge':True,'allow_merge_commit':True,'allow_rebase_merge':True}
    event['unhandled']=True
    return 404,{'message':'Unhandled synthetic route','path':path}
class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        try:
            first=self.rfile.readline().decode().strip().split()
            if len(first)<3:return
            method,target,_=first
            headers=http.client.parse_headers(self.rfile)
            if method!='CONNECT':
                host=headers.get('Host','api.github.com').split(':')[0]
                body=self.rfile.read(int(headers.get('Content-Length',0))).decode()
                code,data=reply(host,method,target,body,headers);payload=json.dumps(data).encode()
                self.wfile.write(f'HTTP/1.1 {code} OK\r\nContent-Type: application/json\r\nContent-Length: {len(payload)}\r\nConnection: close\r\n\r\n'.encode()+payload);self.wfile.flush();return
            host=target.split(':')[0]
            if host not in ('api.bitbucket.org','api.github.com','github.com'):
                self.wfile.write(b'HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\n\r\n');return
            self.wfile.write(b'HTTP/1.1 200 Connection established\r\n\r\n');self.wfile.flush()
            conn=CTX.wrap_socket(self.connection,server_side=True)
            with conn:
                rf=conn.makefile('rb');line=rf.readline().decode().strip().split()
                if len(line)<3:return
                method,path,_=line;heads=http.client.parse_headers(rf);body=rf.read(int(heads.get('Content-Length',0))).decode()
                code,data=reply(host,method,path,body,heads);payload=json.dumps(data).encode()
                conn.sendall(f'HTTP/1.1 {code} OK\r\nContent-Type: application/json\r\nContent-Length: {len(payload)}\r\nConnection: close\r\n\r\n'.encode()+payload)
        except (BrokenPipeError,ConnectionResetError):pass
        except Exception as e:EVENTS.append({'server_error':repr(e),'trace':traceback.format_exc()})
class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address=True
    daemon_threads=True
server=Server(('127.0.0.1',0),Handler);thread=threading.Thread(target=server.serve_forever);thread.start()
class UnixServer(socketserver.ThreadingUnixStreamServer):
    daemon_threads=True
SOCKET=pathlib.Path('/tmp/fm-live.SgMfeN/v.sock')
unix=UnixServer(str(SOCKET),Handler);unix_thread=threading.Thread(target=unix.serve_forever);unix_thread.start()
proxy=f'http://127.0.0.1:{server.server_address[1]}'
ENV.update(HTTPS_PROXY=proxy,https_proxy=proxy,HTTP_PROXY=proxy,http_proxy=proxy,ALL_PROXY='',all_proxy='',NO_PROXY='',no_proxy='',CURL_CA_BUNDLE=str(CERT),SSL_CERT_FILE=str(CERT),GH_HTTP_TIMEOUT='10')

def reset(name,head,**extra):
    STATE.clear();STATE.update(name=name,head=head,reads=0,writes=0,merged=False,auth='env-user@example.invalid:env-token');STATE.update(extra)
def note(name,fn):
    start=len(TRANS)
    try:fn();RESULTS.append({'name':name,'result':'pass'})
    except Exception as e:
        RESULTS.append({'name':name,'result':'fail','error':str(e)});TRANS.append(traceback.format_exc())
    (EVID/(name+'.log')).write_text('Surface: actual Firstmate scripts, real git/curl/gh; loopback-only synthetic forge service. No real accounts or harnesses.\n\n'+''.join(TRANS[start:]))
    print(json.dumps(RESULTS[-1]),flush=True)

def credentials():
    d,home,wt,proj,env,head=make_home('credentials')
    (home/'.env').write_text('BITBUCKET_EMAIL=stale@example.invalid\nexport BITBUCKET_EMAIL="file-user@example.invalid"\nBITBUCKET_API_TOKEN=stale\n export BITBUCKET_API_TOKEN=\'file-token\'  \n')
    reset('dotenv-file',head,auth='file-user@example.invalid:file-token')
    r=run(['bash','bin/fm-bitbucket.sh','pr','lab','fork','5'],env,expect=0)
    assert f'head={head}' in r.stdout
    env.update(BITBUCKET_EMAIL='env-user@example.invalid',BITBUCKET_API_TOKEN='env-token')
    reset('dotenv-env-wins',head)
    run(['bash','bin/fm-bitbucket.sh','pr','lab','fork','5'],env,expect=0)
    (home/'.env').unlink();env.pop('BITBUCKET_API_TOKEN')
    r=run(['bash','bin/fm-bitbucket.sh','credentials'],env,expect=1)
    assert 'BITBUCKET_API_TOKEN' in r.stdout and 'env-token' not in r.stdout
    TRANS.append('Observed: final quoted .env assignments authenticated; environment credentials took precedence; missing token refused without disclosure.\n')

def bb_case(name,**opts):
    d,home,wt,proj,env,head=make_home(name)
    env.update(BITBUCKET_EMAIL='env-user@example.invalid',BITBUCKET_API_TOKEN='env-token')
    reset(name,head,**opts)
    return d,home,env,head

def bb_merge():
    d,home,env,head=bb_case('bb-green')
    run(['bash','bin/fm-pr-merge.sh','task-lab','https://bitbucket.org/lab/fork/pull-requests/5','--expected-head',head],env,expect=0)
    assert STATE['writes']==1 and STATE['merged']
    meta=(home/'state/task-lab.meta').read_text();TRANS.append('Persisted task metadata:\n'+meta)
    assert 'pr=https://bitbucket.org/lab/fork/pull-requests/5' in meta
    for name in ('task-lab.merge-authority','task-lab.pr-poll-merge-notified'):
        receipt=(home/'state'/name).read_text();assert 'bitbucket' in receipt and 'lab/fork' in receipt
        TRANS.append(f'Persisted {name}:\n'+receipt)
    wakes=list((home/'state').glob('*wake*'))
    for f in wakes:
        if f.is_file():TRANS.append(f'Persisted {f.name}:\n'+f.read_text())

def bb_guards():
    for name,opts,expected_arg,phrase in [('bb-mismatch',{},'b'*40,'not the expected head'),('bb-drift',{'drift':True},None,'nothing was merged'),('bb-red',{'status':'FAILED'},None,'not SUCCESSFUL')]:
        d,home,env,head=bb_case(name,**opts)
        r=run(['bash','bin/fm-pr-merge.sh','task-lab','https://bitbucket.org/lab/fork/pull-requests/5','--expected-head',expected_arg or head],env,expect=1)
        assert STATE['writes']==0
        assert phrase.lower() in r.stdout.lower(),r.stdout
        TRANS.append('Observed: refused and localhost forge received zero merge POSTs.\n')

def gh_merge():
    for mode in ('superseded','current-failure','head-mismatch','push-race'):
        d,home,wt,proj,env,head=make_home('gh-'+mode)
        config=pathlib.Path(env['GH_CONFIG_DIR']);config.mkdir()
        (config/'config.yml').write_text(f'http_unix_socket: {SOCKET}\n')
        for key in ('HTTPS_PROXY','https_proxy','HTTP_PROXY','http_proxy'):env.pop(key,None)
        run(['gh','config','get','http_unix_socket'],env,expect=0)
        checks=[{'__typename':'CheckRun','name':'CI','status':'COMPLETED','conclusion':'FAILURE','startedAt':'2026-12-01T00:00:00Z','completedAt':'2026-12-01T00:01:00Z','detailsUrl':'https://github.com/lab/fork/actions/runs/1','workflowRun':{'workflow':{'name':'CI'}}},{'__typename':'CheckRun','name':'CI','status':'COMPLETED','conclusion':'SUCCESS','startedAt':'2026-12-01T00:02:00Z','completedAt':'2026-12-01T00:03:00Z','detailsUrl':'https://github.com/lab/fork/actions/runs/2','workflowRun':{'workflow':{'name':'CI'}}}]
        if mode=='current-failure':checks[0]['conclusion']='SUCCESS';checks[1]['conclusion']='FAILURE'
        reset('gh-'+mode,head,checks=checks,race=mode=='push-race')
        cmd=['bash','bin/fm-pr-merge.sh','task-lab','https://github.com/lab/fork/pull/5','--expected-head',('b'*40 if mode=='head-mismatch' else head)]
        r=run(cmd,env,expect=0 if mode=='superseded' else 1,timeout=120)
        if mode=='superseded':assert STATE['writes']==1
        else:assert STATE['writes']==0
        TRANS.append(f'Observed: real gh against localhost API: mode={mode}, merge writes={STATE["writes"]}.\n')

def agy_trust():
    d,home,wt,proj,env,head=make_home('agy-trust')
    store=pathlib.Path(env['HOME'])/'.gemini/antigravity-cli/settings.json';store.parent.mkdir(parents=True)
    baseline={'trustedWorkspaces':['/synthetic/preserved'],'model':'synthetic-model','feature':{'enabled':True}}
    store.write_text(json.dumps(baseline));alias=d/'worker-link';alias.symlink_to(wt,target_is_directory=True)
    run(['bash','bin/fm-agy-trust.sh',alias,proj],env,expect=0)
    got=json.loads(store.read_text());assert set(got['trustedWorkspaces'])=={'/synthetic/preserved',str(alias),str(wt.resolve())}
    assert got['model']==baseline['model'] and got['feature']==baseline['feature']
    run(['bash','bin/fm-agy-trust.sh',alias,proj],env,expect=0)
    assert json.loads(store.read_text())==got
    (wt/'subdir').mkdir();other=d/'unrelated';other.mkdir();git('init','-q',str(other))
    for path in (proj,wt/'subdir',other,pathlib.Path(env['HOME'])):
        before=store.read_bytes();run(['bash','bin/fm-agy-trust.sh',path,proj],env,expect=1);assert store.read_bytes()==before
    TRANS.append('Persisted Antigravity settings JSON (synthetic isolated HOME):\n'+json.dumps(got,indent=2)+'\nObserved: repeated registration was idempotent; primary, subdirectory, unrelated repository, and HOME were rejected without changing the store.\n')
try:
    for name,fn in [('credential-resolution',credentials),('bitbucket-green-merge',bb_merge),('bitbucket-head-and-check-guards',bb_guards),('github-current-check-and-head-guards',gh_merge),('agy-trust-scope',agy_trust)]:
        if not os.environ.get('LIVE_ONLY') or os.environ['LIVE_ONLY'] in name:note(name,fn)
finally:
    server.shutdown();server.server_close();thread.join(timeout=5)
    unix.shutdown();unix.server_close();unix_thread.join(timeout=5);SOCKET.unlink(missing_ok=True)
    (EVID/'local-forge-requests.json').write_text(json.dumps(EVENTS,indent=2))
    (EVID/'live-results.json').write_text(json.dumps(RESULTS,indent=2))
    print('Local TLS proxy stopped and joined.',flush=True)
