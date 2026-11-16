from pathlib import Path
import json,yaml,re,hashlib,zipfile,unicodedata
HERE=Path(__file__).resolve().parent
TAX=HERE.parent/'taxonomy'

def dump(path,obj):
 # Historical v1 artifacts are immutable provenance; v2 is authored by revise_v2.py.
 if path.exists(): return
 path.write_text(yaml.safe_dump(obj,allow_unicode=True,sort_keys=False),encoding='utf-8')
def cats(version,rows,**extra):
 dump(TAX/(version+'.yaml'),dict(version=version,status='draft_pending_audit',categories=[dict(cat_id=i,label=l,description=d) for i,l,d in rows],**extra))
guide=[]
for line in Path('docs/category-guide.md').read_text(encoding='utf-8').splitlines():
 m=re.match(r'- ([^:]+): (.*)',line)
 if m:guide.append((m[1],m[1],m[2]))
cats('guide23-v1',guide,source='docs/category-guide.md')
sc=[('8','Advertising','Promotion and advertising costs.'),('9','Vehicle expenses','Business vehicle operating costs.'),('10','Commissions and fees','Fees paid to agents and intermediaries.'),('11','Contract labor','Payments to independent workers.'),('12','Depletion','Resource depletion allowance.'),('13','Depreciation and section 179','Recovery of business asset cost.'),('14','Employee benefit programs','Non-pension employee benefit costs.'),('15','Insurance','Business insurance excluding employee health benefits.'),('16a','Mortgage interest','Interest secured by business real estate.'),('16b','Vehicle loan interest','Interest on business vehicle loans.'),('16c','Other interest','Other interest on business borrowing.'),('17','Legal and professional services','Legal, accounting and professional advisory fees.'),('18','Office expense','Routine office operating costs.'),('19','Pension and profit-sharing plans','Employer retirement-plan contributions.'),('20a','Vehicle and equipment rent','Rental of vehicles, machinery and equipment.'),('20b','Other business property rent','Rental of premises and other business property.'),('21','Repairs and maintenance','Work to maintain existing business property.'),('22','Supplies','Consumable business materials.'),('23','Taxes and licenses','Business taxes and permit charges.'),('24a','Travel','Business travel away from the usual workplace.'),('24b','Meals','Business meal costs before tax limitations.'),('25','Utilities','Business energy, water and communication services.'),('26','Wages','Employee wages.'),('27a','Energy-efficient building deduction','Eligible commercial building efficiency deduction.'),('27b','Other expenses (Part V)','Identified operating expenses outside the listed lines.'),('30','Business use of home','Business share of eligible home costs.')]
cats('schedc-v1',sc,source='evidence/schedule-c.pdf',note='2026 form; line 27a is building deduction, 27b other expenses. Payroll/benefits are retained as taxonomy facts but maps exclude them.')
ca=[('8521','Advertising','Costs of promoting the business.'),('8523','Meals and entertainment','Business hospitality costs before deduction limits.'),('8590','Bad debts','Business receivables written off.'),('8690','Insurance','Premiums for business risk coverage.'),('8710','Interest and bank charges','Business borrowing and banking costs.'),('8760','Business taxes, licences and memberships','Business permit, levy and eligible membership costs.'),('8810','Office expenses','Routine office consumables and running costs.'),('8811','Office stationery and supplies','Stationery and small office materials.'),('8860','Professional fees','Legal, accounting and other professional fees.'),('8871','Management and administration fees','Fees for business administration.'),('8910','Rent','Business premises rental costs.'),('8960','Maintenance and repairs','Upkeep of existing business property.'),('9060','Salaries, wages and benefits','Employee pay and related employer costs.'),('9180','Property taxes','Taxes assessed on business property.'),('9200','Travel','Business transportation and accommodation away from base.'),('9220','Telephone and utilities','Business communications, energy and water.'),('9224','Fuel excluding motor vehicles','Fuel used outside motor vehicles.'),('9275','Delivery, freight and express','Shipping and delivery costs.'),('9281','Motor vehicle expenses','Operating costs of business motor vehicles.'),('9945','Business use of home','Business share of eligible home expenses.'),('9936','Capital cost allowance','Permitted annual recovery of depreciable asset costs.'),('9270','Other expenses','Identified operating costs outside the named lines.')]
cats('t2125-v1',ca,source='https://www.canada.ca/en/revenue-agency/services/forms-publications/forms/t2125.html',wording='Labels/descriptions independently written; category names and line numbers are facts. Not tax advice; no deductibility claim.')

