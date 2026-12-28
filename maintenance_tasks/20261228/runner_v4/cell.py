"""Run one two-by-two cell. Offline only; one process per cell so they can run together."""
import argparse
import importlib.util
import json
from pathlib import Path
import shutil
import sys
from types import SimpleNamespace
from unittest.mock import patch
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
V3=ROOT/'maintenance_tasks/20261210/runner_v3_live'
JOURNAL=ROOT/'collective_runs/MAINTENANCE_V3_LIVE_CAMPAIGN_20261228/events.jsonl'


def reference_edits(task,baseline,scratch):
    sys.path.append(str(ROOT/'maintenance_tasks/20261209/acceptance'))
    from reference_variants import apply
    spec=importlib.util.spec_from_file_location('v3_fixture_source',V3.with_name('runner_v3')/'validate.py')
    source=(V3.with_name('runner_v3')/'validate.py').read_text()
    # Reuse only the frozen diff helper, without importing the v3 runner modules.
    start=source.index('def replacements(');end=source.index('def trajectory(')
    space={'difflib':__import__('difflib')};exec(compile(source[start:end],spec.origin,'exec'),space)
    reference=scratch/'reference';shutil.copytree(baseline,reference)
    (reference/'.MAINTENANCE_VALIDATION_ONLY').write_text('Evaluator fixture.\n')
    apply(task,reference,'good');edits=space['replacements'](baseline,reference);shutil.rmtree(reference)
    return edits


def main():
    p=argparse.ArgumentParser();p.add_argument('--engine',choices=('v3','v4'),required=True)
    p.add_argument('--memory',choices=('old','new'),required=True);p.add_argument('--reserve',choices=('old','new'),required=True)
    p.add_argument('--task',required=True);p.add_argument('--manifest',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True)
    if a.engine=='v3' and (a.memory,a.reserve)!=('old','old'):raise ValueError('FROZEN_V3_HAS_ONE_CONFIGURATION')
    sys.path.insert(0,str(HERE));import forgetful
    sys.path.remove(str(HERE));sys.path.insert(0,str(V3 if a.engine=='v3' else HERE))
    for name in ('common','provider','context','engine'):sys.modules.pop(name,None)
    import common,provider,engine,accounting
    manifest=json.loads(a.manifest.read_text());baseline=Path(manifest['baseline_path'])
    edits=reference_edits(a.task,baseline,out);lookups=forgetful.lookups_from_v3(JOURNAL,a.task+'_solo')
    sizes={x['path']:(baseline/x['path']).stat().st_size for x in lookups if x['kind']=='read'}
    model=forgetful.Forgetful(lookups,edits,sizes);choices=[]

    class Fake(provider.HTTP):
        offline_only=True
        def request(self,path,payload=None,timeout=60):
            if path.startswith('models/'):return (common.PACKAGE/'provider_snapshot.json').read_text()
            assert path=='chat/completions'
            action=model.choose(payload['messages']);choices.append(action['kind'])
            return forgetful.canonical(forgetful.body(len(choices),payload,forgetful.canonical(action),common.MODEL))

    workspace=out/'workspace';shutil.copytree(next(w['path'] for w in manifest['workspaces'] if (w['task'],w['condition'])==(a.task,'solo')),workspace)
    options={}
    if a.engine=='v4':
        from context import Context
        reserve=provider.token_reserve if a.reserve=='new' else (lambda size:size+4096+4096)
        if a.memory=='new':options['make_context']=lambda pinned:Context(pinned,reserve)
        else:
            spec=importlib.util.spec_from_file_location('frozen_v3_context',V3/'context.py')
            frozen=importlib.util.module_from_spec(spec);spec.loader.exec_module(frozen)
            frozen.provider=SimpleNamespace(payload=provider.payload,quote=lambda r:provider.quote(r,reserve))
            class OldMemory:
                def __init__(self,pinned):self.inner=frozen.Context(pinned)
                def append(self,raw,action,result,workspace):self.inner.append(raw,result);return result
                def select(self,billing):return self.inner.select([],billing)
            options['make_context']=OldMemory
    journal=common.legacy.Journal(out/'events.jsonl');wallet=accounting.Wallet(journal)
    plan={'workspace_manifest':manifest,'source_sha256':{}}
    with patch('urllib.request.OpenerDirector.open',side_effect=AssertionError('NETWORK_FORBIDDEN')):
        outcome=engine.attempt(workspace,a.task,'solo',Fake('offline-placeholder'),wallet,journal,plan,out/'attempt',**options)
    journal.close();shutil.rmtree(workspace)
    rows=[json.loads(l)['event'] for l in (out/'events.jsonl').read_text().splitlines()]
    summary={'engine':a.engine,'memory':a.memory,'reserve':a.reserve,'task':a.task,'status':outcome['status'],'error':outcome['error'],
      'accepted':outcome['score']['accepted'],'calls':len(choices),'tokens':wallet.attempts[a.task+'_solo']['tokens'],
      'lookups_needed':len(lookups),'edits_needed':len(edits),'edits_made':choices.count('replace'),
      'action_errors':sum('action_error' in e['result'] for e in rows if e['kind']=='tool_result'),
      'largest_request_bytes':max(e['request_bytes'] for e in rows if e['kind']=='context_selected')}
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))

if __name__=='__main__':main()
