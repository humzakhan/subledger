# S0c provisional frozen E-dev

Built 2026-11-16; public Delaware only. No DC rows read. No training data built.

Canonical distribution counts unique sampled base rows, excluding twins and k4 copies. U drops cover the full Delaware parsed input. Native distractors and global frequencies cover all Delaware native labels, including unmappable rows; episode gold is mapped only. Context uses only earlier dev-vendor rows, preserving train exclusion.

```json
{
  "seed": 20261116,
  "rows_dropped_U": 103970,
  "dev_rows_without_existing_ledger": 104,
  "reserved_agencies": {
    "select": 47,
    "calib": 47
  },
  "reserved_vendor_keys": 11293,
  "sets": {
    "select": {
      "sampled_rows": 5548,
      "episodes": 14339,
      "counts": {
        "canonical/k0": 5548,
        "native/k0": 5548,
        "renamed/k0": 1500,
        "canonical/k4": 1743
      },
      "ledgers": 114,
      "agencies": 39,
      "eligible_rows": 14121,
      "canonical_gold_distribution": {
        "Income": 0,
        "Internal transfer": 0,
        "Credit card payment": 0,
        "Groceries": 191,
        "Dining & coffee": 1006,
        "Transportation": 329,
        "Fuel": 43,
        "Shopping & retail": 1941,
        "Housing": 0,
        "Utilities & telecom": 593,
        "Subscriptions & software": 141,
        "Entertainment": 108,
        "Travel": 829,
        "Health & pharmacy": 127,
        "Personal care": 6,
        "Education": 97,
        "Insurance": 31,
        "Fees & interest": 0,
        "Government & taxes": 2,
        "Gifts & donations": 0,
        "Professional services": 104,
        "Cash & ATM": 0,
        "Other": 0
      },
      "manifest_sha256": "bb01874779a6ba4678358af710f94ae31122c0a4382051274e0484e6389eca88",
      "verified": true
    },
    "calib": {
      "sampled_rows": 4978,
      "episodes": 12978,
      "counts": {
        "canonical/k0": 4978,
        "native/k0": 4978,
        "renamed/k0": 1500,
        "canonical/k4": 1522
      },
      "ledgers": 122,
      "agencies": 44,
      "eligible_rows": 19061,
      "canonical_gold_distribution": {
        "Income": 0,
        "Internal transfer": 0,
        "Credit card payment": 0,
        "Groceries": 40,
        "Dining & coffee": 905,
        "Transportation": 179,
        "Fuel": 44,
        "Shopping & retail": 1635,
        "Housing": 0,
        "Utilities & telecom": 813,
        "Subscriptions & software": 206,
        "Entertainment": 71,
        "Travel": 807,
        "Health & pharmacy": 112,
        "Personal care": 3,
        "Education": 86,
        "Insurance": 29,
        "Fees & interest": 0,
        "Government & taxes": 1,
        "Gifts & donations": 4,
        "Professional services": 43,
        "Cash & ATM": 0,
        "Other": 0
      },
      "manifest_sha256": "1bcd8f3ca2fdb4a17d3fd18cc22dba611e5ef9121d25d4dbe2e71cf7a0ac41d3",
      "verified": true
    }
  }
}
```

Open questions: replace provisional two-token vendor keys with NSI identity before release? Agency grouping and government-card labels make this a proxy, with sparse or absent household classes. No model scores or mapping audit were performed.

## Ten public canonical episodes

