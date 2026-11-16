"""Consume sealed scoring authorization before evaluating; failed runs consume use."""
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from .manifest import sha256


def consume(set_dir: Path, ticket_path: Path | None, systems: list[str]) -> None:
    if ticket_path is None:
        raise ValueError('Sealed set requires a ticket')
    ticket = json.loads(ticket_path.read_text(encoding='utf-8'))
    digest = sha256(set_dir / 'manifest.json')
    use, maximum = ticket.get('use_number'), ticket.get('max_uses')
    if (ticket.get('set_manifest_sha') != digest or type(use) is not int or type(maximum) is not int
            or not 1 <= use <= maximum or not set(systems) <= set(ticket.get('allowed_systems', []))):
        raise ValueError('Invalid ticket authorization')
    datetime.fromisoformat(ticket['created_time'])
    lock = set_dir / '.tickets.lock'
    fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    try:
        ledger = set_dir / 'tickets.jsonl'
        history = [json.loads(line) for line in ledger.read_text(encoding='utf-8').splitlines()] if ledger.exists() else []
        uses = [r['use_number'] for r in history if r['set_manifest_sha'] == digest]
        if use != (max(uses, default=0) + 1) or use > maximum:
            raise ValueError('Ticket use already consumed or out of sequence')
        with ledger.open('a', encoding='utf-8') as stream:
            stream.write(json.dumps({'set_manifest_sha': digest, 'use_number': use, 'max_uses': maximum,
                                     'ticket_sha': sha256(ticket_path), 'system_count': len(systems),
                                     'created_time': datetime.now(timezone.utc).isoformat()}) + '\n')
            stream.flush()
            os.fsync(stream.fileno())
    finally:
        os.close(fd)
        lock.unlink()
