"""Create ten separate baseline snapshots without shared Git objects or credentials."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile

BASE='d812414a4fcc1a8b2db3e52b050ec92641f5610c'
BRIEFS={'M01':'M01_RECEIPT_IDENTITY.md','M02':'M02_INTERRUPTED_REPORT.md',
        'M03':'M03_LEDGER_APPEND.md','M04':'M04_MISSING_LEDGER.md','M05':'M05_FROZEN_METRICS.md'}


def hashes(root):
    return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob('*')) if p.is_file()}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--destination',type=Path,required=True)
    args=parser.parse_args();dest=args.destination.resolve()
    if dest.exists():raise FileExistsError(dest)
    repo=Path(__file__).resolve().parents[3]
    dest.mkdir(parents=True);baseline=dest/'_baseline';baseline.mkdir()
    with tempfile.TemporaryFile() as archive:
        subprocess.run(['git','archive','--format=tar',BASE],cwd=repo,stdout=archive,check=True)
        archive.seek(0)
        with tarfile.open(fileobj=archive) as tar:
            members=tar.getmembers()
            for member in members:
                path=(baseline/member.name).resolve()
                if not path.is_relative_to(baseline) or not (member.isfile() or member.isdir()):
                    raise ValueError('UNSAFE_ARCHIVE_MEMBER')
            for member in members:
                target=baseline/member.name
                if member.isdir():target.mkdir(parents=True,exist_ok=True)
                else:
                    target.parent.mkdir(parents=True,exist_ok=True)
                    with tar.extractfile(member) as source,target.open('xb') as output:shutil.copyfileobj(source,output)
                    target.chmod(member.mode & 0o777)
    expected=hashes(baseline)
    for secret in ('.git','.env','.collective-freeze-ed25519.pem'):
        if (baseline/secret).exists():raise ValueError('UNEXPECTED_PRIVATE_FILE')
    prepared=[]
    for task,brief in BRIEFS.items():
        text=(repo/'maintenance_tasks/20261209'/brief).read_bytes()
        for condition in ('solo','team'):
            workspace=dest/f'{task}_{condition}'
            shutil.copytree(baseline,workspace)
            if hashes(workspace)!=expected:raise ValueError('SNAPSHOT_COPY_CHANGED')
            (workspace/'TASK.md').write_bytes(text)
            contract=(Path(__file__).resolve().parent/'ACCEPTANCE_CONTRACT.md').read_bytes()
            (workspace/'ACCEPTANCE_CONTRACT.md').write_bytes(contract)
            prepared.append({'task':task,'condition':condition,'path':str(workspace),
                             'task_brief_sha256':hashlib.sha256(text).hexdigest(),
                             'acceptance_contract_sha256':hashlib.sha256(contract).hexdigest(),
                             'pristine_base_verified':True})
    manifest={'schema':'maintenance-workspaces-v1','base_commit':BASE,'baseline_path':str(baseline),
              'base_files_sha256':expected,'workspaces':prepared,'execution_authorized':False,
              'paid_requests':0,'evaluator_material_in_workspaces':False,
              'note':'Separate file snapshots, not OS isolation. Future model tool access must be restricted to its own snapshot.'}
    with (dest/'workspaces.json').open('x') as f:json.dump(manifest,f,indent=2);f.write('\n')
    print(json.dumps({'workspaces':len(prepared),'base_files':len(expected),'manifest':str(dest/'workspaces.json'),'paid_requests':0}))

if __name__=='__main__':main()
