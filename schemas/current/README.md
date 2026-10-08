# Current contracts

`src/finlab/contracts.py` is the current contract source. Schema files are generated
from those models by the user-operated `finlab schema` command rather than copied
from the historical CAD-only schema or manually maintained in parallel.

```sh
.venv/bin/finlab schema statement
.venv/bin/finlab schema evidence
.venv/bin/finlab schema permission
.venv/bin/finlab schema review
.venv/bin/finlab schema splits
```

These commands were authored but not executed during the build. Schema validity
establishes structure only. Correct printed values, valid evidence, review,
permissions and split isolation require their separate runtime/domain gates.

Money and normalized dates are serialized as strings. Unresolved status is
explicit. Evidence uses actual immutable artifact hashes and page-local IDs.
Parser drafts, fixture references and human-reviewed records remain distinct.
