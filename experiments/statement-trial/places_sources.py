"""Public place-reference acquisition; never reads any private data root."""
from __future__ import annotations
import hashlib
import fcntl
import importlib.metadata as md
import json
import re
import subprocess
import time
import urllib.request
from pathlib import Path

ROOT = Path('/mnt/f/projects/finance-models-data/reference/places')
HERE = Path(__file__).resolve().parent
WORK = Path('/mnt/f/projects/finance-models-places-work')
UA = 'FinanceModelsLab-places/1.0 (public reference research)'

def source_version() -> str:
    """Treat remote release identifiers as data, never filesystem paths or SQL."""
    value=json.loads((ROOT/'raw/documentation/2026-10-27/overture-catalog.json').read_text())['latest']
    if not isinstance(value,str) or not re.fullmatch(r'20\d{2}-\d{2}-\d{2}\.\d{1,3}',value):
        raise ValueError('unexpected public source release identifier')
    return value

def sha(path: Path) -> str:
    # Native Windows reads avoid the measured DrvFS throughput bottleneck for
    # large public artifacts. Argument-list invocation + single-quoted literal
    # escaping keeps filenames as data, including quotes/backticks/dollar signs.
    value=str(path.resolve())
    if value.startswith('/mnt/f/') and path.stat().st_size>=128*1024**2:
        ledger=ROOT/'reports/checksums.json';ledger.parent.mkdir(parents=True,exist_ok=True)
        with (ledger.parent/'checksums.lock').open('a+') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            stat=path.stat();identity=[stat.st_size,stat.st_mtime_ns,stat.st_ctime_ns,stat.st_ino,stat.st_dev]
            cache=json.loads(ledger.read_text()) if ledger.exists() else {}
            record=cache.get(value,{})
            if record.get('identity')==identity and re.fullmatch('[0-9a-f]{64}',record.get('sha256','')):
                return record['sha256']
            windows=('F:/'+value[len('/mnt/f/'):]).replace("'","''")
            command=f"$ErrorActionPreference='Stop'; (Get-FileHash -LiteralPath '{windows}' -Algorithm SHA256).Hash.ToLowerInvariant()"
            result=subprocess.run(['/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe',
              '-NoProfile','-NonInteractive','-WindowStyle','Hidden','-Command',command],
              capture_output=True,text=True)
            if result.returncode:raise RuntimeError('Windows SHA-256 failed: '+result.stderr.strip())
            digest=result.stdout.strip().splitlines()[-1].strip()
            if not re.fullmatch('[0-9a-f]{64}',digest):raise ValueError('invalid native SHA-256 output')
            after=path.stat()
            if identity!=[after.st_size,after.st_mtime_ns,after.st_ctime_ns,after.st_ino,after.st_dev]:
                raise ValueError('artifact changed while hashing')
            cache[value]={'identity':identity,'sha256':digest,
              'method':'full Windows Get-FileHash once; reuse only while file identity/stat unchanged; assumes no adversarial metadata-preserving mutation'}
            write(ledger,cache)
            return digest
    h = hashlib.sha256()
    with path.open('rb') as f:
        while block := f.read(8 * 1024**2):
            h.update(block)
    return h.hexdigest()

def write(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

def fetch(url: str, path: Path, cap: int = 30_000_000) -> bytes:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        return path.read_bytes()
    started = time.monotonic()
    part = path.with_suffix(path.suffix + '.part')
    try:
        req = urllib.request.Request(url, headers={'User-Agent': UA})
        with urllib.request.urlopen(req, timeout=60) as response, part.open('wb') as out:
            size = 0
            while chunk := response.read(1024**2):
                size += len(chunk)
                if size > cap or time.monotonic() - started > 300:
                    raise ValueError('public response resource bound')
                out.write(chunk)
        part.replace(path)
    finally:
        part.unlink(missing_ok=True)
    return path.read_bytes()

def main() -> None:
    ROOT.mkdir(parents=True, exist_ok=True)
    write(ROOT / 'reports/packages_before.json', {d.metadata['Name']: d.version for d in md.distributions()})
    urls = {
        'fsq-access.html': 'https://docs.foursquare.com/data-products/docs/access-fsq-os-places',
        'overture-attribution.html': 'https://docs.overturemaps.org/attribution/',
        'overture-place.html': 'https://docs.overturemaps.org/schema/reference/places/place/',
        'overture-catalog.json': 'https://stac.overturemaps.org/catalog.json',
        'overture-s3.xml': 'https://overturemaps-us-west-2.s3.us-west-2.amazonaws.com/?list-type=2&prefix=release/&delimiter=/',
        'visa.pdf': 'https://usa.visa.com/content/dam/VCOM/download/merchants/visa-merchant-data-standards-manual.pdf',
        'mastercard.pdf': 'https://www.mastercard.com/content/dam/public/mastercardcom/na/global-site/documents/quick-reference-booklet-merchant.pdf',
        'irs-mcc.pdf': 'https://www.irs.gov/pub/irs-drop/rp-04-43.pdf',
        'cra-t2125.html': 'https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/sole-proprietorships-partnerships/report-business-income-expenses/completing-form-t2125/expenses-section-form-t2125.html',
        'cra-t776.html': 'https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/rental-income/completing-form-t776-statement-real-estate-rentals/rental-expenses-you-deduct.html',
    }
    report = []
    for name, url in urls.items():
        path = ROOT / 'raw/documentation/2026-10-27' / name
        try:
            data = fetch(url, path)
            report.append({'url': url, 'path': str(path), 'sha256': sha(path), 'bytes': len(data)})
            print(name, len(data), data[:160] if name.endswith(('.xml', '.json')) else '', flush=True)
        except (OSError, ValueError) as exc:
            report.append({'url': url, 'error': str(exc)})
            print(name, 'ERROR', exc, flush=True)
    write(ROOT / 'reports/documentation.json', report)
    for package in ('duckdb', 'pyarrow', 'rapidfuzz', 'PyYAML', 'pypdf'):
        try:
            print(package, md.version(package), flush=True)
        except md.PackageNotFoundError:
            print(package, 'MISSING', flush=True)

if __name__ == '__main__':
    main()
