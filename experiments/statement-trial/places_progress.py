"""Aggregate-only read-only progress for the public reference writer."""
import sqlite3
from places_sources import ROOT
with sqlite3.connect((ROOT/'places_v1.sqlite').resolve().as_uri()+'?mode=ro',uri=True) as db:
    print('committed places',db.execute('SELECT max(id) FROM places').fetchone()[0],flush=True)
