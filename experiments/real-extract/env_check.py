"""Safe dependency inventory for the operator's isolated WSL virtualenv."""
from importlib.util import find_spec

print("venv=python-available")
for package in ("pdfplumber", "pypdfium2", "wordfreq"):
    print(f"{package}={'present' if find_spec(package) is not None else 'missing'}")
