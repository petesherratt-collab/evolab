"""Fixed contracts for the second v4 test. Imports the preserved offline helpers without edits."""
import hashlib
import json
from pathlib import Path
import sys
PACKAGE = Path(__file__).resolve().parent
ROOT = PACKAGE.parents[2]
sys.path.insert(0, str(ROOT/'maintenance_tasks/20261209/runner'))
import runner as legacy

MODEL = 'openai/gpt-6.1-sol'
MODEL_VERSION = 'openai/gpt-6.1-sol-20260929'
PROVIDER = 'openai'
LIMITS = dict(legacy.LIMITS)
CAMPAIGN_USD = '0.90'
MAX_OUTPUT = 2048
# All three run whatever the earlier results are.
ORDER = [('M04', 'solo'), ('M02', 'solo'), ('M01', 'solo')]
EXPECTED_CHECKS = {'M01':5,'M02':5,'M03':3,'M04':3,'M05':3}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=True)


def assert_sources(plan):
    for name, digest in plan['source_sha256'].items():
        if sha(ROOT/name) != digest:
            raise ValueError('SOURCE_CHANGED: '+name)


class Stop(Exception):
    """An attempt used up its allowance. This is a runner result, never a void."""
