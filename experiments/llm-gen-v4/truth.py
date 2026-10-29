"""Independent seeded fictional truth, no rendered-text inference."""
from decimal import Decimal
from random import Random

VERSION = 'llm-v4-fix1'
PRODUCTS = ('chequing', 'savings', 'credit_card', 'loc')
SUMMARY = ('annual_rate', 'daily_rate', 'interest_charged', 'fees', 'credit_limit', 'minimum_payment', 'due_date')

def statement(seed: int, pool: dict) -> dict[str, str]:
    from names import descriptor
    rng = Random(seed)
    country = ('CA', 'US')[seed % 2]
    lang = 'FR' if seed % 3 == 0 else 'EN'
    fields = {'institution': ('Laurent North', 'Continental West')[seed % 2],
              'language': lang, 'country': country}
    for a in range(2 if seed % 5 == 0 else 1):
        p = f'accounts.{a}.'
        product = PRODUCTS[(seed + a) % 4]
        debt = product in ('credit_card', 'loc')
        opening = Decimal(str(rng.randrange(200000 if not debt else 10000, 400000))) / Decimal('100')
        fields.update({p+'account': f'****{rng.randrange(1000,9999)}', p+'currency': 'CAD' if country == 'CA' else 'USD',
                       p+'product': product, p+'overdraft_enabled':'false', p+'period_start': '2026-09-01', p+'period_end': '2026-09-30',
                       p+'opening_balance': str(opening.quantize(Decimal('.01')))})
        amounts = []
        for t in range(8 + seed % 5):
            q = p + f'transactions.{t}.'
            sign = '-' if (t % 4 == 0 if debt else t % 4 != 0) else '+'
            amount = (Decimal(str(rng.randrange(100, 18000))) / Decimal('100')).quantize(Decimal('.01'))
            signed = amount if sign == '+' else -amount
            amounts.append(signed)
            fields.update({q+'date': f'2026-09-{t+2:02}', q+'posting_date': f'2026-09-{t+3:02}',
                           q+'description': descriptor(rng, pool[country], lang, sign, t, debt, seed % 3),
                           q+'amount': str(amount), q+'sign': sign})
        fields[p+'closing_balance'] = str((opening + sum(amounts)).quantize(Decimal('.01')))
        summary = {'annual_rate': '19.99', 'daily_rate': '0.05477', 'interest_charged': '0.00', 'fees': '0.00',
                   'credit_limit': '10000.00', 'minimum_payment': '25.00', 'due_date': '2026-10-21'}
        summary['fees']=str(sum((Decimal(fields[k[:-11]+'amount']) for k in fields if k.startswith(p+'transactions.') and k.endswith('.description') and fields[k] in ('MONTHLY FEE','FRAIS MENSUELS')),Decimal('0.00')))
        summary['interest_charged']=str(sum((Decimal(fields[k[:-11]+'amount']) for k in fields if k.startswith(p+'transactions.') and k.endswith('.description') and fields[k] in ('INTEREST CHARGED','INTÉRÊTS FACTURÉS')),Decimal('0.00')))
        for k in SUMMARY:
            fields[p+k] = summary[k] if debt or k in ('interest_charged', 'fees') else None
    assert_roll(fields)
    return fields

def assert_roll(fields: dict) -> None:
    for key, opening in fields.items():
        if key.endswith('.opening_balance'):
            p = key.removesuffix('opening_balance')
            total = Decimal(opening)
            for k, value in fields.items():
                if k.startswith(p+'transactions.') and k.endswith('.amount'):
                    assert isinstance(value, str)
                    amount = Decimal(value)
                    assert amount >= 0
                    sign = fields[k.removesuffix('amount')+'sign']
                    assert sign in ('+', '-')
                    total += amount if sign == '+' else -amount
            assert total == Decimal(fields[p+'closing_balance'])
            if fields[p+'product'] in ('chequing','savings') and fields[p+'overdraft_enabled']=='false': assert total>=0


