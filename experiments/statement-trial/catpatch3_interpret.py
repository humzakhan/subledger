"""Aggregate-only interpretation for the final report; no model or error-row access."""
from pathlib import Path
from catpatch3_setup import HERE
interpretation='''
- F1: lookup is still perfect (113/113), but covers only 37.67% of brand rows.
  Among the 187 misses, only 41 of 95 answered predictions are correct. Expanded
  public metadata gives a small hit-rate gain, not enough to offset fallback errors.
- F2: pre-abstention accuracy is only .54, so threshold changes alone cannot reach
  .75 answered-correct accuracy. The .60 coverage further reduces accuracy to .40;
  covered precision .666667 also misses .85. Synthetic VAL cues (.889554 raw) did
  not establish transfer to the historically viewed probe's cue distribution.
- F3: raw .480967 is worse than catpatch2's .551440 and below .60; precision
  .643158 at .488683 coverage fails the alternative .90/.50 gate. This frozen small
  encoder plus the selected logistic head did not demonstrate unseen-brand knowledge.
  VAL's source-frequency brand rows and this uniform-by-heldout-brand supplemental
  set have different weighting; aggregate VAL gains did not transfer. This is a
  distribution-based inference, not an explanation derived from final error rows.
- F4: raw accuracy improved .297900 -> .402800, but covered precision .606623 and
  coverage .453000 still miss .85/.60. Macro-F1 .374026 is reported. Public brand
  lookup/semantic features did not solve external synthetic format/taxonomy transfer.
- F5: opaque abstention .764160 passes .60, but overall covered precision .928187
  misses .96 and nonmerchant answered-correct accuracy .967039 misses .97 (raw
  .984750). The required VAL selection constraint was .92, so it did not enforce
  the separate .96 synthetic-test target. No threshold was changed after scoring.
- F7: raw gains are +7.61pp on the fixed old-miss cohort, +2.41pp on new misses,
  -7.05pp on F3 and +10.49pp on F4; only F4 meets +10pp. Synthetic nonmerchant,
  cued and opaque raw accuracies also regress. The all-tier improvement claim fails.
'''
for path in (Path('/mnt/f/projects/fml-catpatch3-main/planning/plans/2026-10-27-categorizer-patch-3.md'),HERE/'CATPATCH3_NOTES.md'):
    text=path.read_text();start=text.index('\n- F1 failed its original gate.');end=text.index('\n## 11.',start)
    path.write_text(text[:start]+'\n'+interpretation+'\n'+text[end:],encoding='utf-8')
print('Aggregate miss explanations added; no scoring/tuning performed.',flush=True)