# Conservative authoring families only. Final YAML enumerates exact labels; runtime never guesses.
RULES=[
 ('exclude', '\\b(?:PAYROLL|SALAR\\w*|WAGES|BENEFITS?|PENSIONS?|RETIRE\\w*|TRANSFERS?|GRANTS?|SUBSID\\w*|CONTRIBUTIONS?|DEBT|PRINCIPAL|BONDS?|CAPITAL|ACCRU\\w*|ACCOUNTS PAYABLE|REFUNDS?|REIMBURS\\w*|CONSTRUCTION|IMPROVEMENT|BUILDING PURCHASE|LAND PURCHASE|ASSISTANCE|CLIENT SERVICES)\\b', 'U', 'U', 'U'),
 ('electric', '^(?!.*\\b(?:REVENUES?|TAX(?:ES)?|REPAIR\\w*)\\b)(?:^(?:ELECTRICITY|NATURAL GAS|WATER|SEWER|TELEPHONE|CELLULAR|LOC/LONG DISTANCE TELECOMM|UTILIT(?:Y|IES)?)\\b|.*\\bTELECOMM\\w*.*\\b(?:SV|SERV\\w*)\\b|.*\\bUTLTS\\.ELCTRC\\b|.*\\bPURCHASED WATER/POWER\\b)', 'Utilities & telecom', '25', '9220'),
 ('vehicle-insurance', '\\bINSURANCE[- ]AUTO\\w*\\b', 'Insurance', '9', '9281'),
 ('office-postage', '\\b(?:POSTAGE|POSTAL SERVICE)\\b', 'U', '18', '8810'),
 ('insurance', '^(?!.*\\b(?:SERVICES|CLAIMS?|HEALTH|WORKER\\w*|MEDICAL|GROUP LIFE|DENTAL|LIFE INS\\w*)\\b).*\\b(?:INSURANCE|INSUR PREM\\w*)\\b', 'Insurance', '15', '8690'),
 ('office', '\\b(?:OFFICE SUPPL(?:IES|Y)|OFFICE STATION\\w*|STATIONERY|STATIONARY)\\b', 'Shopping & retail', '18', '8811'),
 ('software', '\\b(?:SOFTWARE|SOFTWARE LICEN\\w*)\\b', 'Subscriptions & software', '27b', '9270'),
 ('repairs', '\\b(?:REPAIR.*(SERVICES?|LABOR)|MAINTENANCE.*SERVICES?|PREMISES REPAIR/MAINT SERVICES)\\b', 'U', '21', '8960'),
 ('vehicle-parts', '\\b(?:MOTOR VEH PARTS|VEHICLE REPAIRS?|AUTOMOTIVE.*REPAIRS?)\\b', 'Shopping & retail', '9', '9281'),
 ('fuel', '^(?!.*\\bGENERATOR\\b)(?:^(?:GASOLINE|DIESEL|MOTOR FUEL|VEHICLE FUEL)\\b|.*\\b(?:AUTOMATED FUEL|SERVICE STATIONS)\\b)', 'Fuel', '9', '9281'),
 ('nonvehicle-fuel', '\\b(?:EQUIPMENT FUELS|HEATING FUEL|DIESEL-GENERATOR|FUEL FOR GENERATION|WATERCRAFT FUEL)\\b', 'Fuel', '22', '9224'),
 ('legal', '\\b(?:LEGAL.*SERV\\w*|ACCOUNTING|AUDIT.*SERV\\w*|ENGINEER/ARCHITECT|TRANSLATION|INTERPRETATION|IT CONSULTANT|PROFESSIONAL SERVICES)\\b', 'Professional services', '17', '8860'),
 ('travel', '\\b(?:OUT.OF.STATE TRAVEL|IN.STATE TRAVEL|AIRLINES?|AIRWAYS|AIR CANADA|LODGING|HOTELS|^TRAVEL$|ACCOMMODATION)\\b', 'Travel', '24a', '9200'),
 ('meals', '\\b(?:EATING PLACES|FAST FOOD RESTAURANTS|^CATERERS$|RESTAURANTS?)\\b', 'Dining & coffee', '24b', '8523'),
 ('advertising', '\\bADVERTIS\\w*\\b', 'U', '8', '8521'),
 ('freight', '\\b(?:FREIGHT|COURIER)\\b', 'U', '27b', '9275'),
 ('equipment-rent', '\\b(?:OFFICE EQUIP LEASE/RENTAL|VEHICLE.*RENTAL|MACHINERY.*RENTAL|EQUIPMENT RENTAL)\\b', 'U', '20a', '9270'),
 ('premises-rent', '\\b(?:RENT.*(OFFICE SPACE|BUILDING|PREMISES)|OFFICE SPACE.*RENT)\\b', 'Housing', '20b', '8910'),
 ('property-tax', '\\b(?:^PROPERTY TAX(?:ES)?)\\b', 'Government & taxes', '23', '9180'),
 ('bank', '\\b(?:BANK.*(FEES?|CHARGES?)|BANKING.*FEES?)\\b', 'Fees & interest', '27b', '8710'),
 ('supplies', '\\b(?:^MATERIALS AND SUPPLIES$|^GENERAL OFFICE SUPPLIES$|^MEDICAL SUPPLIES$|^CLEANING SUPPLIES$|^JANITORIAL SUPPLIES$|^PREMISES REPAIR/MAINT SUPPLIES$)\\b', 'Shopping & retail', '22', '9270'),
]
def authored(label):
 up=label.upper()
 for rule,pat,g,s,t in RULES:
  if re.search(pat,up): return dict(guide23=g,schedc=s,t2125=t,rule_id=rule)
 return dict(guide23='U',schedc='U',t2125='U',rule_id='ambiguous-default')

