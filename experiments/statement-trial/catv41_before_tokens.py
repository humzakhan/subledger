"""Independent requested v4 token measurement; never writes v4."""
from catv41_common import *
from catv41_diagnostics import token_stats

def main():
    names={}
    for line in (V4/'merchant_parents.jsonl').open():
        r=json.loads(line);names[r['id']]=set(norm_key(r['name']).split())
    stats=token_stats(V4,names)
    write(OUT/'reports/before_tokens.json',{'stats':stats,
      'v4_shards_manifest_sha256':sha(V4/'reports/shard_sha256.json'),
      'v4_parents_sha256':sha(V4/'merchant_parents.jsonl')})
    cache=json.loads((REF/'places_v1.cache.json').read_text());s=SOURCE.stat()
    identity=[s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_ino,s.st_dev]
    if identity!=cache['canonical_identity']:raise ValueError('canonical places identity changed from hash receipt')
    write(OUT/'reports/input_receipts.json',{'places_canonical_identity':identity,
      'places_sha256_from_verified_cache_receipt':cache['canonical_sha256'],
      'method':'read-only DB; identity matches prior canonical SHA-256 receipt, not a fresh 25GB hash',
      'python':__import__('sys').version,'v4_quality_sha256':sha(V4/'reports/quality.json'),
      'v4_shards_manifest_sha256':sha(V4/'reports/shard_sha256.json'),
      'v4_frozen_splits_sha256':sha(V4/'frozen_splits.json')})
    print('BEFORE TOKENS',stats,flush=True)

if __name__=='__main__':main()
