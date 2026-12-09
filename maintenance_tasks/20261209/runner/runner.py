"""Offline repair orchestration; no network/provider adapter or paid launch path."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import resource
import shutil
import signal
import subprocess
import tempfile
import time
from decimal import Decimal

ROOT = Path(__file__).resolve().parents[3]
PUBLIC_TESTS = ('tests.test_framework', 'tests.test_pilot_v16', 'tests.test_distributed_pilot_v1')
ROLES = {'solo': ('solo',), 'team': ('implementer', 'reviewer', 'integrator')}
LIMITS = {'tokens': 60000, 'calls': 40, 'tools': 60, 'seconds': 900, 'dollars': '0.30'}


def money(value):
    result = Decimal(str(value))
    if not result.is_finite() or result < 0:
        raise ValueError('INVALID_MONEY')
    return result


def integer(value):
    if type(value) is not int or value < 0:
        raise ValueError('INVALID_COUNT')
    return value


class Journal:
    def __init__(self, path):
        self.stream = Path(path).open('x')
        self.head = '0' * 64

    def append(self, event):
        row = {'previous': self.head, 'event': event}
        raw = json.dumps(row, sort_keys=True, separators=(',', ':'))
        self.head = hashlib.sha256(raw.encode()).hexdigest()
        self.stream.write(json.dumps({**row, 'hash': self.head}, sort_keys=True) + '\n')
        self.stream.flush()
        os.fsync(self.stream.fileno())

    def close(self):
        self.stream.close()


class Budget:
    def __init__(self, journal):
        self.journal = journal
        self.spent = Decimal(0)
        self.tokens = self.calls = self.tools = 0
        self.pending = None
        self.receipts = set()
        self.started = time.monotonic()

    def clock(self):
        if time.monotonic() - self.started >= LIMITS['seconds']:
            raise ValueError('WALL_LIMIT')

    def reserve(self, dollars, tokens):
        self.clock()
        dollars, tokens = money(dollars), integer(tokens)
        if self.pending is not None:
            raise ValueError('UNRESOLVED_RESERVATION')
        if self.calls >= LIMITS['calls'] or self.spent + dollars > money(LIMITS['dollars']) or self.tokens + tokens > LIMITS['tokens']:
            raise ValueError('BUDGET_LIMIT')
        self.journal.append({'kind': 'reserved', 'dollars': str(dollars), 'tokens': tokens})
        self.pending = (dollars, tokens)
        self.calls += 1

    def settle(self, receipt):
        self.journal.append({'kind': 'raw_offline_receipt', 'receipt': receipt})
        if self.pending is None:
            raise ValueError('NO_RESERVATION')
        identity = receipt.get('id')
        if not isinstance(identity, str) or not identity.strip() or identity in self.receipts:
            raise ValueError('INVALID_RECEIPT_IDENTITY')
        cost = money(receipt['cost'])
        tokens = integer(receipt['input_tokens']) + integer(receipt['output_tokens'])
        if cost > self.pending[0] or tokens > self.pending[1]:
            raise ValueError('RESERVATION_EXCEEDED')
        self.journal.append({'kind': 'settled', 'id': identity, 'cost': str(cost), 'tokens': tokens})
        self.spent += cost
        self.tokens += tokens
        self.receipts.add(identity)
        self.pending = None

    def tool(self):
        self.clock()
        if self.tools >= LIMITS['tools']:
            raise ValueError('TOOL_LIMIT')
        self.tools += 1


def file_path(workspace, name, write=False):
    if not isinstance(name, str) or not name or Path(name).is_absolute() or '..' in Path(name).parts:
        raise ValueError('INVALID_PATH')
    path = workspace / name
    if any(p.is_symlink() for p in [path, *path.parents]):
        raise ValueError('SYMLINK_DENIED')
    if not path.resolve().is_relative_to(workspace.resolve()):
        raise ValueError('PATH_ESCAPE')
    allowed = Path(name).parts[0] in ('collective_lab', 'evolutionary_lab', 'tests') or name in ('TASK.md', 'ACCEPTANCE_CONTRACT.md', 'pyproject.toml')
    if not allowed or (write and (Path(name).parts[0] not in ('collective_lab', 'evolutionary_lab') or path.suffix != '.py')):
        raise ValueError('PATH_SCOPE')
    return path


def process_limits():
    os.setsid()
    resource.setrlimit(resource.RLIMIT_CPU, (60, 60))
    resource.setrlimit(resource.RLIMIT_AS, (1024**3, 1024**3))
    resource.setrlimit(resource.RLIMIT_FSIZE, (2*1024**2, 2*1024**2))
    resource.setrlimit(resource.RLIMIT_NOFILE, (128, 128))
    # Linux counts this limit across the real UID, including existing host threads.
    # Reserve only 64 additional slots; a literal 64 can prevent bwrap starting.
    existing = 0
    for status in Path('/proc').glob('[0-9]*/status'):
        try:
            fields = dict(line.split(':', 1) for line in status.read_text().splitlines() if ':' in line)
            if int(fields['Uid'].split()[0]) == os.getuid():
                existing += int(fields['Threads'])
        except (OSError, KeyError, ValueError):
            continue
    ceiling = existing + 64
    resource.setrlimit(resource.RLIMIT_NPROC, (ceiling, ceiling))


def isolated(workspace, argv, timeout=90):
    """Run fixed Python commands in a disposable copy, without host/network mounts."""
    if not shutil.which('bwrap'):
        raise RuntimeError('ISOLATION_UNAVAILABLE')
    with tempfile.TemporaryDirectory(prefix='repair-test-') as temporary:
        scratch = Path(temporary)/'work'
        shutil.copytree(workspace, scratch, symlinks=True)
        if any(p.is_symlink() for p in scratch.rglob('*')):
            raise ValueError('SYMLINK_DENIED')
        cmd = ['bwrap', '--unshare-all', '--die-with-parent', '--new-session',
               '--ro-bind', '/usr', '/usr', '--symlink', 'usr/bin', '/bin',
               '--symlink', 'usr/lib', '/lib', '--symlink', 'usr/lib64', '/lib64',
               '--proc', '/proc', '--dev', '/dev', '--tmpfs', '/tmp',
               '--bind', str(scratch), '/work', '--chdir', '/work', '--clearenv',
               '--setenv', 'PATH', '/usr/bin', '--setenv', 'PYTHONDONTWRITEBYTECODE', '1',
               '--', '/usr/bin/python3', '-B', *argv]
        with tempfile.TemporaryFile() as output:
            proc = subprocess.Popen(cmd, stdout=output, stderr=subprocess.STDOUT,
                                    env={'PATH': '/usr/bin:/bin'}, preexec_fn=process_limits)
            timed_out = False
            try:
                proc.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                timed_out = True
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait()
            output.seek(0)
            text = output.read(32768).decode(errors='replace')
        if 'bwrap:' in text and proc.returncode != 0:
            raise RuntimeError('ISOLATION_FAILED: ' + text[:1000])
        return {'exit_code': proc.returncode, 'timeout': timed_out, 'output': text}


def verify_workspace(workspace, manifest, task, condition):
    matches = [w for w in manifest['workspaces'] if w['task'] == task and w['condition'] == condition]
    if len(matches) != 1 or Path(matches[0]['path']).resolve() != workspace:
        raise ValueError('WORKSPACE_IDENTITY')
    item = matches[0]
    expected = dict(manifest['base_files_sha256'])
    expected.update({'TASK.md': item['task_brief_sha256'], 'ACCEPTANCE_CONTRACT.md': item['acceptance_contract_sha256']})
    actual = {}
    for p in workspace.rglob('*'):
        if p.is_symlink():
            raise ValueError('SYMLINK_DENIED')
        if p.is_file():
            actual[str(p.relative_to(workspace))] = hashlib.sha256(p.read_bytes()).hexdigest()
    if actual != expected:
        raise ValueError('NONPRISTINE_WORKSPACE')


def replay(workspace, condition, records, output):
    """Trusted harness entry point; CLI first verifies provenance. Records are fake."""
    output.mkdir(parents=True, exist_ok=False)
    journal = Journal(output/'events.jsonl')
    budget = Budget(journal)
    roles = ROLES[condition]
    status, error = 'incomplete', None
    try:
        journal.append({'kind': 'started', 'mode': 'offline_scripted', 'condition': condition, 'limits': LIMITS})
        for index, record in enumerate(records):
            role = roles[index % len(roles)]
            if record['role'] != role:
                raise ValueError('ROLE_ORDER')
            budget.reserve(record['reservation_usd'], record['reservation_tokens'])
            budget.settle(record['receipt'])
            action = record['action']
            budget.tool()
            journal.append({'kind': 'action', 'role': role, 'action': action})
            kind = action['kind']
            if kind == 'read':
                p = file_path(workspace, action['path'])
                start = integer(action.get('offset', 0))
                with p.open('rb') as f:
                    f.seek(start)
                    result = f.read(16000).decode(errors='replace')
            elif kind == 'write':
                if role == 'reviewer':
                    raise ValueError('REVIEWER_WRITE_DENIED')
                p = file_path(workspace, action['path'], write=True)
                content = action['content'].encode()
                if len(content) > 200000:
                    raise ValueError('FILE_TOO_LARGE')
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(content)
                result = {'sha256': hashlib.sha256(content).hexdigest()}
            elif kind == 'test':
                module = action['module']
                if module not in PUBLIC_TESTS:
                    raise ValueError('TEST_SCOPE')
                result = isolated(workspace, ['-m', 'unittest', module], timeout=max(1,min(90,LIMITS['seconds']-(time.monotonic()-budget.started))))
            elif kind == 'message':
                if condition != 'team' or action['to'] not in roles or len(action['text'].encode()) > 16000:
                    raise ValueError('MESSAGE_SCOPE')
                result = {'to': action['to'], 'text': action['text']}
            elif kind == 'finish':
                if role not in ('solo', 'integrator'):
                    raise ValueError('SUBMIT_ROLE')
                status = 'submitted'
                result = 'Final source submitted; evaluator has not scored it.'
            else:
                raise ValueError('UNKNOWN_ACTION')
            journal.append({'kind': 'tool_result', 'role': role, 'result': result})
            if status == 'submitted':
                break
    except Exception as exc:
        status, error = 'stopped', f'{type(exc).__name__}: {exc}'
    finally:
        result = {'mode': 'offline_scripted', 'status': status, 'error': error,
                  'simulated_cost_usd': str(budget.spent), 'new_paid_requests': 0,
                  'tokens': budget.tokens, 'calls': budget.calls, 'tools': budget.tools,
                  'unresolved_reservation': None if budget.pending is None else {'dollars':str(budget.pending[0]),'tokens':budget.pending[1]},
                  'elapsed_seconds': time.monotonic()-budget.started}
        journal.append({'kind': 'ended', **result})
        journal.close()
        (output/'result.json').write_text(json.dumps(result, indent=2)+'\n')
    return result


def check_frozen_inputs(manifest):
    freeze = json.loads((ROOT/'collective_runs/MAINTENANCE_ACCEPTANCE_FREEZE_20261209.json').read_text())
    for name, expected in freeze['files_sha256'].items():
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest() != expected:
            raise ValueError('ACCEPTANCE_SOURCE_CHANGED: ' + name)
    original = json.loads((ROOT/'collective_runs/MAINTENANCE_REPAIR_WORKSPACES_20261209.json').read_text())
    if manifest['base_commit'] != original['base_commit'] or manifest['base_files_sha256'] != original['base_files_sha256']:
        raise ValueError('BASE_PROVENANCE_CHANGED')
    signatures = lambda m: sorted((w['task'],w['condition'],w['task_brief_sha256'],w['acceptance_contract_sha256']) for w in m['workspaces'])
    if signatures(manifest) != signatures(original):
        raise ValueError('TASK_CONTRACT_CHANGED')


def preserve_patch(workspace, manifest, output):
    changed = {}
    for folder in ('collective_lab', 'evolutionary_lab'):
        for path in sorted((workspace/folder).rglob('*.py')):
            name = str(path.relative_to(workspace))
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if digest != manifest['base_files_sha256'].get(name):
                target = output/'changed_sources'/name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, target)
                changed[name] = digest
    (output/'patch_manifest.json').write_text(json.dumps({'base_commit':manifest['base_commit'],'changed_sources_sha256':changed},indent=2)+'\n')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--manifest', type=Path, required=True)
    p.add_argument('--task', choices=('M01','M02','M03','M04','M05'), required=True)
    p.add_argument('--condition', choices=tuple(ROLES), required=True)
    p.add_argument('--script', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    manifest = json.loads(args.manifest.read_text())
    check_frozen_inputs(manifest)
    workspace = Path(next(w['path'] for w in manifest['workspaces'] if w['task']==args.task and w['condition']==args.condition)).resolve()
    verify_workspace(workspace, manifest, args.task, args.condition)
    output=args.output.resolve()
    if output.is_relative_to(workspace):
        raise ValueError('OUTPUT_MUST_BE_EXTERNAL')
    # Prove isolation before recording or accepting any candidate actions.
    probe=isolated(workspace, ['-c', 'print("repair-isolation-ok")'])
    if probe['exit_code'] != 0 or probe['output'].strip() != 'repair-isolation-ok':
        raise RuntimeError('ISOLATION_PROBE_FAILED')
    result = replay(workspace, args.condition, json.loads(args.script.read_text()), output)
    preserve_patch(workspace, manifest, output)
    print(json.dumps(result))
    return 0 if result['status']=='submitted' else 1

if __name__ == '__main__':
    raise SystemExit(main())
