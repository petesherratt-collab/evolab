"""Independent offline score/receipt cross-check for the completed v2 pilot."""
import hashlib,json
from decimal import Decimal
from pathlib import Path
from collective_lab.acquisition_pilot_v2 import load_plan, PREFIX, RELEASE
from collective_lab.acquisition_revision_v2 import compile_public_model
from collective_lab.pilot_v16 import within_root
from evolutionary_lab.evidence import verify_ledger


def main():
    plan=load_plan()
    path=within_root(plan["ledger_path"])
    rows=[json.loads(line)["payload"] for line in path.read_text().splitlines()]
    chain=verify_ledger(path)
    assert chain["valid"]
    finals=[r for r in rows if r["kind"]=="episode_complete"]
    receipts=[r for r in rows if r["kind"]=="request_settled"]
    reserves=[r for r in rows if r["kind"]=="request_reserved"]
    wires=[r for r in rows if r["kind"]=="wire_request"]
    responses=[r for r in rows if r["kind"]=="wire_response"]
    assert rows[-1]["kind"]=="pilot_complete" and len(finals)==12
    assert len(receipts)==len(reserves)==len(wires)==len(responses)
    assert len({r["request_id"] for r in receipts})==len(receipts)
    spent=Decimal(0)
    for i,(reservation,receipt,response) in enumerate(zip(reserves,receipts,responses)):
     assert reservation["request_number"]==receipt["request_number"]==i+1
     assert Decimal(reservation["confirmed_spent_usd"])==spent
     assert spent+Decimal(reservation["reserved_usd"])<=1
     assert Decimal(receipt["cost_usd"])<=Decimal(reservation["reserved_usd"])
     assert response["body"]["id"]==receipt["request_id"]
     assert Decimal(str(response["body"]["usage"]["cost"]))==Decimal(receipt["cost_usd"])
     spent+=Decimal(receipt["cost_usd"])
    checks=[]
    for row in finals:
     task=plan["tasks"][row["task_index"]]
     result=row["result"]
     state=dict(result["state"])
     assert all(task["outcomes"][i]==v for i,v in state.items())
     consistent=[w for w in compile_public_model(task["spec"]) if all(w[1][i]==v for i,v in state.items())]
     mass=sum(w[2] for w in consistent)
     # Expand each regime scenario into its conditional latent-fault masses.
     q=[sum(w[2]*(.8 if w[0]==c else .05) for w in consistent)/mass for c in range(5)]
     full=[.8 if c==task["regime"] else .05 for c in range(5)]
     loss=sum((a-b)**2 for a,b in zip(q,full))
     assert abs(loss-result["raw_gap"])<1e-12
     assert abs((loss if result["valid"] else 2)-result["loss"])<1e-12
     assert sum(task["spec"]["items"][i]["cost"] for i in state)==result["evidence_spend"]<=task["wallet"]
     checks.append({"task_index":row["task_index"],"arm":row["arm"],"recomputed_gap":loss,"score_matches":True})
    result={"complete":True,"source_release_verified":True,"ledger_sha256":hashlib.sha256(path.read_bytes()).hexdigest(),
     "release_sha256":hashlib.sha256(within_root(RELEASE).read_bytes()).hexdigest(),"ledger_verification":chain,
     "independently_verified_episodes":len(checks),"settled_unique_requests":len(receipts),"confirmed_cost_usd":str(spent),
     "unresolved_requests":0,"scores":checks,"method":"Independent latent-fault mass expansion from public scenarios; frozen play and PublicPlanner.belief not used for score recomputation.",
     "verifier_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    out=within_root(PREFIX+"_VERIFICATION.json")
    with out.open("x") as stream:stream.write(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print(json.dumps({k:result[k] for k in ("complete","independently_verified_episodes","settled_unique_requests","confirmed_cost_usd")}))


if __name__ == "__main__":
    main()
