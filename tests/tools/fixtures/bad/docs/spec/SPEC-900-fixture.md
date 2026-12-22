<!-- Synthetic fixture for tools.spec_check. Not a real spec. -->
# SPEC-900 Fixture with one REQ that no AC names

- **REQ-900-01** `[M0 · S-M0-99]` Has an AC.
- **REQ-900-02** `[M0 · S-M0-99]` Has no AC, so SC-01 must report it.
- **REQ-900-03** `[withdrawn]` Withdrawn and exempt.
- **REQ-900-04** `[M0 · S-M0-99]` Named by an AC together with another REQ.

```
- **REQ-900-09** `[M0 · S-M0-99]` Inside a code fence, so it is ignored.
```

- **AC-900-01** `[REQ-900-01]` `tests/x.py::test_req_900_01_a`
- **AC-900-04** `[REQ-900-04, REQ-900-01]` `tests/x.py::test_req_900_04_a`
