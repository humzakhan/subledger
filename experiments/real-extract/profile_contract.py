"""Public calibration contract; contains fictional broad priors, never real values."""
from __future__ import annotations

import math
import re
from typing import Any

VERSION = 'calibration-v3'
BAND_METRICS = ('monthly_spend', 'rows_per_month', 'median_purchase_amount', 'payment_ratio')
MONTHLY_BAND_METRICS = BAND_METRICS[:3]
MIN_MONTHLY_OBSERVATIONS = 6
MIN_OBSERVATIONS = 20
MAX_SHAPES = 1024
ACCOUNTS = ('amex-credit-card', 'tangerine-credit-card',
            'tangerine-chequing-01', 'tangerine-chequing-02', 'tangerine-chequing')
CATEGORIES = (
    'Income', 'Internal transfer', 'Credit card payment', 'Groceries',
    'Dining & coffee', 'Transportation', 'Fuel', 'Shopping & retail', 'Housing',
    'Utilities & telecom', 'Subscriptions & software', 'Entertainment', 'Travel',
    'Health & pharmacy', 'Personal care', 'Education', 'Insurance', 'Fees & interest',
    'Government & taxes', 'Gifts & donations', 'Professional services', 'Cash & ATM', 'Other')
CATEGORY_KEYS = dict(zip(CATEGORIES, (
    'income', 'internal_transfer', 'credit_card_payment', 'groceries', 'dining_coffee',
    'transportation', 'fuel', 'shopping_retail', 'housing', 'utilities_telecom',
    'subscriptions_software', 'entertainment', 'travel', 'health_pharmacy',
    'personal_care', 'education', 'insurance', 'fees_interest', 'government_taxes',
    'gifts_donations', 'professional_services', 'cash_atm', 'other'), strict=True))
SUMMARY_FIELDS = ('opening_balance', 'previous_balance', 'closing_balance', 'purchases',
                  'payments', 'credits', 'fees', 'interest', 'credit_limit',
                  'available_credit', 'minimum_payment', 'due_date', 'interest_rate',
                  'rewards', 'points', 'other_summary', 'account_balance',
                  'interest_earned_year_to_date')
CURRENCIES = ('CAD', 'USD', 'EUR', 'GBP', 'JPY', 'CHF', 'AUD', 'NZD', 'MXN',
              'CNY', 'HKD', 'SGD', 'INR', 'BRL', 'KRW', 'other', 'unresolved')
DOW = ('mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun')
DOM = tuple(f'd{i:02d}' for i in range(1, 32))
LAGS = ('negative', 'zero', 'one', 'two', 'three', 'four_seven', 'eight_thirty', 'over_thirty')
PAYMENT_LAGS = ('same_day', 'one_seven', 'eight_fourteen', 'fifteen_twentyone',
                'twentytwo_thirtyone', 'over_thirtyone')
CADENCES = ('weekly', 'fortnightly', 'monthly', 'quarterly', 'yearly', 'irregular')
CADENCE_WINDOWS = ((5, 9), (11, 17), (26, 35), (80, 100), (350, 380))
PAYMENT_TYPES = ('full', 'partial', 'minimum', 'overpayment', 'none', 'unresolved')
LENGTHS = ('zero', 'one_fifteen', 'sixteen_thirty', 'thirtyone_sixty', 'sixtyone_more')
TOKEN_LENGTHS = ('zero', 'one', 'two', 'three_four', 'five_eight', 'nine_more')
CASING = ('upper', 'lower', 'title', 'mixed', 'none')
# Adjacent digit markers are separated to satisfy the no-three-digits rule.
SHAPE_PATTERN = r"[Aa9*#.,:/+_()&'~|$%=-]+(?: [Aa9*#.,:/+_()&'~|$%=-]+){0,2}"


def parameter(value: float, observations: int, prior: float, *, floor: float = 1.0,
              bounds: tuple[float | None, float | None] = (None, None),
              prior_range: tuple[float, float] = (0, 100),
              reason: str | None = None) -> dict[str, Any]:
    fallback = reason or ('missing' if observations == 0 else
                          'small_count' if observations < MIN_OBSERVATIONS else 'sufficient')
    fitted = fallback == 'sufficient'
    result = value if fitted else prior
    width = max(abs(result) * .5, floor)
    low, high = (result - width, result + width) if fitted else prior_range
    if bounds[0] is not None:
        low = max(low, bounds[0])
    if bounds[1] is not None:
        high = min(high, bounds[1])
    if not all(math.isfinite(x) for x in (result, low, high)) or not low <= result <= high:
        raise ValueError('parameter_bounds')
    return {'value': round(result, 8), 'range': [round(low, 8), round(high, 8)],
            'observations': observations, 'source': 'fitted' if fitted else 'prior',
            'reason': fallback}


def probability(value: float, observations: int, prior: float,
                reason: str | None = None) -> dict[str, Any]:
    return parameter(value, observations, prior, floor=.1, bounds=(0, 1),
                     prior_range=(0, 1), reason=reason)


