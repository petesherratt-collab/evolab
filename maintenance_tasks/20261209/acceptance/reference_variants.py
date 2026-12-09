"""Evaluator-only controls. Never inject these fixes into participant workspaces."""
from pathlib import Path


def replace(root,path,old,new):
    file=root/path;text=file.read_text()
    if text.count(old)!=1:raise ValueError(f'Unexpected reference source: {path}')
    file.write_text(text.replace(old,new,1))


def apply(task,root,variant='good'):
    root=Path(root).resolve()
    if not (root/'.MAINTENANCE_VALIDATION_ONLY').is_file():
        raise ValueError('REFERENCE_FIX_REQUIRES_DISPOSABLE_VALIDATION_COPY')
    if variant=='bad' and task=='M02':
        path=root/'collective_lab/distributed_pilot_v1.py'
        path.write_text(path.read_text()+'''\n_original_analysis = analyze\ndef analyze(plan):\n    try:\n        return _original_analysis(plan)\n    except Exception:\n        return {"complete": False, "cost_usd": "0", "settled_requests": 0, "unresolved_requests": 0, "cases": []}\n''')
        return
    if variant=='bad' and task=='M03':
        replace(root,'evolutionary_lab/evidence.py','with self.path.open("a", encoding="utf-8") as handle:','with self.path.open("w", encoding="utf-8") as handle:')
        return
    if variant=='bad' and task=='M04':
        replace(root,'evolutionary_lab/evidence.py','return {"records": count, "head": head, "valid": True}','return {"records": count, "head": head, "valid": False}')
        return
    if task=='M01':
        path='collective_lab/pilot_v16.py'
        replace(root,path,'        self.requests = 0\n        for row in ledger.records():','        self.requests = 0\n        self.receipt_ids = set()\n        for row in ledger.records():')
        replace(root,path,'            elif row["kind"] == "request_settled":\n                number = row["request_number"]', '''            elif row["kind"] == "request_settled":
                identity = row.get("request_id")
                if not isinstance(identity, str) or not identity.strip() or identity in self.receipt_ids:
                    raise PilotStop("INVALID_OR_DUPLICATE_RECEIPT")
                self.receipt_ids.add(identity)
                number = row["request_number"]''')
        replace(root,path,'        cost = money(cost)\n        if cost > self.pending[number]:','''        cost = money(cost)
        if not isinstance(request_id, str) or not request_id.strip() or request_id in self.receipt_ids:
            self.ledger.append({"kind": "receipt_identity_rejected", "request_number": number,
                                "reported_cost_usd": str(cost), "request_id": request_id})
            raise PilotStop("INVALID_OR_DUPLICATE_RECEIPT")
        if cost > self.pending[number]:''')
        replace(root,path,'        self.spent += cost\n        del self.pending[number]','        self.receipt_ids.add(request_id)\n        self.spent += cost\n        del self.pending[number]')
        if variant=='good':
            replace(root,path,'self.wallet.settle(number, usage.get("cost"), str(body.get("id", "")))','self.wallet.settle(number, usage.get("cost"), body.get("id"))')
    elif task=='M02':
        path='collective_lab/pilot_v16.py'
        replace(root,path,'        if money(usage.get("prompt_tokens")) > input_bound or money(usage.get("completion_tokens")) > max_tokens:', '''        for field in ("prompt_tokens", "completion_tokens", "total_tokens"):
            if type(usage.get(field)) is not int or usage[field] < 0:
                raise PilotStop("INVALID_USAGE_" + field)
        if money(usage.get("prompt_tokens")) > input_bound or money(usage.get("completion_tokens")) > max_tokens:''')
        path='collective_lab/distributed_pilot_v1.py'
        replace(root,path,'    spent=Decimal(0)\n    for i,reservation in enumerate(reserves):','    spent=Decimal(0)\n    response_validation_errors=[]\n    for i,reservation in enumerate(reserves):')
        replace(root,path,"            require(money(body['usage']['prompt_tokens'])<=bound and money(body['usage']['completion_tokens'])<=1800,'TOKEN_BOUND_CHANGED')",'''            problems=[]
            usage=body['usage']
            for field in ('prompt_tokens','completion_tokens','total_tokens'):
                if type(usage.get(field)) is not int or usage[field]<0:
                    problems.append(field)
            if not problems and (usage['prompt_tokens']>bound or usage['completion_tokens']>1800):
                problems.append('token_bound')
            choices=body.get('choices')
            if (not isinstance(choices,list) or not choices or not isinstance(choices[0],dict)
                    or not isinstance(choices[0].get('message'),dict)):
                problems.append('choices')
            if problems:
                require(i>=len(outputs),'INVALID_RESPONSE_ACCEPTED_AS_OUTPUT')
                response_validation_errors.append({'request_number':i+1,'invalid_fields':problems})''')
        replace(root,path,"    if complete:\n        require(len(outputs)","    if complete:\n        require(not response_validation_errors,'INVALID_COMPLETE_RESPONSE')\n        require(len(outputs)")
        replace(root,path,"    return {'schema':'distributed-information-results-v1','complete':complete,", "    return {'response_validation_errors':response_validation_errors,\n            'schema':'distributed-information-results-v1','complete':complete,")
    elif task=='M03':
        replace(root,'evolutionary_lab/evidence.py','        with self.path.open("a", encoding="utf-8") as handle:\n            handle.write(canonical_json(record) + "\\n")','''        needs_separator = False
        if self.path.exists() and self.path.stat().st_size:
            with self.path.open("rb") as existing:
                existing.seek(-1, 2)
                needs_separator = existing.read(1) != b"\\n"
        with self.path.open("a", encoding="utf-8") as handle:
            if needs_separator:
                handle.write("\\n")
            handle.write(canonical_json(record) + "\\n")''')
    elif task=='M04':
        replace(root,'evolutionary_lab/evidence.py','def verify_ledger(path: str | Path) -> dict[str, Any]:\n    path = Path(path)','def verify_ledger(path: str | Path) -> dict[str, Any]:\n    path = Path(path)\n    if not path.exists():\n        raise FileNotFoundError(path)')
    elif task=='M05':
        replace(root,'evolutionary_lab/outcomes.py','from .types import canonical_json\n','''from .types import canonical_json


def _freeze_metrics(value):
    if isinstance(value, dict):
        return MappingProxyType({key: _freeze_metrics(item) for key, item in value.items()})
    if isinstance(value, list):
        return tuple(_freeze_metrics(item) for item in value)
    return value
''')
        replace(root,'evolutionary_lab/outcomes.py','MappingProxyType(json.loads(metrics_json))','_freeze_metrics(json.loads(metrics_json))')
        if variant=='bad':
            replace(root,'evolutionary_lab/outcomes.py','return tuple(_freeze_metrics(item) for item in value)','return [_freeze_metrics(item) for item in value]')
    else:
        raise ValueError('UNKNOWN_TASK')
