"""Universal gate with independent exact row-local capture checks."""
from decimal import Decimal, InvalidOperation
import unicodedata
from truth import assert_roll


def visible(entry: dict, text: str, capture: bool) -> bool:
    if capture:
        ref=entry.get('row_ref')
        if ref=='__state__': lines=text.splitlines()[:1]
        else: lines=[line for line in text.splitlines() if ref and ref in line.split()]
        if len(lines)!=1: return False
        text=lines[0]
    literal=unicodedata.normalize('NFC',entry['literal'])
    text=unicodedata.normalize('NFC',text)
    if capture and len(literal)<=2: return literal in text.split()
    return ' '.join(literal.split()) in ' '.join(text.split())


def check(example: dict, fields: dict, manifest: dict) -> list[str]:
    errors=[]
    try: assert_roll(fields)
    except (AssertionError, ValueError, InvalidOperation): errors.append('balance_roll')
    text=example['input']; capture=example['format']=='capture'; task=example['task']
    for key,entry in manifest.items():
        if key not in fields or entry['value']!=fields[key] or entry['literal']!=fields[key]: errors.append('manifest_truth')
    if task in ('full_extraction','continuation'): expected=set(fields)
    elif task=='summary_only': expected={k for k in fields if '.transactions.' not in k}
    elif task=='qa': expected={'accounts.0.currency' if 'currency' in example['prompt'] else 'accounts.0.closing_balance'}
    else: expected={'accounts.0.opening_balance','accounts.0.closing_balance'} | {k for k in fields if k.startswith('accounts.0.transactions.') and k.endswith(('.amount','.sign'))}
    if set(example['target'])!=expected: errors.append('field_scope')
    for key,cell in example['target'].items():
        entry=manifest.get(key); survived=entry is not None and visible(entry,text,capture)
        if entry is not None and not survived and not capture: errors.append('printed_literal_lost_native')
        if cell['value'] is not None:
            if not isinstance(cell['value'],str) or cell['reason'] is not None or not isinstance(cell['raw'],str): errors.append('cell_type')
            if entry is None or cell['value']!=entry['value'] or cell['raw']!=entry['literal'] or not survived: errors.append('unsupported_row_value')
            if key.endswith(('.amount','.opening_balance','.closing_balance','.fees','.interest_charged','.credit_limit','.minimum_payment','.annual_rate','.daily_rate')):
                try:
                    if not Decimal(cell['value']).is_finite(): errors.append('decimal_type')
                except (InvalidOperation,ValueError,TypeError): errors.append('decimal_type')
        elif survived: errors.append('printed_but_null')
        elif cell['raw'] is not None or cell['reason']!=('not_printed' if entry is None else 'illegible'): errors.append('null_reason')
    if task in ('qa','reconciliation'):
        key='accounts.0.currency' if task=='qa' and 'currency' in example['prompt'] else 'accounts.0.closing_balance'
        cell=example['target'][key]
        if example.get('answer')!=cell['value'] or example.get('answer_reason')!=cell['reason']: errors.append('canonical_answer')
        if sum(k.endswith('.account') for k in fields)>1 and fields['accounts.0.account'] not in example['prompt']: errors.append('account_question')
        if task=='reconciliation' and all(c['value'] is not None for c in example['target'].values()):
            total=Decimal(fields['accounts.0.opening_balance'])
            for k in expected:
                if k.endswith('.amount'): total+=Decimal(fields[k])*(1 if fields[k[:-6]+'sign']=='+' else -1)
            if Decimal(example['answer'])!=total: errors.append('reconciliation')
    elif example.get('answer')!=example['target'] or example.get('answer_reason') is not None: errors.append('canonical_answer')
    if task=='continuation':
        state=example['prior_state']; a=max(int(k.split('.')[1]) for k in fields if k.startswith('accounts.')); p=f'accounts.{a}.'
        start=6*(max(int(k.split('.')[3]) for k in fields if k.startswith(p+'transactions.'))//6)
        if state.get('start_index')!=start or state.get(p+'product')!=fields[p+'product']: errors.append('continuation_state')
    import json,tiktoken
    # Count the actual training messages, not duplicate diagnostic sidecars.
    from release import messages
    tokens=sum(len(tiktoken.get_encoding('cl100k_base').encode(m['content']))+4 for m in messages(example))+3
    if tokens>8192: errors.append('token_limit')
    return errors
