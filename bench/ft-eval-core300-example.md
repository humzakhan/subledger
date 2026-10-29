| Metric | Base | Candidate | Delta [paired clustered 95% CI] | Target | Status |
| --- | --- | --- | --- | --- | --- |
| must all | 0.4899422677616324 | 0.746519434601999 | +0.256577 [+0.204257, +0.314393] | >=0.86 | FAIL |
| stretch all | 0.4899422677616324 | 0.746519434601999 | +0.256577 [+0.204257, +0.314393] | >=0.87 | FAIL |
| row_recall all | 0.6788591359135914 | 0.87759900990099 | +0.198740 [+0.107081, +0.289234] | >=0.98 | FAIL |
| row_recall test | 0.7194444444444444 | 0.9138888888888889 | +0.194444 [+0.052632, +0.333333] | >=0.98 | FAIL |
| row_recall test_unseen_layout | 0.6563811188811188 | 0.8575 | +0.201119 [+0.096392, +0.323077] | >=0.98 | FAIL |
| row_precision all | 0.6770589558955895 | 0.8726485148514852 | +0.195590 [+0.108895, +0.287441] | >=0.98 | FAIL |
| row_precision test | 0.7143939393939394 | 0.9027777777777778 | +0.188384 [+0.057416, +0.314956] | >=0.98 | FAIL |
| row_precision test_unseen_layout | 0.6563811188811188 | 0.8559615384615384 | +0.199580 [+0.096334, +0.320758] | >=0.98 | FAIL |
| hallucination_rate all | None | 0.00016062250142775557 | unresolved | <=0.001 | FAIL |
| hallucination_rate test | None | 0.0002774694783573807 | unresolved | <=0.001 | FAIL |
| hallucination_rate test_unseen_layout | None | 9.806805923310777e-05 | unresolved | <=0.001 | FAIL |
| strict JSON all | 0.9533333333333334 | 0.9866666666666667 | +0.033333 [+0.006734, +0.060403] | >=0.99 | FAIL |
| strict JSON test | 0.9215686274509803 | 0.9901960784313726 | +0.068627 [+0.018868, +0.133333] | >=0.99 | PASS |
| strict JSON test_unseen_layout | 0.9696969696969697 | 0.9848484848484849 | +0.015152 [-0.015152, +0.041451] | >=0.99 | FAIL |
| layout gap | | 0.05284581637934871 | | <=0.03 | FAIL |

Coverage 300/300; errors=0: PASS. Final Tier A requires all three cohorts and operator provenance/contamination review.
Inputs: base score SHA256=d98d9d2ff86b038345da9bb68261e82b8dd9abec583cece1cbda327ac300d784; candidate score SHA256=d98d9d2ff86b038345da9bb68261e82b8dd9abec583cece1cbda327ac300d784; seed=20261028; draws=400.
