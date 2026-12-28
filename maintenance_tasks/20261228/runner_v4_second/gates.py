"""Rerun every v4 gate for this package, side by side. No network or paid calls."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from common import PACKAGE,ROOT,legacy
import campaign

UNITS={'1':'Gate1MoneyAndIsolation','2':'Gate2Store','3':'Gate3Reserve','6':'Gate6BadBehaviour'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--manifest',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False);started=time.monotonic();before=campaign.sources()
    env={k:v for k,v in os.environ.items() if k not in ('OPENROUTER_API_KEY','OPENAI_API_KEY')};jobs={}
    for gate,name in UNITS.items():jobs['unit_'+gate]=['test_v4.py',name]
    for s in ('three','two','small_only','mixed','none','outage'):jobs['rehearse_'+s]=['rehearse.py','--scenario',s,'--manifest',str(a.manifest),'--output',str(out/('rehearse_'+s))]
    for task in ('M03','M04','M05'):
        for engine,memory,reserve in (('v3','old','old'),('v4','old','old'),('v4','old','new'),('v4','new','old'),('v4','new','new')):
            name=f'cell_{engine}_{memory}_{reserve}_{task}'
            jobs[name]=['cell.py','--engine',engine,'--memory',memory,'--reserve',reserve,'--task',task,'--manifest',str(a.manifest),'--output',str(out/name)]
    # M01 is expected to run out of tokens here: a known risk in PLAN.md, not a gate.
    for task in ('M02','M01'):jobs['known_risk_'+task]=['../v4_second_test/feasibility.py',task,str(out/('known_risk_'+task))]
    def run(item):
        name,args=item;r=subprocess.run([sys.executable,'-B',str(PACKAGE/args[0]),*args[1:]],capture_output=True,text=True,env=env,cwd=ROOT,timeout=300)
        (out/(name+'.log')).write_text(r.stdout+r.stderr);return name,r.returncode
    # Jobs mostly wait on disk, so six at once stay well within four cores.
    with ThreadPoolExecutor(6) as pool:codes=dict(pool.map(run,jobs.items()))
    cells={n:json.loads((out/n/'summary.json').read_text()) for n in jobs if n.startswith('cell_') and codes[n]==0}
    ran=all(codes[n]==0 for n in jobs if n.startswith('cell_'))
    def stopped(c):return not c['accepted'] and c['status']=='stopped' and c['edits_made']==0
    old=ran and all(stopped(cells[f'cell_{e}_old_old_{t}']) for e in ('v3','v4') for t in ('M03','M04','M05'))
    new=ran and all(cells[f'cell_v4_new_new_{t}']['accepted'] for t in ('M03','M04','M05'))
    manifest=json.loads(a.manifest.read_text());legacy.check_frozen_inputs(manifest)
    for w in manifest['workspaces']:legacy.verify_workspace(Path(w['path']),manifest,w['task'],w['condition'])
    gates={'1_money_and_isolation':codes['unit_1']==0 and all(codes[n]==0 for n in jobs if n.startswith('rehearse_')),'2_store':codes['unit_2']==0,
           '3_reserve':codes['unit_3']==0,'4_forgetful_model_runs':ran,'5_two_by_two':old and new,'6_bad_behaviour':codes['unit_6']==0}
    record={'schema':'maintenance-v4-second-gates-v1','all_gates_pass':all(gates.values()) and campaign.sources()==before,'gates':gates,
            'old_settings_fail_as_v3':old,'new_settings_pass':new,'exit_codes':codes,'cells':cells,'known_risks':{t:json.loads((out/('known_risk_'+t)/'summary.json').read_text()) for t in ('M02','M01') if codes['known_risk_'+t]==0},'new_paid_requests':0,'seconds':round(time.monotonic()-started),
            'limitation':'Known lookups, known fixes and synthetic billing. Not evidence that a real model will edit or repair.','source_sha256':before}
    (out/'gates.json').write_text(json.dumps(record,indent=2)+'\n')
    print(json.dumps({k:record[k] for k in ('all_gates_pass','gates','seconds')}))
    for c in cells.values():print(c['engine'],c['memory'],c['reserve'],c['task'],c['status'],c['error'],'accepted',c['accepted'],'calls',c['calls'],'tokens',c['tokens'],'edits',c['edits_made'],'errors',c['action_errors'],'max',c['largest_request_bytes'])
    for t,c in record['known_risks'].items():print('known risk',t,c['status'],c['error'],'accepted',c['accepted'],'calls',c['calls'],'tokens',c['tokens'])
    return 0 if record['all_gates_pass'] else 1

if __name__=='__main__':raise SystemExit(main())
