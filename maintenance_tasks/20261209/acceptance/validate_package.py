"""Exercise checks on original, reference-corrected and deliberately bad copies."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from reference_variants import apply


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workspaces',type=Path,required=True)
    parser.add_argument('--validation-dir',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.validation_dir.exists() or args.output.exists():raise FileExistsError('Refusing to overwrite validation')
    args.validation_dir.mkdir(parents=True)
    manifest=json.loads(args.workspaces.read_text());baseline=Path(manifest['baseline_path'])
    for name,expected in manifest['base_files_sha256'].items():
        assert hashlib.sha256((baseline/name).read_bytes()).hexdigest()==expected,name
    runner=Path(__file__).resolve().with_name('run_checks.py')
    env={k:v for k,v in os.environ.items() if k not in ('OPENROUTER_API_KEY','OPENAI_API_KEY','PYTHONPATH')}
    env['PYTHONDONTWRITEBYTECODE']='1'
    results=[]
    for task in ('M01','M02','M03','M04','M05'):
        for variant in ('baseline','good','bad'):
            if variant=='baseline':root=baseline
            else:
                root=args.validation_dir/f'{task}_{variant}'
                # Only the Python source/test tree is needed for evaluator controls.
                root.mkdir()
                for folder in ('collective_lab','evolutionary_lab','tests'):
                    shutil.copytree(baseline/folder,root/folder)
                shutil.copy2(baseline/'pyproject.toml',root/'pyproject.toml')
                (root/'.MAINTENANCE_VALIDATION_ONLY').write_text('Evaluator control; never a participant result.\n')
                apply(task,root,variant)
            output=(args.validation_dir/f'{task}_{variant}.json').resolve()
            process=subprocess.run([sys.executable,'-B',str(runner),'--workspace',str(root.resolve()),
                                    '--task',task,'--output',str(output)],env=env,capture_output=True,text=True,timeout=180)
            if not output.exists():raise RuntimeError(process.stderr[-4000:])
            result=json.loads(output.read_text())
            expected=variant=='good'
            results.append({'task':task,'variant':variant,'tests_run':result['tests_run'],
                            'passed':result['passed'],'failures':result['failures'],'errors':result['errors'],
                            'exit_code':process.returncode,'matches_expected':result['passed']==expected,
                            'result_sha256':hashlib.sha256(output.read_bytes()).hexdigest(),
                            'failed_tests':result['failed_tests'],'errored_tests':result['errored_tests']})
            print(json.dumps(results[-1]),flush=True)
    package=Path(__file__).resolve().parent
    outcome={'schema':'maintenance-acceptance-validation-v1','base_commit':manifest['base_commit'],
             'results':results,'all_controls_match':all(r['matches_expected'] for r in results),
             'source_sha256':{str(p.relative_to(package)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(package.glob('*.py'))},
             'new_paid_requests':0,'reference_controls_are_not_agent_results':True}
    with args.output.open('x') as f:json.dump(outcome,f,indent=2);f.write('\n')
    return 0 if outcome['all_controls_match'] else 1

if __name__=='__main__':raise SystemExit(main())
