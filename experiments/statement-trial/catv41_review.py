"""Display every sampled row; record explicit, manually authored agent judgments."""
from catv41_common import *
import argparse

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--split');ap.add_argument('--record',type=Path);args=ap.parse_args()
    sample=json.loads((OUT/'reports/review_rows.json').read_text())
    if args.record:
        # This input is written by the reviewing agent AFTER reading the sample.
        judgment=json.loads(args.record.read_text());reviewed=judgment['row_ids_reviewed']
        expected=[r['id'] for values in sample.values() for r in values]
        if sorted(reviewed)!=sorted(expected):raise ValueError('review must explicitly cover every sample row')
        by={r['id']:r for values in sample.values() for r in values}
        bad=judgment['unrealistic']
        if len({v['id'] for v in bad})!=len(bad):raise ValueError('duplicate judgment')
        for v in bad:
            if v['id'] not in by or not v['reason'].strip():raise ValueError('invalid judgment')
        result={'reviewer':'Codex, single implementation agent self-review; not independent human gold',
          'agent_read_complete':True,'seed':SEED+9,'sample_rows':len(expected),
          'rows_per_split':{s:len(v) for s,v in sample.items()},'row_ids_reviewed':reviewed,
          'unrealistic':bad,'unrealistic_rate':len(bad)/len(expected),
          'fix_trigger_over_10_percent':len(bad)/len(expected)>.10,
          'notes':judgment['notes']}
        write(OUT/'reports/self_review.json',result)
        text=['','## Actual agent self-review','',result['reviewer']+'.',
          f"Read all {len(expected)} rows. Judged unrealistic: {len(bad)}/{len(expected)} ({result['unrealistic_rate']:.2%}).",'',
          '| Row ID | Descriptor | L3 | Why unrealistic |','|---|---|---|---|']
        for v in bad:
            r=by[v['id']];text.append('| '+' | '.join(x.replace('|','/') for x in (r['id'],r['descriptor'],r['l3'],v['reason']))+' |')
        if not bad:text+=['No rows judged unrealistic in this fixed sample; this does not establish population correctness.']
        text+=['',judgment['notes'],'']
        with (OUT/'reports/review_sample.md').open('a',encoding='utf-8') as f:f.write('\n'.join(text))
    else:
        for split,values in sample.items():
            if args.split and args.split!=split:continue
            print('\nSPLIT',split)
            for i,r in enumerate(values,1):
                bk=r['bookkeeping_view']
                ops=','.join(x for x in r['render_ops'] if x.startswith(('profile_','truncate','fictional_','legacy_','authored_')))
                print(f"{i:02d} {r['id']} | {r['descriptor']} | {r['l3']} budget={r['budget_view']} | {r['sign']} {r['amount']} {r['currency']} {r['account_type']}/{r['client_type']} | BK {bk['t2125_line']}/{bk['t776_line']} interest={bk['interest']} principal={bk['loan_principal']} | {ops}")

if __name__=='__main__':main()
