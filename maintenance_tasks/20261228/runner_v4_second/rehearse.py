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

# Scenario: tasks repaired, expected decision. Other tasks submit unchanged code.
WANT={'three':(('M04','M02','M01'),'TEST_ON_NEW_BUGS'),'two':(('M02','M01'),'TEST_ON_NEW_BUGS'),'small_only':(('M04',),'SMALL_FIXES_ONLY'),
      'mixed':(('M02',),'MIXED_STOP_EXPANDING'),'none':((),'STOP'),'outage':(('M04',),'INCOMPLETE')}


def covering_reads(edits,baseline):
    """Only the reads that show each reference edit, so even M01 can be rehearsed."""
    reads=[]
    for e in edits:
        data=(baseline/e['path']).read_bytes();start=data.index(e['old'].encode());end=start+len(e['old'].encode())
        while start<end:
            r={'kind':'read','path':e['path'],'offset':data.rfind(b'\n',0,start)+1,'length':1800}
            if r not in reads:reads.append(r)
            start=r['offset']+1800
    return reads


def main():
    p=argparse.ArgumentParser();p.add_argument('--scenario',choices=WANT,required=True);p.add_argument('--manifest',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True);manifest=json.loads(a.manifest.read_text());baseline=Path(manifest['baseline_path'])
    copied=json.loads(json.dumps(manifest))
    for w in copied['workspaces']:
        target=out/'workspaces'/(w['task']+'_'+w['condition']);shutil.copytree(w['path'],target);w['path']=str(target)
    models={}
    for task,_ in common.ORDER:
        edits=cell.reference_edits(task,baseline,out);lookups=covering_reads(edits,baseline);sizes={x['path']:(baseline/x['path']).stat().st_size for x in lookups if x['kind']=='read'}
        models[task]=forgetful.Forgetful(lookups,edits,sizes)

    class Fake(provider.HTTP):
        offline_only=True;posts=0
        def request(self,path,payload=None,timeout=60):
            if path.startswith('models/'):return (common.PACKAGE/'provider_snapshot.json').read_text()
            if path=='credits':return '{"data":{"total_credits":10,"total_usage":0}}'
            if path=='key':return '{"data":{"limit_remaining":10}}'
            self.posts+=1;task=payload['messages'][1]['content'][2:5]
            if a.scenario=='outage' and task=='M02':raise RuntimeError('OPENROUTER_HTTP_503')
            action=models[task].choose(payload['messages'])
            if task not in WANT[a.scenario][0]:action={'kind':'finish'}
            return forgetful.canonical(forgetful.body(self.posts,payload,forgetful.canonical(action),common.MODEL))

    release=campaign.prepare(copied,out/'campaign');path=out/'release.json';path.write_text(json.dumps(release,indent=2)+'\n');fake=Fake('offline-placeholder')
    with patch('urllib.request.OpenerDirector.open',side_effect=AssertionError('NETWORK_FORBIDDEN')):
        result=campaign.execute_release(path,common.sha(path),fake)
        try:campaign.execute_release(path,common.sha(path),fake)
        except (FileExistsError,ValueError):pass
        else:raise AssertionError('CONSUMED_RELEASE_REUSED')
    wins,decision=WANT[a.scenario];ran=[o['attempt'] for o in result['outcomes']];outage=a.scenario=='outage'
    assert result['decision']['decision']==decision and result['decision']['accepted']==[t+'_solo' for t in wins],result['decision']
    assert result['status']==('stopped' if outage else 'complete'),result['error']
    assert ran==['M04_solo','M02_solo']+([] if outage else ['M01_solo']),ran
    rejected={r['attempt']:r['failed_task_checks']+r['errored_task_checks'] for r in result['submitted_but_rejected']}
    assert set(rejected)==(set() if outage else {t+'_solo' for t,_ in common.ORDER if t not in wins}) and all(rejected.values()),rejected
    assert result['mode']=='paid_path_simulation' and result['new_paid_requests']==0
    assert (result['billing']['unresolved'] is not None)==outage
    for w in manifest['workspaces']:common.legacy.verify_workspace(Path(w['path']),manifest,w['task'],w['condition'])
    shutil.rmtree(out/'workspaces')
    print(json.dumps({'scenario':a.scenario,'decision':result['decision']['decision'],'accepted':list(wins),'rejected_by':rejected,'attempts_run':ran,'simulated_requests':fake.posts,'new_paid_requests':0}))

if __name__=='__main__':main()
