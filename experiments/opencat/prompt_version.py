"""Prompt-v2: sign-correct public transaction directions; zero is neutral.

Frozen prompt-v1 strings are corrected only at the exact Query field's
Direction label. Example JSON fields are corrected only when direction exists.
"""
import hashlib
import json
import re
from decimal import Decimal
from pathlib import Path

VERSION = 'prompt-v2'

def direction(amount: str) -> str:
    value = Decimal(amount)
    if not value.is_finite(): raise ValueError('Finite amount required')
    return 'money out' if value < 0 else 'money in' if value > 0 else 'no money movement'

def correct(text: str) -> tuple[str, int]:
    head, sep, tail = text.partition('\n<Document>: ')
    if not sep or '<Query>: Descriptor: ' not in head:
        raise ValueError('Expected orientation A transaction query')
    pattern = r'(?m)^(Amount: ([^\n]+)\nDirection: )(money out|money in|no money movement)(?=\nDate: )'
    matches = list(re.finditer(pattern, head))
    if len(matches) != 1: raise ValueError('Exactly one query direction required')
    expected = sum(direction(m[2]) != m[3] for m in matches)
    swaps = 0
    def replace(m):
        nonlocal swaps
        wanted = direction(m[2]); swaps += wanted != m[3]
        return m[1] + wanted
    head = re.sub(pattern, replace, head)
    lines = head.split('\n')
    examples = False
    for i, line in enumerate(lines):
        if line == 'Confirmed in-ledger examples:': examples = True; continue
        if examples and line:
            example = json.loads(line)
            if 'direction' in example:
                wanted = direction(example['amount'])
                expected += example['direction'] != wanted
                swaps += example['direction'] != wanted
                example['direction'] = wanted
                # Replace only this JSON field value; preserve every other byte.
                fields = list(re.finditer(r'((?:\{|,)\s*"direction"\s*:\s*)("(?:\\.|[^"\\])*")', line))
                if len(fields) != 1: raise ValueError('Exactly one example direction field required')
                if example['direction'] != wanted: raise AssertionError('Direction assignment failed')
                field = fields[0]
                old = json.loads(field[2])
                if old != wanted:
                    lines[i] = line[:field.start(2)] + json.dumps(wanted) + line[field.end(2):]
    result = '\n'.join(lines) + sep + tail
    # v1 has one inverted query field; v2 is idempotent. Count is explicit.
    if swaps != expected: raise AssertionError('Direction swap count mismatch')
    return result, swaps

def receipt() -> dict:
    return dict(prompt_version=VERSION, prompt_version_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())

