import os,subprocess,time,json
from importlib.machinery import SourceFileLoader
m=SourceFileLoader('ev','.nm-test/agy-evidence.py').load_module()
for _ in range(600):
    screen=subprocess.check_output(m.tm+['capture-pane','-p','-t','primary','-S','-250'],text=True)
    if 'LIVEDEFAULTACK' in screen and (m.lab/'state/.wake-queue').stat().st_size==0:break
    time.sleep(.2)
else:raise AssertionError('synchronous task status wake was not acknowledged')
m.capture('agy-default-delivered')
with (m.ev/'agy-default-runtime.log').open('a') as f:
    f.write('\nDefault synchronous wake result:\n')
    f.write('queue bytes after model acknowledgement='+str((m.lab/'state/.wake-queue').stat().st_size)+'\n')
    f.write((m.lab/'state/.watch-cycle-exits.log').read_text())
(m.lab/'state/live-task.meta').unlink(missing_ok=True)
subprocess.run(m.tm+['send-keys','-t','primary','Escape'],check=True)
time.sleep(1)
env=os.environ.copy()
for k in ['FM_ROOT_OVERRIDE','FM_STATE_OVERRIDE','FM_DATA_OVERRIDE','FM_CONFIG_OVERRIDE','FM_PROJECTS_OVERRIDE']:env.pop(k,None)
env['FM_HOME']=str(m.lab)
p=subprocess.run(['bash','bin/fm-watch-arm.sh','--stop'],env=env,text=True,capture_output=True)
pane_pid=int(subprocess.check_output(m.tm+['display-message','-p','#{pane_pid}'],text=True))
rows=[list(map(int,r.split())) for r in subprocess.check_output(['ps','-axo','pid=,ppid='],text=True).splitlines()]
owned={pane_pid}
for _ in range(20):
    new={pid for pid,ppid in rows if ppid in owned}
    if new<=owned:break
    owned|=new
identities={}
for pid in owned:
    probe=subprocess.run(['ps','-o','lstart=,comm=','-p',str(pid)],text=True,capture_output=True)
    if probe.returncode==0:identities[pid]=probe.stdout.strip()
subprocess.run(m.tm+['kill-server'],check=True)
time.sleep(2)
surviving=[]
for pid,identity in identities.items():
    probe=subprocess.run(['ps','-o','lstart=,comm=','-p',str(pid)],text=True,capture_output=True)
    if probe.returncode==0 and probe.stdout.strip()==identity:
        os.kill(pid,15)
        surviving.append(pid)
for _ in range(50):
    remaining=[]
    for pid in surviving:
        probe=subprocess.run(['ps','-o','stat=','-p',str(pid)],text=True,capture_output=True)
        if probe.returncode==0 and not probe.stdout.strip().startswith('Z'):remaining.append(pid)
    if not remaining:break
    time.sleep(.1)
else:raise AssertionError('owned agy descendants survived cleanup: '+str(remaining))
with (m.ev/'agy-cleanup.log').open('w') as f:
    f.write('Scoped watcher stop exit='+str(p.returncode)+'\n'+p.stdout+p.stderr)
    f.write('Private tmux server stopped.\n')
    f.write('Owned process identities checked='+json.dumps(identities)+'\n')
    f.write('No recorded agy primary descendants remained running.\n')
print('Synchronous delivery acknowledged; private primary, watcher and descendants stopped.')
