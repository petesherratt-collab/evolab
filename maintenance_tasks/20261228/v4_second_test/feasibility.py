import sys,json
from pathlib import Path
R=Path.cwd();sys.path.insert(0,str(R/'maintenance_tasks/20261228/runner_v4'))
import cell,forgetful
M='/tmp/evolab-maintenance-v3-workspaces-20261210/workspaces.json'
task,out=sys.argv[1:];base=Path(json.load(open(M))['baseline_path']);scratch=Path(out+'_x');scratch.mkdir()
edits=cell.reference_edits(task,base,scratch);orig=forgetful.lookups_from_v3
def more(j,a):
    found=orig(j,a);n=len(found)
    for e in edits:
        data=(base/e['path']).read_bytes();s=data.index(e['old'].encode());t=s+len(e['old'].encode())
        while s<t:
            if not any(f['kind']=='read' and f['path']==e['path'] and f.get('offset',0)<=s and min(t,s+1)<=f.get('offset',0)+f.get('length',1600) for f in found):
                start=data.rfind(b'\n',0,s)+1;found.append({'kind':'read','path':e['path'],'offset':start,'length':1800})
            s=min(t,max(f.get('offset',0)+f.get('length',1600) for f in found if f['kind']=='read' and f['path']==e['path'] and f.get('offset',0)<=s))
    print(task,'v3 lookups',n,'added reads',len(found)-n,'edits',len(edits),'edit bytes',sum(len(e['old'])+len(e['new']) for e in edits));return found
forgetful.lookups_from_v3=more
sys.argv=['cell','--engine','v4','--memory','new','--reserve','new','--task',task,'--manifest',M,'--output',out];cell.main()
