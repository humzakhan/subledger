"""Recorded per-leaf/tier fictional tickets; exact Decimal arithmetic."""
import json
import random
from decimal import Decimal, ROUND_HALF_UP
from functools import lru_cache
from pathlib import Path

@lru_cache(maxsize=1)
def contract() -> dict:
    return json.loads(Path('/mnt/f/projects/finance-models-data/synthetic/categorizer-v4.6/contracts/tickets.json').read_text())

def apply_ticket(r: dict,p: dict,ranges: dict) -> None:
    from catv46_common import number,decimal_amount
    if r['place_id'] is None:return
    leaf=r['l3'];spec=contract()['leaves'][leaf];key=p.get('ticket_tier')
    if key:spec=contract()['tiers'][key]
    low=Decimal(spec['min']);high=Decimal(spec['max'])
    tier=p.get('typical_ticket','med');span=high-low
    a,b={'low':(Decimal('0'),Decimal('.25')),'med':(Decimal('.15'),Decimal('.55')),'high':(Decimal('.45'),Decimal('1'))}[tier]
    low=(low+span*a).quantize(Decimal('.01'),rounding=ROUND_HALF_UP)
    high=(Decimal(spec['min'])+span*b).quantize(Decimal('.01'),rounding=ROUND_HALF_UP)
    if r.get('amount_subtype')=='chauffeured_vehicle':low=max(low,Decimal('60'))
    if r.get('delivery_minimum'):low=max(low,Decimal(r['delivery_minimum']))
    high=max(high,low)
    r.update(amount=decimal_amount(random.Random(number('ticket45|'+r['id'])),str(low),str(high)),
      amount_origin='fictional_per_l3_brand_tier_ticket',ticket_contract='catv46-ticket-1',
      ticket_tier=key or leaf,typical_ticket=tier,ticket_min=str(low),ticket_max=str(high))
