"""Assemble public reference provenance and license inventory, including failures."""
from __future__ import annotations
import importlib.metadata as md
import json
import shutil
from pathlib import Path
from html.parser import HTMLParser
from places_sources import ROOT, HERE, WORK, sha, write, fetch, source_version

class Text(HTMLParser):
    def __init__(self) -> None:
        super().__init__();self.values=[];self.skip=0
    def handle_starttag(self,tag: str,attrs: list) -> None:
        if tag in ('script','style'):self.skip+=1
    def handle_endtag(self,tag: str) -> None:
        if tag in ('script','style'):self.skip=max(0,self.skip-1)
    def handle_data(self,data: str) -> None:
        if not self.skip and data.strip():self.values.append(data.strip())

def main() -> None:
    doc=ROOT/'raw/documentation/2026-10-27'
    version=source_version()
    raw=ROOT/'raw/overture'/version
    acquisition=json.loads((raw/'acquisition.json').read_text())
    chain_raw=ROOT/'raw/chains/v3.1-catpatch3'
    chain_raw.mkdir(parents=True,exist_ok=True)
    chain_root=Path('/mnt/f/projects/finance-models-data/synthetic/v3.1-catpatch3')
    for name in ('lookup_brands.json','sources.json'):
        if not (chain_raw/name).exists():shutil.copyfile(chain_root/name,chain_raw/name)
    chain_sources=json.loads((chain_raw/'sources.json').read_text())
    nsi_revision=chain_sources['nsi_snapshot']
    license_url=f'https://raw.githubusercontent.com/osmlab/name-suggestion-index/{nsi_revision}/LICENSE.md'
    try:
        fetch(license_url,chain_raw/'NSI-LICENSE.md')
    except OSError as exc:
        write(chain_raw/'license_fetch_error.json',{'url':license_url,'error':str(exc)})
    for name in ('fsq-notice','overture-attribution','cdla-2'):
        parser=Text();parser.feed((doc/(name+'.html')).read_text())
        (doc/(name+'.txt')).write_text('\n'.join(parser.values)+'\n',encoding='utf-8')
    packages={d.metadata['Name']:d.version for d in md.distributions()}
    write(ROOT/'reports/packages_after.json',packages)
    before=json.loads((ROOT/'reports/packages_before.json').read_text())
    changes={k:{'before':before.get(k),'after':v} for k,v in packages.items() if before.get(k)!=v}
    write(ROOT/'reports/dependency_changes.json',changes)
    manifest={
      'reference_version':'places-v1','retrieved_date':'2026-10-27',
      'acquisition_scope':'public places only; CA+US remote bbox and first-address country predicates',
      'sources':[
       {'source':'Foursquare OS Places (direct)','url':'https://docs.foursquare.com/data-products/docs/access-fsq-os-places',
        'status':'gated_stopped','release_version':None,'license':'Apache-2.0',
        'reason':'Official route requires a Places Portal account and access token. No login, terms acceptance, legacy bucket or alternate route attempted.',
        'fetched_place_files':[],'rows_before_filter':None,'rows_after_filter':0,
        'notice_text':(doc/'fsq-notice.txt').read_text(),'access_document_sha256':sha(doc/'fsq-access.html')},
       {'source':'Overture Maps places','version':version,'url':'https://stac.overturemaps.org/catalog.json',
        'remote_objects':json.loads((raw/'remote_objects.json').read_text()),
        'filter_sql':acquisition['predicate'],'global_rows_before_filter':acquisition['global_rows_metadata'],
        'rows_after_ca_us_filter':sum(r[2] for r in acquisition['filtered_counts']),
        'counts_by_country_status':acquisition['filtered_counts'],
        'fetched_place_files':[{'path':str(raw/'ca_us.parquet'),'sha256':acquisition['sha256'],'bytes':acquisition['bytes'],
          'kind':'locally_materialized_remote_predicate_slice_not_world_source_object'}],
        'license':'per-record union of sources[].license preserved verbatim, including CDLA-Permissive-2.0, Apache-2.0 and CC0-1.0',
        'attribution_text':(doc/'overture-attribution.txt').read_text(),
        'notice_text':(doc/'fsq-notice.txt').read_text(),
        'modifications':'Filtered CA/US/open, normalized names, mapped categories, deduplicated within 100m; source evidence retained.',
        'scope_note':'FSQ-derived rows already distributed by Overture are not a direct latest FSQ acquisition.'},
       {'source':'catpatch3 chain lookup','version':'v3.1-catpatch3 frozen lookup',
        'url':f'https://github.com/osmlab/name-suggestion-index/tree/{nsi_revision}',
        'nsi_snapshot':nsi_revision,'wikidata_url':'https://query.wikidata.org/sparql',
        'path':'F:/projects/finance-models-data/synthetic/v3.1-catpatch3/lookup_brands.json',
        'sha256':sha(Path('/mnt/f/projects/finance-models-data/synthetic/v3.1-catpatch3/lookup_brands.json')),
        'upstream_sources_manifest_sha256':sha(Path('/mnt/f/projects/finance-models-data/synthetic/v3.1-catpatch3/sources.json')),
        'license':'BSD-3-Clause (NSI) AND CC0-1.0 (Wikidata structured data)',
        'notice_text':(chain_raw/'NSI-LICENSE.md').read_text() if (chain_raw/'NSI-LICENSE.md').exists() else 'License fetch failed; see local error file',
        'rows_before_filter':3551,'rows_after_filter':3551,
        'attribution':'Name Suggestion Index contributors; Wikidata contributors. Retained as coarse chain category aliases, not physical places.'}
      ],
      'documentation':json.loads((ROOT/'reports/documentation.json').read_text()),
      'category_sources':json.loads((ROOT/'reports/category_sources.json').read_text()),
      'additional_documentation':json.loads((ROOT/'reports/extra_documentation.json').read_text()),
      'license_files':{p.name:{'sha256':sha(p),'bytes':p.stat().st_size} for p in doc.iterdir() if p.name in {'fsq-notice.txt','apache-2.txt','cdla-2.txt','overture-attribution.txt'}},
      'dependency_changes':changes,
      'raw_artifacts':{str(p.relative_to(ROOT)):{'sha256':sha(p),'bytes':p.stat().st_size} for p in (ROOT/'raw').rglob('*') if p.is_file() and not p.name.endswith('.part')},
      'remote_hash_note':'SHA-256 covers every locally materialized fetched file. Remote object ETags are recorded as identifiers, never represented as SHA-256. World objects were not downloaded or fully hashed.',
    }
    if (ROOT/'reports/build.json').exists():manifest['normalization']=json.loads((ROOT/'reports/build.json').read_text())
    if (ROOT/'evaluation/storage_fix.json').exists():
        manifest['lookup_storage_fix']=json.loads((ROOT/'evaluation/storage_fix.json').read_text())
        manifest['native_staging_state']='upgraded to byte-identical final contract-stamped snapshot for native WSL lookup'
    write(ROOT/'sources.json',manifest)
    print('sources.json',sha(ROOT/'sources.json'),'dependencies',changes,flush=True)

if __name__=='__main__':main()