```json
[
  {
    "episode_id": "edev-v0-select-14c716b4124abcfcc5d8e5c4-canonical-k0",
    "ledger_id": "PA00663",
    "source": "A",
    "jurisdiction": "Delaware",
    "taxonomy_id": "guide23-v1",
    "taxonomy_kind": "canonical",
    "k": 0,
    "rename_of": null,
    "vendor_key": "HILTON HOTELS",
    "unseen_vendor": true,
    "candidates": [
      {
        "cat_id": "Income",
        "label": "Income",
        "description": "payroll, earned interest, documented rewards and incoming earnings."
      },
      {
        "cat_id": "Internal transfer",
        "label": "Internal transfer",
        "description": "movement between owned accounts; ownership must be evidenced."
      },
      {
        "cat_id": "Credit card payment",
        "label": "Credit card payment",
        "description": "settlement of a card balance, not merchant bill purchases."
      },
      {
        "cat_id": "Groceries",
        "label": "Groceries",
        "description": "food and household grocery merchants with clear grocery evidence."
      },
      {
        "cat_id": "Dining & coffee",
        "label": "Dining & coffee",
        "description": "restaurants, cafes and prepared food delivery. Bars, pubs, nightclubs and lounges are Entertainment, even when they serve food."
      },
      {
        "cat_id": "Transportation",
        "label": "Transportation",
        "description": "passenger transport, parking and transit."
      },
      {
        "cat_id": "Fuel",
        "label": "Fuel",
        "description": "vehicle fuel purchases."
      },
      {
        "cat_id": "Shopping & retail",
        "label": "Shopping & retail",
        "description": "identified merchandise purchases."
      },
      {
        "cat_id": "Housing",
        "label": "Housing",
        "description": "rent, mortgage and housing costs."
      },
      {
        "cat_id": "Utilities & telecom",
        "label": "Utilities & telecom",
        "description": "energy, water, internet and phone bills."
      },
      {
        "cat_id": "Subscriptions & software",
        "label": "Subscriptions & software",
        "description": "software licenses and identified recurring digital services."
      },
      {
        "cat_id": "Entertainment",
        "label": "Entertainment",
        "description": "leisure events, games, entertainment services, bars, pubs and nightclubs."
      },
      {
        "cat_id": "Travel",
        "label": "Travel",
        "description": "accommodation, airfare and documented travel services."
      },
      {
        "cat_id": "Health & pharmacy",
        "label": "Health & pharmacy",
        "description": "medical, dental and pharmacy purchases."
      },
      {
        "cat_id": "Personal care",
        "label": "Personal care",
        "description": "grooming and personal care services."
      },
      {
        "cat_id": "Education",
        "label": "Education",
        "description": "tuition, courses and education services."
      },
      {
        "cat_id": "Insurance",
        "label": "Insurance",
        "description": "insurance premiums."
      },
      {
        "cat_id": "Fees & interest",
        "label": "Fees & interest",
        "description": "account/service fees and charged interest."
      },
      {
        "cat_id": "Government & taxes",
        "label": "Government & taxes",
        "description": "taxes and government charges."
      },
      {
        "cat_id": "Gifts & donations",
        "label": "Gifts & donations",
        "description": "evidenced gifts and charitable contributions."
      },
      {
        "cat_id": "Professional services",
        "label": "Professional services",
        "description": "identified professional service fees."
      },
      {
        "cat_id": "Cash & ATM",
        "label": "Cash & ATM",
        "description": "cash withdrawals and deposits, with direction preserved."
      },
      {
        "cat_id": "Other",
        "label": "Other",
        "description": "purpose cannot be established from available evidence."
      }
    ],
    "gold_cat_id": "Travel",
    "tags": [
      "k0",
      "delaware"
    ],
    "text": "HILTON HOTELS",
    "amount": "-624.91",
    "date": "2023-10-20",
    "native_label": "Lodging",
    "unit": "MILFORD SCHOOL DISTRICT|Milford School District",
    "src_row_hash": "14c716b4124abcfcc5d8e5c4",
    "examples": []
  },
  {
    "episode_id": "edev-v0-select-d6cdf2f50553619b2ea32db7-canonical-k0",
    "ledger_id": "PA00404",
    "source": "A",
    "jurisdiction": "Delaware",
    "taxonomy_id": "guide23-v1",
    "taxonomy_kind": "canonical",
    "k": 0,
    "rename_of": null,
    "vendor_key": "HOBBY LOBBY",
    "unseen_vendor": true,
    "candidates": [
      {
        "cat_id": "Income",
        "label": "Income",
        "description": "payroll, earned interest, documented rewards and incoming earnings."
      },
      {
        "cat_id": "Internal transfer",
        "label": "Internal transfer",
        "description": "movement between owned accounts; ownership must be evidenced."
      },
      {
        "cat_id": "Credit card payment",
        "label": "Credit card payment",
        "description": "settlement of a card balance, not merchant bill purchases."
      },
      {
        "cat_id": "Groceries",
        "label": "Groceries",
        "description": "food and household grocery merchants with clear grocery evidence."
      },
      {
        "cat_id": "Dining & coffee",
        "label": "Dining & coffee",
        "description": "restaurants, cafes and prepared food delivery. Bars, pubs, nightclubs and lounges are Entertainment, even when they serve food."
      },
      {
        "cat_id": "Transportation",
        "label": "Transportation",
        "description": "passenger transport, parking and transit."
      },
      {
        "cat_id": "Fuel",
        "label": "Fuel",
        "description": "vehicle fuel purchases."
      },
      {
        "cat_id": "Shopping & retail",
        "label": "Shopping & retail",
        "description": "identified merchandise purchases."
      },
      {
        "cat_id": "Housing",
        "label": "Housing",
        "description": "rent, mortgage and housing costs."
      },
      {
        "cat_id": "Utilities & telecom",
        "label": "Utilities & telecom",
        "description": "energy, water, internet and phone bills."
      },
      {
        "cat_id": "Subscriptions & software",
        "label": "Subscriptions & software",
        "description": "software licenses and identified recurring digital services."
      },
      {
        "cat_id": "Entertainment",
        "label": "Entertainment",
        "description": "leisure events, games, entertainment services, bars, pubs and nightclubs."
      },
      {
        "cat_id": "Travel",
        "label": "Travel",
        "description": "accommodation, airfare and documented travel services."
      },
      {
        "cat_id": "Health & pharmacy",
        "label": "Health & pharmacy",
        "description": "medical, dental and pharmacy purchases."
      },
      {
        "cat_id": "Personal care",
        "label": "Personal care",
        "description": "grooming and personal care services."
      },
      {
        "cat_id": "Education",
        "label": "Education",
        "description": "tuition, courses and education services."
      },
      {
        "cat_id": "Insurance",
        "label": "Insurance",
        "description": "insurance premiums."
      },
      {
        "cat_id": "Fees & interest",
        "label": "Fees & interest",
        "description": "account/service fees and charged interest."
      },
      {
        "cat_id": "Government & taxes",
        "label": "Government & taxes",
        "description": "taxes and government charges."
      },
      {
        "cat_id": "Gifts & donations",
        "label": "Gifts & donations",
        "description": "evidenced gifts and charitable contributions."
      },
      {
        "cat_id": "Professional services",
        "label": "Professional services",
        "description": "identified professional service fees."
      },
      {
        "cat_id": "Cash & ATM",
        "label": "Cash & ATM",
        "description": "cash withdrawals and deposits, with direction preserved."
      },
      {
        "cat_id": "Other",
        "label": "Other",
        "description": "purpose cannot be established from available evidence."
      }
    ],
    "gold_cat_id": "Shopping & retail",
    "tags": [
      "k0",
      "delaware"
    ],
    "text": "HOBBY-LOBBY #944",
    "amount": "-101.3",
    "date": "2024-12-18",
    "native_label": "Game Toy And Hobby Shops",
    "unit": "DEPT OF SAFETY AND HOMELAND|St Bureau Of Identification",
    "src_row_hash": "d6cdf2f50553619b2ea32db7",
    "examples": []
  },
  {
    "episode_id": "edev-v0-select-a21cd8446c00049f7d2d9983-canonical-k0",
    "ledger_id": "PA00709",
    "source": "A",
    "jurisdiction": "Delaware",
    "taxonomy_id": "guide23-v1",
    "taxonomy_kind": "canonical",
    "k": 0,
    "rename_of": null,
    "vendor_key": "WESTOWN MOVIES",
    "unseen_vendor": true,
    "candidates": [
      {
        "cat_id": "Income",
        "label": "Income",
        "description": "payroll, earned interest, documented rewards and incoming earnings."
      },
      {
        "cat_id": "Internal transfer",
        "label": "Internal transfer",
        "description": "movement between owned accounts; ownership must be evidenced."
      },
      {
        "cat_id": "Credit card payment",
        "label": "Credit card payment",
        "description": "settlement of a card balance, not merchant bill purchases."
      },
      {
        "cat_id": "Groceries",
        "label": "Groceries",
        "description": "food and household grocery merchants with clear grocery evidence."
      },
      {
        "cat_id": "Dining & coffee",
        "label": "Dining & coffee",
        "description": "restaurants, cafes and prepared food delivery. Bars, pubs, nightclubs and lounges are Entertainment, even when they serve food."
      },
      {
        "cat_id": "Transportation",
        "label": "Transportation",
        "description": "passenger transport, parking and transit."
      },
      {
        "cat_id": "Fuel",
        "label": "Fuel",
        "description": "vehicle fuel purchases."
      },
      {
        "cat_id": "Shopping & retail",
        "label": "Shopping & retail",
        "description": "identified merchandise purchases."
      },
      {
        "cat_id": "Housing",
        "label": "Housing",
        "description": "rent, mortgage and housing costs."
      },
      {
        "cat_id": "Utilities & telecom",
        "label": "Utilities & telecom",
        "description": "energy, water, internet and phone bills."
      },
      {
        "cat_id": "Subscriptions & software",
        "label": "Subscriptions & software",
        "description": "software licenses and identified recurring digital services."
      },
      {
        "cat_id": "Entertainment",
        "label": "Entertainment",
        "description": "leisure events, games, entertainment services, bars, pubs and nightclubs."
      },
      {
        "cat_id": "Travel",
        "label": "Travel",
        "description": "accommodation, airfare and documented travel services."
      },
      {
        "cat_id": "Health & pharmacy",
        "label": "Health & pharmacy",
        "description": "medical, dental and pharmacy purchases."
      },
      {
        "cat_id": "Personal care",
        "label": "Personal care",
        "description": "grooming and personal care services."
      },
      {
        "cat_id": "Education",
        "label": "Education",
        "description": "tuition, courses and education services."
      },
      {
        "cat_id": "Insurance",
        "label": "Insurance",
        "description": "insurance premiums."
      },
      {
        "cat_id": "Fees & interest",
        "label": "Fees & interest",
        "description": "account/service fees and charged interest."
      },
      {
        "cat_id": "Government & taxes",
        "label": "Government & taxes",
        "description": "taxes and government charges."
      },
      {
        "cat_id": "Gifts & donations",
        "label": "Gifts & donations",
        "description": "evidenced gifts and charitable contributions."
      },
      {
        "cat_id": "Professional services",
        "label": "Professional services",
        "description": "identified professional service fees."
      },
      {
        "cat_id": "Cash & ATM",
        "label": "Cash & ATM",
        "description": "cash withdrawals and deposits, with direction preserved."
      },
      {
        "cat_id": "Other",
        "label": "Other",
        "description": "purpose cannot be established from available evidence."
      }
    ],
    "gold_cat_id": "Entertainment",
    "tags": [
      "k0",
      "delaware"
    ],
    "text": "WESTOWN MOVIES",
    "amount": "-49.0",
    "date": "2025-05-25",
    "native_label": "Motion Picture Theaters",
    "unit": "SVS FR CHILDREN YOUTH FAMILIES|24 Hour Treatment",
    "src_row_hash": "a21cd8446c00049f7d2d9983",
    "examples": []
  },
  {
    "episode_id": "edev-v0-select-be71387a9ef51cf185fc84d9-canonical-k0",
    "ledger_id": "PA00044",
    "source": "A",
    "jurisdiction": "Delaware",
    "taxonomy_id": "guide23-v1",
    "taxonomy_kind": "canonical",
    "k": 0,
    "rename_of": null,
    "vendor_key": "STAPLS0213069483000001",
    "unseen_vendor": true,
    "candidates": [
      {
        "cat_id": "Income",
        "label": "Income",
        "description": "payroll, earned interest, documented rewards and incoming earnings."
      },
      {
        "cat_id": "Internal transfer",
        "label": "Internal transfer",
        "description": "movement between owned accounts; ownership must be evidenced."
      },
      {
        "cat_id": "Credit card payment",
        "label": "Credit card payment",
        "description": "settlement of a card balance, not merchant bill purchases."
      },
      {
        "cat_id": "Groceries",
        "label": "Groceries",
        "description": "food and household grocery merchants with clear grocery evidence."
      },
      {
        "cat_id": "Dining & coffee",
        "label": "Dining & coffee",
        "description": "restaurants, cafes and prepared food delivery. Bars, pubs, nightclubs and lounges are Entertainment, even when they serve food."
      },
      {
        "cat_id": "Transportation",
        "label": "Transportation",
        "description": "passenger transport, parking and transit."
      },
      {
        "cat_id": "Fuel",
        "label": "Fuel",
        "description": "vehicle fuel purchases."
      },
      {
        "cat_id": "Shopping & retail",
        "label": "Shopping & retail",
        "description": "identified merchandise purchases."
      },
      {
        "cat_id": "Housing",
        "label": "Housing",
        "description": "rent, mortgage and housing costs."
      },
      {
        "cat_id": "Utilities & telecom",
        "label": "Utilities & telecom",
        "description": "energy, water, internet and phone bills."
      },
      {
        "cat_id": "Subscriptions & software",
        "label": "Subscriptions & software",
        "description": "software licenses and identified recurring digital services."
      },
      {
        "cat_id": "Entertainment",
        "label": "Entertainment",
        "description": "leisure events, games, entertainment services, bars, pubs and nightclubs."
      },
      {
        "cat_id": "Travel",
        "label": "Travel",
        "description": "accommodation, airfare and documented travel services."
      },
      {
        "cat_id": "Health & pharmacy",
        "label": "Health & pharmacy",
        "description": "medical, dental and pharmacy purchases."
      },
      {
        "cat_id": "Personal care",
        "label": "Personal care",
        "description": "grooming and personal care services."
      },
      {
        "cat_id": "Education",
        "label": "Education",
        "description": "tuition, courses and education services."
      },
      {
        "cat_id": "Insurance",
        "label": "Insurance",
        "description": "insurance premiums."
      },
      {
        "cat_id": "Fees & interest",
        "label": "Fees & interest",
        "description": "account/service fees and charged interest."
      },
      {
        "cat_id": "Government & taxes",
        "label": "Government & taxes",
        "description": "taxes and government charges."
      },
      {
        "cat_id": "Gifts & donations",
        "label": "Gifts & donations",
        "description": "evidenced gifts and charitable contributions."
      },
      {
        "cat_id": "Professional services",
        "label": "Professional services",
        "description": "identified professional service fees."
      },
      {
        "cat_id": "Cash & ATM",
        "label": "Cash & ATM",
        "description": "cash withdrawals and deposits, with direction preserved."
      },
      {
        "cat_id": "Other",
        "label": "Other",
        "description": "purpose cannot be established from available evidence."
      }
    ],
    "gold_cat_id": "Shopping & retail",
    "tags": [
      "k0",
      "delaware"
    ],
    "text": "STAPLS0213069483000001",
    "amount": "-60.8",
    "date": "2023-11-02",
    "native_label": "Stationery-Office Supplies-Printing Writing Pap",
    "unit": "DEL TECH AND COMM COLLEGE|DTCC - Office of the President",
    "src_row_hash": "be71387a9ef51cf185fc84d9",
    "examples": []
  },
  {
    "episode_id": "edev-v0-select-e0bad0118b0c46ee50f18805-canonical-k0",
    "ledger_id": "PA00550",
    "source": "A",
    "jurisdiction": "Delaware",
    "taxonomy_id": "guide23-v1",
    "taxonomy_kind": "canonical",
    "k": 0,
    "rename_of": null,
    "vendor_key": "AQUAFLOW PUMP",
    "unseen_vendor": true,
    "candidates": [
      {
        "cat_id": "Income",
        "label": "Income",
        "description": "payroll, earned interest, documented rewards and incoming earnings."
      },
      {
        "cat_id": "Internal transfer",
        "label": "Internal transfer",
        "description": "movement between owned accounts; ownership must be evidenced."
      },
      {
        "cat_id": "Credit card payment",
        "label": "Credit card payment",
        "description": "settlement of a card balance, not merchant bill purchases."
      },
      {
        "cat_id": "Groceries",
        "label": "Groceries",
        "description": "food and household grocery merchants with clear grocery evidence."
      },
      {
        "cat_id": "Dining & coffee",
        "label": "Dining & coffee",
        "description": "restaurants, cafes and prepared food delivery. Bars, pubs, nightclubs and lounges are Entertainment, even when they serve food."
      },
      {
        "cat_id": "Transportation",
        "label": "Transportation",
        "description": "passenger transport, parking and transit."
      },
      {
        "cat_id": "Fuel",
        "label": "Fuel",
        "description": "vehicle fuel purchases."
      },
      {
        "cat_id": "Shopping & retail",
        "label": "Shopping & retail",
        "description": "identified merchandise purchases."
      },
      {
        "cat_id": "Housing",
        "label": "Housing",
        "description": "rent, mortgage and housing costs."
      },
      {
        "cat_id": "Utilities & telecom",
        "label": "Utilities & telecom",
        "description": "energy, water, internet and phone bills."
      },
      {
        "cat_id": "Subscriptions & software",
        "label": "Subscriptions & software",
        "description": "software licenses and identified recurring digital services."
      },
      {
        "cat_id": "Entertainment",
        "label": "Entertainment",
        "description": "leisure events, games, entertainment services, bars, pubs and nightclubs."
      },
      {
        "cat_id": "Travel",
        "label": "Travel",
        "description": "accommodation, airfare and documented travel services."
      },
      {
        "cat_id": "Health & pharmacy",
        "label": "Health & pharmacy",
        "description": "medical, dental and pharmacy purchases."
      },
      {
        "cat_id": "Personal care",
        "label": "Personal care",
        "description": "grooming and personal care services."
      },
      {
        "cat_id": "Education",
        "label": "Education",
        "description": "tuition, courses and education services."
      },
      {
        "cat_id": "Insurance",
        "label": "Insurance",
        "description": "insurance premiums."
      },
      {
        "cat_id": "Fees & interest",
        "label": "Fees & interest",
        "description": "account/service fees and charged interest."
      },
      {
        "cat_id": "Government & taxes",
        "label": "Government & taxes",
        "description": "taxes and government charges."
      },
      {
        "cat_id": "Gifts & donations",
        "label": "Gifts & donations",
        "description": "evidenced gifts and charitable contributions."
      },
      {
        "cat_id": "Professional services",
        "label": "Professional services",
        "description": "identified professional service fees."
      },
      {
        "cat_id": "Cash & ATM",
        "label": "Cash & ATM",
        "description": "cash withdrawals and deposits, with direction preserved."
      },
      {
        "cat_id": "Other",
        "label": "Other",
        "description": "purpose cannot be established from available evidence."
      }
    ],
    "gold_cat_id": "Shopping & retail",
    "tags": [
      "k0",
      "delaware"
    ],
    "text": "AQUAFLOW PUMP And SUPPLY C",
    "amount": "-111.11",
    "date": "2024-02-27",
    "native_label": "Plumbing And Heating Equipment",
    "unit": "EXECUTIVE|Facilities Management",
    "src_row_hash": "e0bad0118b0c46ee50f18805",
    "examples": []
  },
  {
    "episode_id": "edev-v0-calib-5f7939b7adb07294c3ca7189-canonical-k0",
    "ledger_id": "PA00341",
    "source": "A",
    "jurisdiction": "Delaware",
    "taxonomy_id": "guide23-v1",
    "taxonomy_kind": "canonical",
    "k": 0,
    "rename_of": null,
    "vendor_key": "HOME DEPOT",
    "unseen_vendor": true,
    "candidates": [
      {
        "cat_id": "Income",
        "label": "Income",
        "description": "payroll, earned interest, documented rewards and incoming earnings."
      },
      {
        "cat_id": "Internal transfer",
        "label": "Internal transfer",
        "description": "movement between owned accounts; ownership must be evidenced."
      },
      {
        "cat_id": "Credit card payment",
        "label": "Credit card payment",
        "description": "settlement of a card balance, not merchant bill purchases."
      },
      {
        "cat_id": "Groceries",
        "label": "Groceries",
        "description": "food and household grocery merchants with clear grocery evidence."
      },
      {
        "cat_id": "Dining & coffee",
        "label": "Dining & coffee",
        "description": "restaurants, cafes and prepared food delivery. Bars, pubs, nightclubs and lounges are Entertainment, even when they serve food."
      },
      {
        "cat_id": "Transportation",
        "label": "Transportation",
        "description": "passenger transport, parking and transit."
      },
      {
        "cat_id": "Fuel",
        "label": "Fuel",
        "description": "vehicle fuel purchases."
      },
      {
        "cat_id": "Shopping & retail",
        "label": "Shopping & retail",
        "description": "identified merchandise purchases."
      },
      {
        "cat_id": "Housing",
        "label": "Housing",
        "description": "rent, mortgage and housing costs."
      },
      {
        "cat_id": "Utilities & telecom",
        "label": "Utilities & telecom",
        "description": "energy, water, internet and phone bills."
      },
      {
        "cat_id": "Subscriptions & software",
        "label": "Subscriptions & software",
        "description": "software licenses and identified recurring digital services."
      },
      {
        "cat_id": "Entertainment",
        "label": "Entertainment",
        "description": "leisure events, games, entertainment services, bars, pubs and nightclubs."
      },
      {
        "cat_id": "Travel",
        "label": "Travel",
        "description": "accommodation, airfare and documented travel services."
      },
      {
        "cat_id": "Health & pharmacy",
        "label": "Health & pharmacy",
        "description": "medical, dental and pharmacy purchases."
      },
      {
        "cat_id": "Personal care",
        "label": "Personal care",
        "description": "grooming and personal care services."
      },
      {
        "cat_id": "Education",
        "label": "Education",
        "description": "tuition, courses and education services."
      },
      {
        "cat_id": "Insurance",
        "label": "Insurance",
        "description": "insurance premiums."
      },
      {
        "cat_id": "Fees & interest",
        "label": "Fees & interest",
        "description": "account/service fees and charged interest."
      },
      {
        "cat_id": "Government & taxes",
        "label": "Government & taxes",
        "description": "taxes and government charges."
      },
      {
        "cat_id": "Gifts & donations",
        "label": "Gifts & donations",
        "description": "evidenced gifts and charitable contributions."
      },
      {
        "cat_id": "Professional services",
        "label": "Professional services",
        "description": "identified professional service fees."
      },
      {
        "cat_id": "Cash & ATM",
        "label": "Cash & ATM",
        "description": "cash withdrawals and deposits, with direction preserved."
      },
      {
        "cat_id": "Other",
        "label": "Other",
        "description": "purpose cannot be established from available evidence."
      }
    ],
    "gold_cat_id": "Shopping & retail",
    "tags": [
      "k0",
      "delaware"
    ],
    "text": "THE HOME DEPOT #1608",
    "amount": "-279.0",
    "date": "2024-08-08",
    "native_label": "Home Supply Warehouse Stores",
    "unit": "DEPT OF NATRL RES AND ENV CONT|Office Of The Secretary",
    "src_row_hash": "5f7939b7adb07294c3ca7189",
    "examples": []
  },
  {
    "episode_id": "edev-v0-calib-a96cf7cdcd8de00454cb3597-canonical-k0",
    "ledger_id": "PA00346",
    "source": "A",
    "jurisdiction": "Delaware",
    "taxonomy_id": "guide23-v1",
    "taxonomy_kind": "canonical",
    "k": 0,
    "rename_of": null,
    "vendor_key": "HOBBY LOBBY",
    "unseen_vendor": true,
    "candidates": [
      {
        "cat_id": "Income",
        "label": "Income",
        "description": "payroll, earned interest, documented rewards and incoming earnings."
      },
      {
        "cat_id": "Internal transfer",
        "label": "Internal transfer",
        "description": "movement between owned accounts; ownership must be evidenced."
      },
      {
        "cat_id": "Credit card payment",
        "label": "Credit card payment",
        "description": "settlement of a card balance, not merchant bill purchases."
      },
      {
        "cat_id": "Groceries",
        "label": "Groceries",
        "description": "food and household grocery merchants with clear grocery evidence."
      },
      {
        "cat_id": "Dining & coffee",
        "label": "Dining & coffee",
        "description": "restaurants, cafes and prepared food delivery. Bars, pubs, nightclubs and lounges are Entertainment, even when they serve food."
      },
      {
        "cat_id": "Transportation",
        "label": "Transportation",
        "description": "passenger transport, parking and transit."
      },
      {
        "cat_id": "Fuel",
        "label": "Fuel",
        "description": "vehicle fuel purchases."
      },
      {
        "cat_id": "Shopping & retail",
        "label": "Shopping & retail",
        "description": "identified merchandise purchases."
      },
      {
        "cat_id": "Housing",
        "label": "Housing",
        "description": "rent, mortgage and housing costs."
      },
      {
        "cat_id": "Utilities & telecom",
        "label": "Utilities & telecom",
        "description": "energy, water, internet and phone bills."
      },
      {
        "cat_id": "Subscriptions & software",
        "label": "Subscriptions & software",
        "description": "software licenses and identified recurring digital services."
      },
      {
        "cat_id": "Entertainment",
        "label": "Entertainment",
        "description": "leisure events, games, entertainment services, bars, pubs and nightclubs."
      },
      {
        "cat_id": "Travel",
        "label": "Travel",
        "description": "accommodation, airfare and documented travel services."
      },
      {
        "cat_id": "Health & pharmacy",
        "label": "Health & pharmacy",
        "description": "medical, dental and pharmacy purchases."
      },
      {
        "cat_id": "Personal care",
        "label": "Personal care",
        "description": "grooming and personal care services."
      },
      {
        "cat_id": "Education",
        "label": "Education",
        "description": "tuition, courses and education services."
      },
      {
        "cat_id": "Insurance",
        "label": "Insurance",
        "description": "insurance premiums."
      },
      {
        "cat_id": "Fees & interest",
        "label": "Fees & interest",
        "description": "account/service fees and charged interest."
      },
      {
        "cat_id": "Government & taxes",
        "label": "Government & taxes",
        "description": "taxes and government charges."
      },
      {
        "cat_id": "Gifts & donations",
        "label": "Gifts & donations",
        "description": "evidenced gifts and charitable contributions."
      },
      {
        "cat_id": "Professional services",
        "label": "Professional services",
        "description": "identified professional service fees."
      },
      {
        "cat_id": "Cash & ATM",
        "label": "Cash & ATM",
        "description": "cash withdrawals and deposits, with direction preserved."
      },
      {
        "cat_id": "Other",
        "label": "Other",
        "description": "purpose cannot be established from available evidence."
      }
    ],
    "gold_cat_id": "Shopping & retail",
    "tags": [
      "k0",
      "delaware"
    ],
    "text": "HOBBY-LOBBY #944",
    "amount": "-211.69",
    "date": "2026-09-18",
    "native_label": "Game Toy And Hobby Shops",
    "unit": "DEPT OF NATRL RES AND ENV CONT|Parks and Recreation",
    "src_row_hash": "a96cf7cdcd8de00454cb3597",
    "examples": []
  },
  {
    "episode_id": "edev-v0-calib-2930a2b57e39d2376942638e-canonical-k0",
    "ledger_id": "PA00135",
    "source": "A",
    "jurisdiction": "Delaware",
    "taxonomy_id": "guide23-v1",
    "taxonomy_kind": "canonical",
    "k": 0,
    "rename_of": null,
    "vendor_key": "GPRS",
    "unseen_vendor": true,
    "candidates": [
      {
        "cat_id": "Income",
        "label": "Income",
        "description": "payroll, earned interest, documented rewards and incoming earnings."
      },
      {
        "cat_id": "Internal transfer",
        "label": "Internal transfer",
        "description": "movement between owned accounts; ownership must be evidenced."
      },
      {
        "cat_id": "Credit card payment",
        "label": "Credit card payment",
        "description": "settlement of a card balance, not merchant bill purchases."
      },
      {
        "cat_id": "Groceries",
        "label": "Groceries",
        "description": "food and household grocery merchants with clear grocery evidence."
      },
      {
        "cat_id": "Dining & coffee",
        "label": "Dining & coffee",
        "description": "restaurants, cafes and prepared food delivery. Bars, pubs, nightclubs and lounges are Entertainment, even when they serve food."
      },
      {
        "cat_id": "Transportation",
        "label": "Transportation",
        "description": "passenger transport, parking and transit."
      },
      {
        "cat_id": "Fuel",
        "label": "Fuel",
        "description": "vehicle fuel purchases."
      },
      {
        "cat_id": "Shopping & retail",
        "label": "Shopping & retail",
        "description": "identified merchandise purchases."
      },
      {
        "cat_id": "Housing",
        "label": "Housing",
        "description": "rent, mortgage and housing costs."
      },
      {
        "cat_id": "Utilities & telecom",
        "label": "Utilities & telecom",
        "description": "energy, water, internet and phone bills."
      },
      {
        "cat_id": "Subscriptions & software",
        "label": "Subscriptions & software",
        "description": "software licenses and identified recurring digital services."
      },
      {
        "cat_id": "Entertainment",
        "label": "Entertainment",
        "description": "leisure events, games, entertainment services, bars, pubs and nightclubs."
      },
      {
        "cat_id": "Travel",
        "label": "Travel",
        "description": "accommodation, airfare and documented travel services."
      },
      {
        "cat_id": "Health & pharmacy",
        "label": "Health & pharmacy",
        "description": "medical, dental and pharmacy purchases."
      },
      {
        "cat_id": "Personal care",
        "label": "Personal care",
        "description": "grooming and personal care services."
      },
      {
        "cat_id": "Education",
        "label": "Education",
        "description": "tuition, courses and education services."
      },
      {
        "cat_id": "Insurance",
        "label": "Insurance",
        "description": "insurance premiums."
      },
      {
        "cat_id": "Fees & interest",
        "label": "Fees & interest",
        "description": "account/service fees and charged interest."
      },
      {
        "cat_id": "Government & taxes",
        "label": "Government & taxes",
        "description": "taxes and government charges."
      },
      {
        "cat_id": "Gifts & donations",
        "label": "Gifts & donations",
        "description": "evidenced gifts and charitable contributions."
      },
      {
        "cat_id": "Professional services",
        "label": "Professional services",
        "description": "identified professional service fees."
      },
      {
        "cat_id": "Cash & ATM",
        "label": "Cash & ATM",
        "description": "cash withdrawals and deposits, with direction preserved."
      },
      {
        "cat_id": "Other",
        "label": "Other",
        "description": "purpose cannot be established from available evidence."
      }
    ],
    "gold_cat_id": "Professional services",
    "tags": [
      "k0",
      "delaware"
    ],
    "text": "GPRS",
    "amount": "-1100.0",
    "date": "2025-10-28",
    "native_label": "Professional Services-Not Elsewhere Classified",
    "unit": "DEPT OF CORRECTIONS|Facilities Maintenance",
    "src_row_hash": "2930a2b57e39d2376942638e",
    "examples": []
  },
  {
    "episode_id": "edev-v0-calib-2201003c1e7a1c4341d6a4c8-canonical-k0",
    "ledger_id": "PA00344",
    "source": "A",
    "jurisdiction": "Delaware",
    "taxonomy_id": "guide23-v1",
    "taxonomy_kind": "canonical",
    "k": 0,
    "rename_of": null,
    "vendor_key": "HOME DEPOT",
    "unseen_vendor": true,
    "candidates": [
      {
        "cat_id": "Income",
        "label": "Income",
        "description": "payroll, earned interest, documented rewards and incoming earnings."
      },
      {
        "cat_id": "Internal transfer",
        "label": "Internal transfer",
        "description": "movement between owned accounts; ownership must be evidenced."
      },
      {
        "cat_id": "Credit card payment",
        "label": "Credit card payment",
        "description": "settlement of a card balance, not merchant bill purchases."
      },
      {
        "cat_id": "Groceries",
        "label": "Groceries",
        "description": "food and household grocery merchants with clear grocery evidence."
      },
      {
        "cat_id": "Dining & coffee",
        "label": "Dining & coffee",
        "description": "restaurants, cafes and prepared food delivery. Bars, pubs, nightclubs and lounges are Entertainment, even when they serve food."
      },
      {
        "cat_id": "Transportation",
        "label": "Transportation",
        "description": "passenger transport, parking and transit."
      },
      {
        "cat_id": "Fuel",
        "label": "Fuel",
        "description": "vehicle fuel purchases."
      },
      {
        "cat_id": "Shopping & retail",
        "label": "Shopping & retail",
        "description": "identified merchandise purchases."
      },
      {
        "cat_id": "Housing",
        "label": "Housing",
        "description": "rent, mortgage and housing costs."
      },
      {
        "cat_id": "Utilities & telecom",
        "label": "Utilities & telecom",
        "description": "energy, water, internet and phone bills."
      },
      {
        "cat_id": "Subscriptions & software",
        "label": "Subscriptions & software",
        "description": "software licenses and identified recurring digital services."
      },
      {
        "cat_id": "Entertainment",
        "label": "Entertainment",
        "description": "leisure events, games, entertainment services, bars, pubs and nightclubs."
      },
      {
        "cat_id": "Travel",
        "label": "Travel",
        "description": "accommodation, airfare and documented travel services."
      },
      {
        "cat_id": "Health & pharmacy",
        "label": "Health & pharmacy",
        "description": "medical, dental and pharmacy purchases."
      },
      {
        "cat_id": "Personal care",
        "label": "Personal care",
        "description": "grooming and personal care services."
      },
      {
        "cat_id": "Education",
        "label": "Education",
        "description": "tuition, courses and education services."
      },
      {
        "cat_id": "Insurance",
        "label": "Insurance",
        "description": "insurance premiums."
      },
      {
        "cat_id": "Fees & interest",
        "label": "Fees & interest",
        "description": "account/service fees and charged interest."
      },
      {
        "cat_id": "Government & taxes",
        "label": "Government & taxes",
        "description": "taxes and government charges."
      },
      {
        "cat_id": "Gifts & donations",
        "label": "Gifts & donations",
        "description": "evidenced gifts and charitable contributions."
      },
      {
        "cat_id": "Professional services",
        "label": "Professional services",
        "description": "identified professional service fees."
      },
      {
        "cat_id": "Cash & ATM",
        "label": "Cash & ATM",
        "description": "cash withdrawals and deposits, with direction preserved."
      },
      {
        "cat_id": "Other",
        "label": "Other",
        "description": "purpose cannot be established from available evidence."
      }
    ],
    "gold_cat_id": "Shopping & retail",
    "tags": [
      "k0",
      "delaware"
    ],
    "text": "THE HOME DEPOT #1605",
    "amount": "-37.56",
    "date": "2024-03-15",
    "native_label": "Home Supply Warehouse Stores",
    "unit": "DEPT OF NATRL RES AND ENV CONT|Parks and Recreation",
    "src_row_hash": "2201003c1e7a1c4341d6a4c8",
    "examples": []
  },
  {
    "episode_id": "edev-v0-calib-f57f34990fc5cd6a4ead0a05-canonical-k0",
    "ledger_id": "PA00345",
    "source": "A",
    "jurisdiction": "Delaware",
    "taxonomy_id": "guide23-v1",
    "taxonomy_kind": "canonical",
    "k": 0,
    "rename_of": null,
    "vendor_key": "MYEYEDR W",
    "unseen_vendor": true,
    "candidates": [
      {
        "cat_id": "Income",
        "label": "Income",
        "description": "payroll, earned interest, documented rewards and incoming earnings."
      },
      {
        "cat_id": "Internal transfer",
        "label": "Internal transfer",
        "description": "movement between owned accounts; ownership must be evidenced."
      },
      {
        "cat_id": "Credit card payment",
        "label": "Credit card payment",
        "description": "settlement of a card balance, not merchant bill purchases."
      },
      {
        "cat_id": "Groceries",
        "label": "Groceries",
        "description": "food and household grocery merchants with clear grocery evidence."
      },
      {
        "cat_id": "Dining & coffee",
        "label": "Dining & coffee",
        "description": "restaurants, cafes and prepared food delivery. Bars, pubs, nightclubs and lounges are Entertainment, even when they serve food."
      },
      {
        "cat_id": "Transportation",
        "label": "Transportation",
        "description": "passenger transport, parking and transit."
      },
      {
        "cat_id": "Fuel",
        "label": "Fuel",
        "description": "vehicle fuel purchases."
      },
      {
        "cat_id": "Shopping & retail",
        "label": "Shopping & retail",
        "description": "identified merchandise purchases."
      },
      {
        "cat_id": "Housing",
        "label": "Housing",
        "description": "rent, mortgage and housing costs."
      },
      {
        "cat_id": "Utilities & telecom",
        "label": "Utilities & telecom",
        "description": "energy, water, internet and phone bills."
      },
      {
        "cat_id": "Subscriptions & software",
        "label": "Subscriptions & software",
        "description": "software licenses and identified recurring digital services."
      },
      {
        "cat_id": "Entertainment",
        "label": "Entertainment",
        "description": "leisure events, games, entertainment services, bars, pubs and nightclubs."
      },
      {
        "cat_id": "Travel",
        "label": "Travel",
        "description": "accommodation, airfare and documented travel services."
      },
      {
        "cat_id": "Health & pharmacy",
        "label": "Health & pharmacy",
        "description": "medical, dental and pharmacy purchases."
      },
      {
        "cat_id": "Personal care",
        "label": "Personal care",
        "description": "grooming and personal care services."
      },
      {
        "cat_id": "Education",
        "label": "Education",
        "description": "tuition, courses and education services."
      },
      {
        "cat_id": "Insurance",
        "label": "Insurance",
        "description": "insurance premiums."
      },
      {
        "cat_id": "Fees & interest",
        "label": "Fees & interest",
        "description": "account/service fees and charged interest."
      },
      {
        "cat_id": "Government & taxes",
        "label": "Government & taxes",
        "description": "taxes and government charges."
      },
      {
        "cat_id": "Gifts & donations",
        "label": "Gifts & donations",
        "description": "evidenced gifts and charitable contributions."
      },
      {
        "cat_id": "Professional services",
        "label": "Professional services",
        "description": "identified professional service fees."
      },
      {
        "cat_id": "Cash & ATM",
        "label": "Cash & ATM",
        "description": "cash withdrawals and deposits, with direction preserved."
      },
      {
        "cat_id": "Other",
        "label": "Other",
        "description": "purpose cannot be established from available evidence."
      }
    ],
    "gold_cat_id": "Health & pharmacy",
    "tags": [
      "k0",
      "delaware"
    ],
    "text": "MYEYEDR 170117 DE-W DOVER",
    "amount": "-143.0",
    "date": "2025-08-28",
    "native_label": "Optometrists Ophthalmologists",
    "unit": "DEPT OF NATRL RES AND ENV CONT|Parks and Recreation",
    "src_row_hash": "f57f34990fc5cd6a4ead0a05",
    "examples": []
  }
]
```
