"""Optional conservative exact-key Overture baseline; never downloads data."""
from __future__ import annotations
from contextlib import closing
import hashlib
import sqlite3
from finlab.lab.paths import check_path, data_root
from .adapters import category
from .io import Inputs, legacy


def predict(rows: list[dict], inputs: Inputs) -> list[dict] | None:
    path = check_path(data_root() / 'reference/places/places_v1.sqlite')
    if not path.is_file():
        return None
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):
            digest.update(block)
    inputs.hashes['places_database'] = digest.hexdigest()
    normalize = legacy('categorize').merchant_key
    result = []
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)) as db:
        db.execute('PRAGMA query_only=ON')
        # Bound each query even when an index is missing or the DB is malformed.
        budget = [0]
        def progress():
            budget[0] += 1
            return int(budget[0] > 10000)
        db.set_progress_handler(progress,1000)
        for row in rows:
            budget[0] = 0
            hits = db.execute('SELECT DISTINCT l3 FROM places WHERE norm_key=? LIMIT 2',
                              (normalize(row['raw_description']),)).fetchall()
            raw = hits[0][0] if len(hits)==1 else None
            result.append({'txn_id':row['txn_id'],'category':raw,
                           'confidence':1.0 if category(raw) else 0.0,'method':'lookup'})
    return result