def build_maps():
 old=Path('experiments/public_ledgers/label_map.yaml'); frozen=yaml.safe_load(old.read_text(encoding='utf-8'))
 comp=lambda s:re.sub('[^A-Z0-9]','',s.upper())
 legacy={comp(l):c for c,ls in frozen['categories'].items() for l in ls}
 for source,native in [('delaware','delaware-mcc'),('dc','dc-mcc'),('ct','ct-expcat'),('la','la-exptype'),('toronto','toronto-gl')]:
  counts=json.loads((TAX/(source+'-counts.json')).read_text(encoding='utf-8'))
  cats(native+'-v1',[(f'{native}:{i:04}',l,'Native source accounting label; purpose may be ambiguous.') for i,l in enumerate(sorted(counts),1)],sealed_unseen=source=='toronto',training_allowed=source!='toronto')
  entries={}
  for label in sorted(counts):
   e=authored(label)
   if source in ('delaware','dc'): e['guide23']=legacy.get(comp(label),'U');e['guide_rule_id']='public-map-1'
   entries[label]=e
  dump(HERE/(source+'-v1.yaml'),dict(version=source+'-map-v1',status='draft_pending_Opus_audit',native_taxonomy=native+'-v1',targets=['guide23-v1','schedc-v1','t2125-v1'],unmappable='U',sealed_unseen=source=='toronto',entries=entries,family_overrides=[],legacy_guide23=dict(path='experiments/public_ledgers/label_map.yaml',sha256=hashlib.sha256(old.read_bytes()).hexdigest(),version='public-map-1') if source in ('delaware','dc') else None))
if __name__=='__main__':build_maps()
