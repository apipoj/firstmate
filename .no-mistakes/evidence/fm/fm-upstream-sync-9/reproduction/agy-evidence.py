import subprocess, re, html, json, time, os
from pathlib import Path

root=Path.cwd()
ev=Path('~/.no-mistakes/evidence/01M8TYJWEWERK9T401T1SYEJMF')
lab=Path('.nm-test/agy-home').read_text().strip()
lab=Path(lab)
tm=['tmux','-S','.nm-test/agy.sock']

def capture(name):
    text=subprocess.check_output(tm+['capture-pane','-p','-t','primary','-S','-220'],text=True)
    text=re.sub(r'[\w.+-]+@[\w.-]+','[login redacted]',text)
    (ev/(name+'.txt')).write_text(text)
    (ev/(name+'.html')).write_text('<!doctype html><meta charset="utf-8"><title>Actual agy terminal capture</title><style>body{background:#121417;color:#eee;padding:24px}pre{font:14px/1.45 monospace;white-space:pre-wrap}</style><pre>'+html.escape(text)+'</pre>')
    return text

if __name__=='__main__':
    capture('agy-async-delivered')
    with (ev/'agy-runtime.log').open('w') as out:
        out.write('Real agy version: '+subprocess.check_output(['agy','--version'],text=True))
        out.write('Lab home: '+str(lab)+'\n')
        out.write('PTY geometry: '+subprocess.check_output(tm+['display-message','-p','#{window_width}x#{window_height}'],text=True))
        out.write('Channel file mode: '+oct((lab/'state/.agy-rewake-channel').stat().st_mode & 0o777)+'\n')
        out.write('Wake queue bytes after model acknowledgement: '+str((lab/'state/.wake-queue').stat().st_size)+'\n')
        out.write((lab/'state/.agy-rewake.log').read_text())
    env=os.environ.copy()
    for k in ['FM_ROOT_OVERRIDE','FM_STATE_OVERRIDE','FM_DATA_OVERRIDE','FM_CONFIG_OVERRIDE','FM_PROJECTS_OVERRIDE']:
        env.pop(k,None)
    env['FM_HOME']=str(lab)
    env.update({'ANTIGRAVITY_CONVERSATION_ID':'forged-conversation','ANTIGRAVITY_LS_ADDRESS':'127.0.0.1:1','ANTIGRAVITY_CSRF_TOKEN':'synthetic-forgery','ANTIGRAVITY_AGENTAPI_EXE':subprocess.check_output(['which','agy'],text=True).strip()})
    before=(lab/'state/.agy-rewake-channel').read_bytes()
    p=subprocess.run(['bash','bin/fm-agy-rewake.sh','register'],env=env,text=True,capture_output=True)
    assert p.returncode!=0 and (lab/'state/.agy-rewake-channel').read_bytes()==before
    with (ev/'agy-safety.log').open('w') as out:
        out.write('Non-owner registration exit='+str(p.returncode)+'\n'+p.stdout+p.stderr+'Channel remained byte-identical.\n')
        owner=(lab/'state/.lock').read_text().strip()
        env.update({'FM_AGY_SESSION_OWNER_PID':owner,'FM_AGY_SESSION_OWNER_IDENTITY':subprocess.check_output(['bash','-c','. bin/fm-wake-lib.sh; . bin/fm-session-lock-lib.sh; fm_session_pid_identity "$1"','_',owner],env=env,text=True).strip(),'FM_AGY_DELEGATE_SECRET':'forged'})
        p=subprocess.run(['bash','-c','. bin/fm-wake-lib.sh; . bin/fm-session-lock-lib.sh; fm_session_lock_agy_delegate_adopt; if fm_session_lock_owned_by_self "$FM_HOME/state"; then echo "unexpected owner"; exit 1; else echo "discoverable owner identity without fd-8 secret refused"; fi'],env=env,text=True,capture_output=True)
        assert p.returncode==0
        out.write(p.stdout+p.stderr)
        pid=int((lab/'state/.agy-rewake.pid').read_text().split()[0])
        (lab/'config/agy-async').unlink()
        p=subprocess.run(['bash','-c','. bin/fm-wake-lib.sh; fm_wake_append check lab-revocation "synthetic wake retained after revocation"'],env=env,text=True,capture_output=True)
        assert p.returncode==0
        for _ in range(100):
            try:os.kill(pid,0)
            except ProcessLookupError:break
            state=subprocess.check_output(['ps','-o','stat=','-p',str(pid)],text=True).strip()
            if state.startswith('Z'):break
            time.sleep(.1)
        else:raise AssertionError('rewaker remained live after opt-out')
        out.write('Opt-out stopped the real rewaker pid='+str(pid)+'\n')
        queue=(lab/'state/.wake-queue').read_text()
        assert 'lab-revocation' in queue
        out.write('Durable synthetic wake retained:\n'+queue+'\n')
        out.write((lab/'state/.agy-rewake.log').read_text())
