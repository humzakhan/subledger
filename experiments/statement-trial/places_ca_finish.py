"""Bind current public-reference receipts after the frozen rerun."""
import json
import shutil
import sys
import sqlite3
import importlib.metadata
from places_sources import ROOT,HERE,sha,write
from places_ca_eval import NATIVE

def main() -> None:
    out=ROOT/'reports/canada_fix'
    merged=json.loads((out/'merged.json').read_text())
    audit=json.loads((out/'stages.json').read_text())
    if audit['ca_missing_or_closed_source_members'] or audit['invalid_country_or_known_closed']:
        raise ValueError('source eligibility audit failed')
    sources=json.loads((ROOT/'sources.json').read_text())
    write(out/'before_sources.json',sources)
    sources['normalization']=json.loads((ROOT/'reports/build.json').read_text())
    sources['lookup_storage_fix']={'prior_diagnostic':'reports/canada_fix/before_sources.json',
      'current_cache':json.loads((ROOT/'places_v1.cache.json').read_text()),
      'current_latency':'evaluation/results.json'}
    sources['native_staging_state']='Single verified cache of the Canada coverage fix snapshot; previous snapshot superseded'
    for source in sources['sources']:
        if source.get('source')=='Foursquare OS Places (direct)':
            source['advertised_latest_hf_release']='2026-10-15'
            source['reason']='Official latest acquisition stopped at HF automatic account/contact/conditions gate or Places Portal signup/token. No account, acceptance or token used. Older public mirror metadata/card/HEAD only were inspected; no place files acquired.'
    sources['canada_coverage_fix']={'date':'2026-10-27','db_sha256':merged['sqlite_sha256'],
      'population_policy':merged['population_policy'],'countries':merged['countries'],
      'stage_report':'reports/canada_fix/stages.json','raw_source_unchanged':True,
      'direct_fsq_latest':'not acquired; HF auto gate requires account/contact form/conditions and authorized read token, OR Places Portal signup and portal token',
      'older_fsq':'do-me/foursquare_places_100M reports 2024-11-19, gated false, Apache-2.0; metadata only, not downloaded',
      'prior_evaluation':'attempts/pre-canada-evaluation','current_evaluation':'evaluation',
      'training_export':'pre-fix export not regenerated; belongs to previous DB snapshot'}
    write(ROOT/'sources.json',sources)
    merged['ca_closed_provenance']=audit['ca_missing_or_closed_source_members']
    merged['execution_merge_sha256']=json.loads((out/'merge_started.json').read_text())['code_sha256']
    merged['authored_merge_sha256_at_report']=merged['merge_sha256']
    merged['merge_sha256']=merged['execution_merge_sha256']
    merged['execution_source_note']='Exact executed merge source is archived as reports/canada_fix/executed_places_ca_merge.py and matches the pre-execution receipt. Current source removes a redundant constant zero report field; the independently computed source-member audit supplies that result. Scoring code was unchanged.'
    write(out/'merged.json',merged)
    report=json.loads((ROOT/'reports/build.json').read_text());report.update(merged);write(ROOT/'reports/build.json',report)
    # The shard is a temporary construction output, not another runtime cache.
    shard=NATIVE.parent/'canada_shard.sqlite'
    if shard.exists():shard.unlink()
    disk={'f_free_bytes':shutil.disk_usage('/mnt/f').free,'native_free_bytes':shutil.disk_usage(NATIVE.parent).free,
      'canonical_bytes':(ROOT/'places_v1.sqlite').stat().st_size,'cache_bytes':NATIVE.stat().st_size,
      'native_cache_count':1}
    write(out/'disk.json',disk)
    write(out/'runtime.json',{'python':sys.version,'sqlite':sqlite3.sqlite_version,
      'packages':{name:importlib.metadata.version(name) for name in ('duckdb','rapidfuzz','pyarrow','pyyaml')},
      'execution':'Humza-Desktop WSL authorized venv; at most two heavy jobs; inference alone'})
    files=[ROOT/'sources.json',ROOT/'places_v1.lookup.json',ROOT/'places_v1.cache.json',ROOT/'reports/build.json',
      ROOT/'evaluation/splits.json',ROOT/'evaluation/validation.json',ROOT/'evaluation/frozen_final.json',ROOT/'evaluation/results.json']
    files+=sorted((ROOT/'evaluation').glob('*_predictions.json'))
    files+=sorted(out.glob('*.json'))
    files.append(out/'executed_places_ca_merge.py')
    write(out/'artifacts.json',{'db_sha256':merged['sqlite_sha256'],'files':{str(p.relative_to(ROOT)):sha(p) for p in files},
      'code':{p.name:sha(p) for p in HERE.glob('places_ca_*.py')}})
    note='\n## Canada coverage fix (2026-10-27)\n\n'
    note+=f"Supersedes the Canada counts and current DB/evaluation receipts above. CA 28,438 → {merged['countries']['CA']:,}; US unchanged. Canada unknown statuses are retained as NULL, never claimed open; known closures excluded. Original T2 open-only gate therefore fails. See plan §12 Canada coverage fix and reports/canada_fix/stages.json.\n"
    note+='Current evaluation/ holds geographic rerun cohorts; original receipts are under attempts/pre-canada-evaluation/. One verified native cache remains. Pre-fix categorizer export was not regenerated. Code remains uncommitted.\n'
    with (HERE/'PLACES_NOTES.md').open('a',encoding='utf-8') as f:f.write(note)
    print(disk,flush=True)

if __name__=='__main__':main()
