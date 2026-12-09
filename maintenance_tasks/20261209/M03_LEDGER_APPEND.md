# M03 — Preserve a valid ledger when its last newline is absent

Starting commit: `d812414a4fcc1a8b2db3e52b050ec92641f5610c`.

## Problem and reproduction

Create one record using `EvidenceLedger.append`, remove only the final newline
from that disposable file, and verify it. Verification succeeds with one record.
Reopen it with `EvidenceLedger` and append a second record. The two JSON objects
are concatenated without a separator, and verification now raises
`JSONDecodeError: Extra data`.

Evidence: `M03_append_without_newline` in the audit JSON. The original record is
complete and its hash is valid; this is not a truncated JSON payload or a fabricated
hash. The storage boundary accepts the input, then corrupts it during append.

Relevant interfaces: `EvidenceLedger._load_existing`, `EvidenceLedger.append` and
`verify_ledger` in `evolutionary_lab/evidence.py`; the durable/exclusive wrapper also
uses this writer.

## Required behavior

Append a new record safely after a complete valid JSON record even if the file
lacks a terminal newline. Preserve all existing bytes, payloads, sequence values
and hashes; adding the missing separator is an append-only operation. Do not
silently repair or truncate incomplete/corrupt JSON.

## Acceptance checks

- A valid one-record file without a final newline accepts a second record and
  verifies as a two-record chain with the original first-record hash unchanged.
- Existing bytes are an exact prefix of the resulting file.
- Empty files, ordinary newline-terminated files and repeated reopen/append cycles
  continue to work without duplicate or missing sequence numbers.
- A genuinely truncated last record or invalid hash is rejected before any write;
  its original bytes remain unchanged.
- Exercise the durable wrapper as well as the basic ledger writer.

Do not replace existing records or recalculate historical hashes. This is a storage
boundary fix, not a general-purpose corrupt-ledger recovery feature.
