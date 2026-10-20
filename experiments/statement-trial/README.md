# Statement layout trial

An experiment to see how closely a local pipeline can reproduce the *look and
structure* of real statements using only fictional data. It is not training data:
the reference layouts come from public samples whose reuse terms are unknown, so
these templates and outputs stay local and unpublished.

| Step | File |
| --- | --- |
| Seeded fictional truth (Decimal, reconciles, `verify`) | `gen.py` |
| Jinja + WeasyPrint render; fetcher allowlists local templates/fonts only | `render.py`, `templates/` |
| Layout/typography/palette/label/format scoring and truth recovery | `features.py`, `compare.py` |
| Orchestration and report | `run.py` |

Profiles: `rbc-chequing`, `rbc-visa`, `amex-ca-fr`, `chase-card`. Each one copies
the reference page's geometry, column order, wording and number/date formats, but
uses fictional branding (Northern Crown Bank, Boréal Express, Meridian), invented
people, invented merchants, and a small "synthetic specimen" footer.
`generic.html.j2` is the baseline that the scores are compared against.

Environment: a separate venv at `~/statement-trial/.venv` in Ubuntu (WeasyPrint 66,
pdfplumber, pypdfium2, scikit-image). The fonts are open-licence Debian font
packages extracted to `~/statement-trial/fonts`. It never uses `/opt/finlab-r1`.

```bash
cd ~/statement-trial
.venv/bin/python -I /mnt/f/projects/finance-models-lab/experiments/statement-trial/run.py \
  /mnt/f/projects/finance-models-data/work/synthetic-trial/out \
  /mnt/f/projects/finance-models-data/public-samples --compare
```

Output goes to `F:\projects\finance-models-data\work\synthetic-trial\out`. That
folder holds the PDFs, `*.truth.json`, the overlays and `report.html`.

The score is a weighted mix of structure and appearance metrics. Pixel identity is
not the goal, because the numbers differ by design. "Truth recovery" checks that
every non-zero truth amount appears, in its printed form, in the PDF's text layer.
It is a consistency check between the labels and the rendering, not an extraction
benchmark.
