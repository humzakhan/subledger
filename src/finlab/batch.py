"""Placeholder: bounded local batches with one coordinator per data root.

Future workers write isolated staging directories; the coordinator owns manifest
writes and publication. Recovery, cancellation, process limits, and verified
cache hits must precede unattended operation. No worker or scheduler exists yet.
"""
