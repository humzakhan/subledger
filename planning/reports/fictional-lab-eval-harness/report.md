# Work evaluation (aggregates only)

```json
{
  "taxonomy_unmapped_classes": [
    "agricultural_service",
    "animal_or_pet_service",
    "b2b_energy_and_utility_service",
    "b2b_industrial_and_machine_service",
    "b2b_science_and_technology_service",
    "b2b_transportation_and_storage_service",
    "bank_or_credit_union",
    "beach",
    "bridge",
    "buddhist_place_of_worship",
    "building",
    "building_or_construction_service",
    "built_feature",
    "canal",
    "canyon",
    "card_payment",
    "cash_deposit",
    "castle",
    "cemetery",
    "chargeback",
    "christian_place_of_worship",
    "civic_center",
    "civic_organization",
    "community_and_government",
    "community_center",
    "courthouse",
    "cultural_and_historic",
    "cultural_center",
    "dam",
    "dock",
    "dog_park",
    "embassy",
    "environmental_or_ecological_service",
    "event_or_party_service",
    "family_service",
    "farm",
    "financial_service",
    "fire_station",
    "fitness_studio",
    "food_bank",
    "forest",
    "fort",
    "garden",
    "geographic_entities",
    "golf_course",
    "government_department",
    "government_office",
    "gym",
    "hill",
    "hindu_place_of_worship",
    "historic_site",
    "home_service",
    "hot_springs",
    "industrial_facility_or_service",
    "insurance",
    "interbank_transfer",
    "international_remittance",
    "investment_transfer",
    "island",
    "jail_or_prison",
    "jewish_place_of_worship",
    "labor_union",
    "lake",
    "land_feature",
    "laundry_service",
    "lighthouse",
    "loan_principal",
    "manufacturer",
    "marina",
    "media_service",
    "memorial_site",
    "merchant_refund",
    "military_base",
    "military_office",
    "military_site",
    "monument",
    "mortgage_principal",
    "mountain",
    "muslim_place_of_worship",
    "national_park",
    "nature_reserve",
    "ocean",
    "park",
    "person_to_person_transfer",
    "pier",
    "place_of_worship",
    "playground",
    "police_station",
    "political_organization",
    "printing_service",
    "public_facility",
    "public_fountain",
    "public_pathway",
    "public_plaza",
    "public_restroom",
    "public_safety_service",
    "radio_station",
    "recreational_equipment_rental",
    "recreational_trail_or_path",
    "religious_landmark",
    "religious_organization",
    "religious_retreat_or_center",
    "rental_service",
    "river",
    "scenic_viewpoint",
    "sea",
    "security_service",
    "shipping_or_delivery_service",
    "skate_park",
    "skating_rink",
    "social_or_community_service",
    "sport_court",
    "sport_field",
    "sport_league",
    "sport_or_fitness_facility",
    "sport_or_recreation_club",
    "sport_team",
    "sports_and_recreation",
    "sports_complex",
    "storage_facility",
    "supplier_or_distributor",
    "swimming_pool",
    "technical_service",
    "television_station",
    "utility_energy_infrastructure",
    "valley",
    "water_feature",
    "waterfall",
    "wholesaler",
    "youth_organization"
  ],
  "schema": "lab-evaluate-v1",
  "component": "categorizer",
  "split": "work",
  "seed": 20261028,
  "bootstrap_iterations": 2000,
  "bootstrap_unit": "statement_or_pair_connected_statements",
  "input_sha256": {
    "ledger_receipt": "45131d7ea39219723c3138c3b1b76c98c0fac252ce0608f0d6b1e3be266a5917",
    "ledger_0": "92072c269d1b48164d003fcf60f08f12c8a65186f8f580a83cf8e22836c32d57",
    "ledger_1": "6866f0a8671433b558a4c71fd98fe43a09dbe7543f332c40798966fdab8ba233",
    "ledger_2": "7d2ab56061af0af240c230bbc85de4f65e6e99d0742baafa3c1e0575febc676e",
    "ledger_3": "395014ecf7ab4f3cdf2efeb17e79a73145f5fb941fc4216f5bf03f31561777a7",
    "predictions": "6ac5f3dcc00e00fc6f728b482e26328195400e4903616a6aea4e54173be51655",
    "category_suggestions": "924e5a5a6625b899563fd8291f60de5368e1a2645ad3cad9e610cd22b3cccf70",
    "review": "20bd0bf13f52199cd2db8f92daec877cabb2d4726c1a9946c6f13d8ffbd98c32"
  },
  "code_version": "b36f995a8c8a4a55d520f68fdf74b93dc7089473",
  "code_sha256": {
    "__init__.py": "23a65125e6aaf34b117ba68b973ad0cb2af30265a6bef85b628cd3d5bd80c989",
    "__main__.py": "4d73e44adb65d6feb076ae5670fd9bc2e86e18194b856446079f0a94423af891",
    "adapters.py": "935ba7da2b23f7c7f143f4783897e6081c21dd58000d3853d58e24a56f09c904",
    "io.py": "e4ef43691390db2e6189491536b8d499ad37b49e7dfd9372b72fc3045e979828",
    "metrics.py": "c044661f427c25a29145b2e0084602bc90950a223fd17c0823f62054b129f08b",
    "places.py": "c12047b9ad3528e257930582b0bb376302b101845fe6ee0df82a4ff3beb32a41",
    "runner.py": "2a44eef8401f4dace3496f76dab2e6615bd4f98ab4762375f9031307670ef0a6",
    "taxonomy.py": "902be84d64e02f353ef5711708ec22b86f8a68aec80ebaf037bba53d4e0c9884",
    "score.py": "d5b7cc509bfd5459862c9b9e3ca04779b46761da606f68a9fdee171f7cd328c3",
    "paths.py": "63dbae720e8bd15512e4d9cd4693260356d2ef47b70f1085eb3691ab5baff928",
    "categorize.py": "077884a0156ed28ccf9f231b42d04b15122817f65b0c7341a96ded7c7e5422ff",
    "ledger_common.py": "9c8a74a00363a922b09bb640cc5102964d7e5b60ebd58419236a0ebcdadf2f95",
    "apply_review.py": "5e9f01c4fb898e434755efa5076d5d0b3d49e4a8a558bba20c7057dbe16e925f",
    "eval_protocol.py": "b20483d657ac7165ba40ba215320683277c5de3391d15f961871ed89ef3a6310"
  },
  "notes": [],
  "results": {
    "metrics": {
      "accuracy": {
        "value": 1.0,
        "ci95": [
          1.0,
          1.0
        ],
        "n": 18,
        "groups": 6,
        "iterations": 2000,
        "seed": 20261028,
        "undefined_replicates": 0
      },
      "precision": {
        "value": 1.0,
        "ci95": [
          1.0,
          1.0
        ],
        "n": 18,
        "groups": 6,
        "iterations": 2000,
        "seed": 20261028,
        "undefined_replicates": 0
      },
      "coverage": {
        "value": 1.0,
        "ci95": [
          1.0,
          1.0
        ],
        "n": 18,
        "groups": 6,
        "iterations": 2000,
        "seed": 20261028,
        "undefined_replicates": 0
      },
      "macro_f1": {
        "value": 1.0,
        "ci95": [
          1.0,
          1.0
        ],
        "n": 18,
        "groups": 6,
        "iterations": 2000,
        "seed": 20261028,
        "undefined_replicates": 0
      },
      "brier": {
        "value": 0.009999999999999995,
        "ci95": [
          0.009999999999999993,
          0.009999999999999997
        ],
        "n": 18,
        "groups": 6,
        "iterations": 2000,
        "seed": 20261028,
        "undefined_replicates": 0
      },
      "coverage_at_95": {
        "value": 1.0,
        "ci95": [
          1.0,
          1.0
        ],
        "n": 18,
        "groups": 6,
        "iterations": 2000,
        "seed": 20261028,
        "undefined_replicates": 0
      }
    },
    "rows": 18,
    "groups": 6,
    "baseline": {
      "accuracy": {
        "value": 0.6666666666666666,
        "ci95": [
          0.4166666666666667,
          1.0
        ],
        "n": 18,
        "groups": 6,
        "iterations": 2000,
        "seed": 20261028,
        "undefined_replicates": 0
      },
      "precision": {
        "value": 1.0,
        "ci95": [
          1.0,
          1.0
        ],
        "n": 18,
        "groups": 6,
        "iterations": 2000,
        "seed": 20261028,
        "undefined_replicates": 0
      },
      "coverage": {
        "value": 0.6666666666666666,
        "ci95": [
          0.4166666666666667,
          1.0
        ],
        "n": 18,
        "groups": 6,
        "iterations": 2000,
        "seed": 20261028,
        "undefined_replicates": 0
      },
      "macro_f1": {
        "value": 0.725,
        "ci95": [
          0.5,
          1.0
        ],
        "n": 18,
        "groups": 6,
        "iterations": 2000,
        "seed": 20261028,
        "undefined_replicates": 0
      },
      "brier": {
        "value": 0.0,
        "ci95": [
          0.0,
          0.0
        ],
        "n": 18,
        "groups": 6,
        "iterations": 2000,
        "seed": 20261028,
        "undefined_replicates": 0
      },
      "coverage_at_95": {
        "value": 0.6666666666666666,
        "ci95": [
          0.4166666666666667,
          1.0
        ],
        "n": 18,
        "groups": 6,
        "iterations": 2000,
        "seed": 20261028,
        "undefined_replicates": 0
      }
    },
    "candidate_minus_baseline": {
      "accuracy": {
        "value": 0.33333333333333337,
        "ci95": [
          0.0,
          0.5833333333333333
        ],
        "n": 18,
        "groups": 6,
        "iterations": 2000,
        "seed": 20261028,
        "undefined_replicates": 0
      },
      "precision": {
        "value": 0.0,
        "ci95": [
          0.0,
          0.0
        ],
        "n": 18,
        "groups": 6,
        "iterations": 2000,
        "seed": 20261028,
        "undefined_replicates": 0
      },
      "coverage": {
        "value": 0.33333333333333337,
        "ci95": [
          0.0,
          0.5833333333333333
        ],
        "n": 18,
        "groups": 6,
        "iterations": 2000,
        "seed": 20261028,
        "undefined_replicates": 0
      },
      "macro_f1": {
        "value": 0.275,
        "ci95": [
          0.0,
          0.52
        ],
        "n": 18,
        "groups": 6,
        "iterations": 2000,
        "seed": 20261028,
        "undefined_replicates": 0
      },
      "brier": {
        "value": 0.009999999999999995,
        "ci95": [
          0.009999999999999993,
          0.009999999999999997
        ],
        "n": 18,
        "groups": 6,
        "iterations": 2000,
        "seed": 20261028,
        "undefined_replicates": 0
      },
      "coverage_at_95": {
        "value": 0.33333333333333337,
        "ci95": [
          0.0,
          0.5833333333333333
        ],
        "n": 18,
        "groups": 6,
        "iterations": 2000,
        "seed": 20261028,
        "undefined_replicates": 0
      }
    },
    "precision_coverage": [
      {
        "threshold": 0.9,
        "precision": {
          "value": 1.0,
          "ci95": [
            1.0,
            1.0
          ],
          "n": 18,
          "groups": 6,
          "iterations": 2000,
          "seed": 20261028,
          "undefined_replicates": 0
        },
        "coverage": {
          "value": 1.0,
          "ci95": [
            1.0,
            1.0
          ],
          "n": 18,
          "groups": 6,
          "iterations": 2000,
          "seed": 20261028,
          "undefined_replicates": 0
        }
      }
    ],
    "error_shapes": [],
    "suppressed_error_rows": 0,
    "unmapped_predictions": 0,
    "slices": {
      "account_credit-card": {
        "rows": 13,
        "groups": 5,
        "status": "insufficient",
        "metrics": null
      },
      "account_chequing": {
        "rows": 5,
        "groups": 1,
        "status": "insufficient",
        "metrics": null
      },
      "account_savings": {
        "rows": 0,
        "groups": 0,
        "status": "insufficient",
        "metrics": null
      },
      "seen_merchant": {
        "rows": 5,
        "groups": 4,
        "status": "insufficient",
        "metrics": null
      },
      "unseen_merchant": {
        "rows": 13,
        "groups": 4,
        "status": "insufficient",
        "metrics": null
      },
      "FR": {
        "rows": 0,
        "groups": 0,
        "status": "insufficient",
        "metrics": null
      },
      "refund": {
        "rows": 2,
        "groups": 2,
        "status": "insufficient",
        "metrics": null
      },
      "FX": {
        "rows": 0,
        "groups": 0,
        "status": "insufficient",
        "metrics": null
      },
      "transfer": {
        "rows": 7,
        "groups": 4,
        "status": "insufficient",
        "metrics": null
      },
      "fee_interest": {
        "rows": 1,
        "groups": 1,
        "status": "insufficient",
        "metrics": null
      },
      "truncated": {
        "rows": 0,
        "groups": 0,
        "status": "insufficient",
        "metrics": null
      }
    }
  }
}
```
