import os,subprocess,time
from pathlib import Path
lab=Path(Path('.nm-test/agy-home').read_text().strip())
ev=Path('~/.no-mistakes/evidence/01M8TYJWEWERK9T401T1SYEJMF')
channel=lab/'state/.agy-rewake-channel'
data=channel.read_text()
conv=next(x.partition('=')[2] for x in data.splitlines() if x.startswith('conversation='))
channel.write_text('\n'.join('address=127.0.0.1:1' if x.startswith('address=') else x for x in data.splitlines())+'\n')
(lab/'config/agy-async').touch()
env=os.environ.copy()
for k in ['FM_ROOT_OVERRIDE','FM_STATE_OVERRIDE','FM_DATA_OVERRIDE','FM_CONFIG_OVERRIDE','FM_PROJECTS_OVERRIDE']:
    env.pop(k,None)
env.update(FM_HOME=str(lab),FM_POLL='1',FM_SIGNAL_GRACE='0',FM_AGY_REWAKE_POLL='1',FM_AGY_REWAKE_SEND_TIMEOUT='2',FM_AGY_REWAKE_SEND_RETRIES='2',FM_AGY_REWAKE_SEND_BACKOFF='0')
p=subprocess.run(['bash','bin/fm-agy-rewake.sh','ensure',conv],env=env,text=True,capture_output=True)
assert p.returncode==0,(p.returncode,p.stderr)
for _ in range(300):
    if (lab/'state/.agy-rewake-delivery-failed').exists() and not channel.exists():break
    time.sleep(.2)
else:raise AssertionError('delivery exhaustion was not recorded')
queue=(lab/'state/.wake-queue').read_text()
assert 'lab-revocation' in queue and 'agy-rewake-delivery' in queue
with (ev/'agy-delivery-failure.log').open('w') as f:
    f.write('Injected unreachable loopback channel address into the disposable registration. Used real agy agentapi sends with two bounded attempts.\n')
    f.write((lab/'state/.agy-rewake.log').read_text())
    f.write('\nOne-shot notice:\n'+(lab/'state/.agy-rewake-delivery-failed').read_text())
    f.write('\nDurable queue retains original wake and adds delivery-failure wake:\n'+queue+'\n')
