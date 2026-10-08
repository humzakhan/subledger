"""Placeholder: immutable artifact storage and a SQLite manifest.

Future coordinator-only writes must promote checked artifacts before committing
their manifest references. Backups need a consistent database snapshot plus its
referenced immutable objects. No database is created by this module.
"""
