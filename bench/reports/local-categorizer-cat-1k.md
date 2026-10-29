# Local v4.5 categorizer: exact cat-1k

| Slice | n | L3 | 95% clustered CI | L3 macro-F1 |
|---|---:|---:|---|---:|
| all | 1000 | 0.7020 | 0.6511–0.7581 | 0.6233 |
| not_in_db_control | 250 | 0.8800 | 0.8216–0.9354 | 0.7496 |
| test_fr_qc | 250 | 0.7480 | 0.6423–0.8522 | 0.6725 |
| test_unseen_chain | 250 | 0.4480 | 0.3068–0.6113 | 0.2913 |
| test_unseen_city | 250 | 0.7320 | 0.6733–0.7880 | 0.6627 |

Target >=0.79: BELOW TARGET. Coverage 100%; abstention 0%.
Inference 0.107s; 9370.0 rows/s (warm imports, vectorization + prediction).
Artifact: `F:\projects\finance-models-data\models\local-categorizer-v45-20261029\categorizer.joblib`; SHA256 `b6212352e074e28a444a3ba885c61ff51f51adf307b0edd33fa3d2cc22295804`.

Full provenance, leakage counts, dependencies, timing, estimated energy and top confusions are in the adjacent JSON.
One fixed fit; no holdout tuning. READY supersedes stale CATV45_NOTES: review 1.3% WRONG, 9.3% MINOR, accepted under disclosed relaxed 10% minor bar. No production or real-bank accuracy claim.
