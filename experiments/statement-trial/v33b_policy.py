"""Three requested v3.3b drop predicates; no relabeling."""
import json,re,unicodedata
from decimal import Decimal
from v33_deadline_labels import LINE,DATE,MONEY,csv_view,num
from v33a_policy import BUSINESS_WORDS,words
STORE=re.compile(r'(?:\b(?:STORE|MAGASIN|SUCCURSALE)\s*(?:#|NO\.?|N[°O])?\s*\d{1,8}\b|#\s*\d{1,8}\b)',re.I)
ALLOW=re.compile(r'\b(?:REFUNDS?|CREDITS?|DEPOSITS?|TRANSFERS?|PAYMENTS?|RETOUR|REMBOURSEMENT|DEPOT|VIREMENT|PAIEMENT)\b',re.I)
NONPURCHASE=re.compile(r'\b(?:PAYROLL|PAIE|SALARY|SALAIRE|PENSION|INTEREST|INTERET|FEES?|FRAIS|CASH|ATM|CHEQUE|CHECK|REVERSAL|CASHBACK|REWARDS?|REMISE)\b',re.I)
PURCHASE=re.compile(r'\b(?:POS|PURCHASE|ACHAT|AMZN|MKTP|SQ|TST)\b|\bWWW\.|\.COM\b',re.I)
ACCOUNT=re.compile(r'(?<!\w)[*Xx\d][*Xx\d -]{2,}[*Xx\d](?!\w)')
def norm(s):return ''.join(words(s))
def two_stores(desc):return len(STORE.findall(desc))>=2

def target_descriptions(target):
 if isinstance(target,dict):
  for k,v in target.items():
   if k in ('description','descriptor') and isinstance(v,str):yield v
   elif isinstance(v,(dict,list)):yield from target_descriptions(v)
 elif isinstance(target,list):
  for v in target:yield from target_descriptions(v)

def header_mismatch(user):
 sm=re.search(r'<state>(.*?)</state>',user,re.S);state=json.loads(sm[1]) if sm else {};carried=state.get('account_section')
 if not carried:return False
 carried=re.sub(r'[^A-Za-z0-9*]','',carried).upper();lines=list(dict(LINE.findall(user)).values())
 for i,text in enumerate(lines):
  detail=bool(re.search(r'\b(?:Details|D[eé]tails)\s*[-–—:]|\bThe Details\b',text,re.I))
  account=bool(re.match(r'^\s*(?:Account|Compte)(?:\s*(?:number|no\.?|n[o°]|#|:))*\s*[-:]*\s*(?=[*Xx\d])',text,re.I))
  if not(detail or account):continue
  candidates=[m[0].strip() for m in ACCOUNT.finditer(text) if len(re.sub(r'\D','',m[0]))>=4]
  if not candidates and i+1<len(lines) and re.fullmatch(r'[\d*Xx -]+',lines[i+1].strip()):candidates=[lines[i+1].strip()]
  for value in candidates:
   key=re.sub(r'[^A-Za-z0-9*]','',value).upper()
   if key!=carried:return True
 return False

def violations(row):
 user=row['messages'][1]['content'];target=json.loads(row['messages'][-1]['content']);bad=set();parsed=csv_view(user) if row['input_format']=='csv' else None
 descriptions=list(target_descriptions(target))
 if parsed:
  keys=parsed[3];single=any(k in keys for k in ('amount','Montant')) and not any(k in keys for k in ('debit','credit','Débit','Crédit'))
  for _,data,_ in parsed[-1]:
   desc=data.get('description') or data.get('Libellé') or '';descriptions.append(desc)
   if single:
    raw=data.get('amount') or data.get('Montant');value=num(raw) if raw else None;plain=' '.join(words(desc))
    purchase=bool(PURCHASE.search(plain) or set(words(desc))&BUSINESS_WORDS or STORE.search(desc))
    if value is not None and Decimal(value)>0 and purchase and not ALLOW.search(plain) and not NONPURCHASE.search(plain):bad.add('positive_purchase_without_credit_marker')
 else:
  lines=list(dict(LINE.findall(user)).values())
  for i,text in enumerate(lines):
   if STORE.search(text):
    descriptions.append(text)
    if i+1<len(lines) and STORE.search(lines[i+1]) and not DATE.search(lines[i+1]) and not MONEY.search(lines[i+1]):descriptions.append(text+' '+lines[i+1])
 if target.get('answer') and 'exact descriptor' in user.split('Extract only this chunk')[0].lower() and isinstance(target['answer'].get('value'),str):descriptions.append(target['answer']['value'])
 if any(two_stores(d) for d in descriptions):bad.add('multiple_store_numbers_in_description')
 if row['input_format'] in ('pdf','package') and header_mismatch(user):bad.add('carried_account_header_mismatch')
 return bad
