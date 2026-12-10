"""Shared fixed contracts, importing the preserved offline runner without edits."""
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
CAMPAIGN_USD = '3.00'
MAX_OUTPUT = 4096
ORDER = [(task, condition) for i,task in enumerate(('M01','M02','M03','M04','M05'))
         for condition in (('solo','team') if i%2==0 else ('team','solo'))]
EXPECTED_CHECKS = {'M01':5,'M02':5,'M03':3,'M04':3,'M05':3}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=True)


def assert_sources(plan):
    for name, digest in plan['source_sha256'].items():
        if sha(ROOT/name) != digest:
            raise ValueError('SOURCE_CHANGED: '+name)