def object_schema(properties: dict[str, Any]) -> dict[str, Any]:
    return {'type': 'object', 'properties': properties,
            'required': list(properties), 'additionalProperties': False}


def schema() -> dict[str, Any]:
    """Closed JSON Schema: no free-form keys or strings in account profiles."""
    num = {'type': 'number'}
    param = object_schema({
        'value': num, 'range': {'type': 'array', 'items': num, 'minItems': 2, 'maxItems': 2},
        'observations': {'type': 'integer', 'minimum': 0, 'maximum': 10_000_000},
        'source': {'type': 'string', 'enum': ['fitted', 'prior']},
        'reason': {'type': 'string', 'enum': ['sufficient', 'missing', 'small_count', 'small_component']}})
    ref = {'$ref': '#/$defs/parameter'}
    def hist(keys: tuple[str, ...]) -> dict[str, Any]:
        return object_schema({key: ref for key in keys})
    moments = object_schema({'mean': ref, 'sd': ref})
    mixture = {'type': 'array', 'minItems': 2, 'maxItems': 2,
               'items': object_schema({'weight': ref, 'log_mean': ref, 'log_sd': ref})}
    shapes = {'type': 'array', 'minItems': 1, 'maxItems': MAX_SHAPES,
              'items': object_schema({'shape': {'type': 'string', 'pattern': '^' + SHAPE_PATTERN + '$',
                                                'maxLength': 200},
                                      'probability': ref})}
    result = object_schema({
        **{key: object_schema({
            **{q: {'type': ['string', 'null'], 'pattern': r'^[0-9]+(?:\.[0-9]+)?$'}
               for q in ('p05', 'p50', 'p95')},
            'observations': {'type': 'integer', 'minimum': 0, 'maximum': 100_000},
            'fit_quality': {'type': 'string', 'enum': ['fitted', 'small_n', 'prior']},
            'source': {'type': 'string', 'enum': ['fitted', 'prior']},
            'reason': {'type': 'string', 'enum': ['sufficient', 'missing', 'small_count', 'inapplicable']}})
           for key in BAND_METRICS},
        'schema': {'type': 'string', 'enum': [VERSION]},
        'account': {'type': 'string', 'enum': list(ACCOUNTS)},
        'account_type': {'type': 'string', 'enum': ['credit-card', 'chequing']},
        'split': {'type': 'string', 'enum': ['work']},
        'label_status': {'type': 'string', 'enum': ['provisional', 'human']},
        'statement_shape': object_schema({
            **{key: moments for key in ('rows_per_statement', 'pages_per_statement',
                                       'card_member_sections', 'accounts_per_pdf', 'cycle_days')},
            'closing_day': hist(DOM), 'csv_only_rate': ref,
            'summary_fields': object_schema({key: ref for key in SUMMARY_FIELDS})}),
        'amounts': object_schema({
            'by_category_sign': object_schema({key: object_schema({
                sign: mixture for sign in ('positive', 'negative')}) for key in CATEGORY_KEYS.values()}),
            **{key: ref for key in ('zero_rate', 'round_amount_rate', 'fx_rate', 'refund_rate',
                                    'interest_rate', 'fee_rate')},
            'fx_currency_mix': hist(CURRENCIES)}),
        'timing': object_schema({'day_of_week': hist(DOW), 'day_of_month': hist(DOM),
                                 'posting_lag': hist(LAGS), 'posting_date_present_rate': ref,
                                 'payment_lag': hist(PAYMENT_LAGS)}),
        'behaviour': object_schema({'category_mix': hist(tuple(CATEGORY_KEYS.values())),
            'recurring_count_per_statement': moments, 'recurring_cadence': hist(CADENCES),
            'recurring_amount_jitter': moments, 'payment_behaviour': hist(PAYMENT_TYPES),
            'transfer_count_per_statement': moments, 'transfer_row_rate': ref}),
        'descriptor_grammar': object_schema({
            'token_ngrams': object_schema({key: shapes for key in ('unigram', 'bigram', 'trigram')}),
            'character_length': hist(LENGTHS), 'token_length': hist(TOKEN_LENGTHS), 'casing': hist(CASING),
            **{key: shapes for key in ('store_number_shapes', 'city_suffix_shapes',
                                      'province_suffix_shapes', 'channel_prefix_shapes')},
            **{key: ref for key in ('store_number_rate', 'city_suffix_rate',
                                   'province_suffix_rate', 'channel_prefix_rate')}})})
    result.update({'$schema': 'https://json-schema.org/draft/2020-12/schema',
                   '$defs': {'parameter': param}, 'title': 'Private WORK calibration profile'})
    return result


def parameter_counts(value: Any) -> tuple[int, int]:
    if isinstance(value, dict):
        if set(value) == {'value', 'range', 'observations', 'source', 'reason'}:
            return (1, 0) if value['source'] == 'fitted' else (0, 1)
        pairs = [parameter_counts(v) for v in value.values()]
    elif isinstance(value, list):
        pairs = [parameter_counts(v) for v in value]
    else:
        return 0, 0
    return sum(p[0] for p in pairs), sum(p[1] for p in pairs)
