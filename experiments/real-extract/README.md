# Local real-statement intake trial

These scripts process statements locally and never print extracted text. Run
them only in the approved isolated private runtime, not in the restricted
coding session. Source PDFs and CSVs remain untouched. Outputs belong only in
`/mnt/f/projects/finance-models-data/private/real-v1/`.

The WSL environment is `/home/humza/statement-trial/.venv`. It has
`pdfplumber`, `pypdfium2`, and `wordfreq` installed. Invoke Python with `-I`:

```sh
PY=/home/humza/statement-trial/.venv/bin/python
CODE=/mnt/f/projects/finance-models-lab/experiments/real-extract
DATA=/mnt/f/projects/finance-models-data/private/real-v1
SOURCE=/mnt/c/Users/humza/Documents/Statements

"$PY" -I "$CODE/intake.py" --source "$SOURCE" --output "$DATA"
"$PY" -I "$CODE/skeleton.py" --manifest "$DATA/manifest.jsonl" \
  --raw-root "$DATA/raw" --output "$DATA/skeletons"
"$PY" -I "$CODE/self_check.py" --root "$DATA/skeletons"
```

The scripts emit summary rows only. `self_check.py` reads only the generated
skeleton tree. The vocabulary allowlist uses the top 30,000 English and French
entries from `wordfreq`; repeated tokens in the upper page-one region are
conservatively masked as possible identity/address text. No synthetic or real
PDF run has been performed from this coding session.
