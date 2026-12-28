"""Rehearse the whole approved-release path offline: approval, supervisor, scoring, rule."""
import argparse
import json
from pathlib import Path
import shutil
from unittest.mock import patch
import common
import campaign
import cell
import forgetful
import provider

WANT={'pass':('RUNNER_WORKS',2,'complete'),'m05_rejected':('STOP',0,'complete'),'m03_loops':('STOP',1,'complete'),'outage':('VOID',0,'stopped')}


def main():
    p=argparse.ArgumentParser();p.add_argument('--scenario',choices=WANT,required=True);p.add_argument('--manifest',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True);manifest=json.loads(a.manifest.read_text());baseline=Path(manifest['baseline_path'])
    copied=json.loads(json.dumps(manifest))
    for w in copied['workspaces']:
        target=out/'workspaces'/(w['task']+'_'+w['condition']);shutil.copytree(w['path'],target);w['path']=str(target)
    models={}
    for task in ('M05','M03'):
        lookups=forgetful.lookups_from_v3(cell.JOURNAL,task+'_solo');sizes={x['path']:(baseline/x['path']).stat().st_size for x in lookups if x['kind']=='read'}
        models[task]=forgetful.Forgetful(lookups,cell.reference_edits(task,baseline,out),sizes)

    class Fake(provider.HTTP):
        offline_only=True;posts=0
        def request(self,path,payload=None,timeout=60):
            if path.startswith('models/'):return (common.PACKAGE/'provider_snapshot.json').read_text()
            if path=='credits':return '{"data":{"total_credits":10,"total_usage":0}}'
            if path=='key':return '{"data":{"limit_remaining":10}}'
            self.posts+=1;task=payload['messages'][1]['content'][2:5]
            if a.scenario=='outage' and self.posts==3:raise RuntimeError('OPENROUTER_HTTP_503')
            action=models[task].choose(payload['messages'])
            if a.scenario=='m05_rejected':action={'kind':'finish'}
            if a.scenario=='m03_loops' and task=='M03':action={'kind':'search','text':'EvidenceLedger','prefix':''}
            return forgetful.canonical(forgetful.body(self.posts,payload,forgetful.canonical(action),common.MODEL))

    release=campaign.prepare(copied,out/'campaign');path=out/'release.json';path.write_text(json.dumps(release,indent=2)+'\n');fake=Fake('offline-placeholder')
    with patch('urllib.request.OpenerDirector.open',side_effect=AssertionError('NETWORK_FORBIDDEN')):
        result=campaign.execute_release(path,common.sha(path),fake)
        try:campaign.execute_release(path,common.sha(path),fake)
        except (FileExistsError,ValueError):pass
        else:raise AssertionError('CONSUMED_RELEASE_REUSED')
    decision,accepted,status=WANT[a.scenario];ran=[o['attempt'] for o in result['outcomes']]
    assert (result['decision']['decision'],result['accepted'],result['status'])==(decision,accepted,status),result
    assert ran==(['M05_solo','M03_solo'] if a.scenario in ('pass','m03_loops') else ['M05_solo']),ran
    assert result['mode']=='paid_path_simulation' and result['new_paid_requests']==0
    assert (result['billing']['unresolved'] is not None)==(a.scenario=='outage')
    for w in manifest['workspaces']:common.legacy.verify_workspace(Path(w['path']),manifest,w['task'],w['condition'])
    shutil.rmtree(out/'workspaces')
    print(json.dumps({'scenario':a.scenario,'decision':result['decision']['decision'],'accepted':accepted,'attempts_run':ran,'simulated_requests':fake.posts,'new_paid_requests':0}))

if __name__=='__main__':main()
