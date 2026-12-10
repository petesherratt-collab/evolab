"""Bounded writable tmpfs, private network, evaluator mounted only after submission."""
import json
import os
from pathlib import Path
import signal
import resource
import subprocess
import tempfile
from common import ROOT, EXPECTED_CHECKS, legacy


def process_limits():
    os.setsid()
    for kind, value in ((resource.RLIMIT_CPU,60),(resource.RLIMIT_AS,1024**3),
                        (resource.RLIMIT_FSIZE,64*1024**2),(resource.RLIMIT_NOFILE,128)):
        resource.setrlimit(kind,(value,value))
    existing=0
    for status in Path('/proc').glob('[0-9]*/status'):
        try:
            fields=dict(line.split(':',1) for line in status.read_text().splitlines() if ':' in line)
            if int(fields['Uid'].split()[0])==os.getuid():existing+=int(fields['Threads'])
        except (OSError,KeyError,ValueError):continue
    resource.setrlimit(resource.RLIMIT_NPROC,(existing+64,existing+64))


def run(workspace, argv, timeout=90, evaluator=False):
    workspace=Path(workspace).resolve()
    if any(p.is_symlink() for p in workspace.rglob('*')):
        raise ValueError('WORKSPACE_SYMLINK')
    if sum(p.stat().st_size for p in workspace.rglob('*') if p.is_file())>96*1024**2:
        raise ValueError('WORKSPACE_STORAGE_LIMIT')
    with tempfile.TemporaryDirectory(prefix='repair-eval-') as directory:
        evaluation=Path(directory)/'evaluator';evaluation.mkdir()
        if evaluator:
            # Deliberately exclude reference repairs and calibration controls.
            source=ROOT/'maintenance_tasks/20261209/acceptance'
            for name in ('checks.py','run_checks.py','fake_transport.py'):
                (evaluation/name).write_bytes((source/name).read_bytes())
        cmd=['bwrap','--unshare-all','--die-with-parent','--new-session',
             '--ro-bind','/usr','/usr','--symlink','usr/bin','/bin',
             '--symlink','usr/lib','/lib','--symlink','usr/lib64','/lib64',
             '--proc','/proc','--dev','/dev','--ro-bind',str(workspace),'/input',
             '--size',str(192*1024**2),'--tmpfs','/work',
             '--size',str(64*1024**2),'--tmpfs','/tmp']
        if evaluator:cmd+=['--ro-bind',str(evaluation),'/evaluator']
        cmd+=['--remount-ro','/','--remount-ro','/dev','--remount-ro','/proc',
              '--chdir','/work','--clearenv','--setenv','PATH','/usr/bin',
              '--setenv','PYTHONDONTWRITEBYTECODE','1']
        bootstrap="import shutil,os,resource;shutil.copytree('/input','/work',dirs_exist_ok=True);resource.setrlimit(resource.RLIMIT_FSIZE,(2097152,2097152));os.chdir('/work');os.execv('/usr/bin/python3',"+repr(['/usr/bin/python3','-I','-B',*argv])+")"
        cmd+=['--','/usr/bin/python3','-I','-B','-c',bootstrap]
        with tempfile.TemporaryFile() as capture:
            p=subprocess.Popen(cmd,stdout=capture,stderr=subprocess.STDOUT,env={'PATH':'/usr/bin:/bin'},preexec_fn=process_limits)
            expired=False
            try:p.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                expired=True;os.killpg(p.pid,signal.SIGKILL);p.wait()
            capture.seek(0);text=capture.read(2*1024**2).decode(errors='replace')
        if p.returncode and 'bwrap:' in text:raise RuntimeError('ISOLATION_FAILED: '+text[:500])
        return {'exit_code':p.returncode,'timeout':expired,'output':text}


def public_tests(workspace,module=None,timeout=90):
    modules=legacy.PUBLIC_TESTS if module is None else (module,)
    if any(m not in legacy.PUBLIC_TESTS for m in modules):raise ValueError('TEST_SCOPE')
    code="import sys,unittest;sys.path.insert(0,'/work');unittest.main(module=None,argv="+repr(['unittest',*modules])+")"
    return run(workspace,['-c',code],timeout=timeout)


def final_score(workspace,task):
    # Candidate's private tool sessions have ended. Only this evaluator sees checks.
    code="""import sys,runpy,json
sys.argv=['run_checks.py','--workspace','/work','--task',TASK,'--output','/tmp/acceptance.json']
try:runpy.run_path('/evaluator/run_checks.py',run_name='__main__')
except SystemExit:pass
print('EVALUATOR_RESULT='+open('/tmp/acceptance.json').read().replace('\\n',' '))
""".replace('TASK',repr(task))
    result=run(workspace,['-c',code],timeout=180,evaluator=True)
    matches=[s.split('=',1)[1] for s in result['output'].splitlines() if s.startswith('EVALUATOR_RESULT=')]
    if result['timeout'] or result['exit_code']!=0 or len(matches)!=1:
        return {'accepted':False,'status':'evaluation_error','acceptance_process':result}
    checks=json.loads(matches[0])
    regression=public_tests(workspace,timeout=180)
    valid=checks.get('tests_run')==EXPECTED_CHECKS[task] and checks.get('skipped')==0
    accepted=valid and checks.get('passed') is True and checks.get('failures')==0 and checks.get('errors')==0 and regression['exit_code']==0 and not regression['timeout'] and 'Ran 38 tests' in regression['output']
    return {'accepted':accepted,'status':'accepted' if accepted else 'rejected','acceptance':checks,'regression':regression}
