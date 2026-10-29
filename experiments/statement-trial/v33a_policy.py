"""v3.3a bounded evidence and conservative descriptor policy."""
from __future__ import annotations
import re,json,unicodedata
from datetime import date,timedelta
from collections import Counter
import v32_descriptors as names
from v33_deadline_labels import LINE,DATE,PRODUCT,MONEY,csv_view,fold,num,NOUNS
from v33_evidence import numeric_date

def words(s):return re.findall(r'[A-Z]+',unicodedata.normalize('NFKD',s.upper()).encode('ascii','ignore').decode())
FULL=set(words(' '.join(names.MERCHANT_STEM_POOL)+' '+' '.join(names.CATEGORY_NAMES.values())+' '+' '.join(str(x) for v in names.VOCAB.values() for x in v)+' '+' '.join(names.gen2.M_ADJ)+' '+' '.join(names.gen2.M_NOUN)))
FULL.update(words('UTILITIES UTILITY ORCHARD COLLECTIVE COFFEE THEATRE THEATER SERVICES MANAGEMENT MONTHLY ACCOUNT FEE ANNUAL FEES INSURANCE GENERAL STORE ATM POS REF PURCHASE WITHDRAWAL DEPOSIT BANK BANQUE VISA MASTERCARD CAD USD MXN JPY JAN FEB MAR APR MAY JUN JUL AUG SEP SEPT OCT NOV DEC JANVIER FEVRIER MARS AVRIL MAI JUIN JUILLET AOUT SEPTEMBRE OCTOBRE NOVEMBRE DECEMBRE ST STN LTD INC CORP CANADA QUEBEC MONTREAL TORONTO HALIFAX WINNIPEG EDMONTON CALGARY VANCOUVER OTTAWA SASKATOON REGINA JOHN JOHNS NORTH SOUTH EAST WEST HARBOUR HARBOR BAY GARDEN GROVE PARK POINT HILL RIDGE LANE CORNER SQUARE SHORE VALLEY CREDIT DEBIT INTEREST PAYMENT PAIEMENT STATEMENT PERSONAL BANKING RELEVE MARGE PREVIOUS BALANCE INTERAC'))
from v33_deadline_policy import ADJ,PLACE
FULL.update(ADJ+PLACE)
FULL.update(words(' '.join(NOUNS)))
FULL.update(words('THANK YOU YOUR PAIE CARTE CARTE DE CREDIT CREDIT CARD FROM TO OWN VERS DEPUIS RECU ENVOYE AVEC POUR PAR ONLINE BILL MANUAL AUTO AUTOMATIC PAYMENT'))
PREFIX={w[:i] for w in FULL if len(w)>=5 for i in range(3,len(w))}-FULL
CITY_PREFIX={c[:i] for c in ('SASKATOON','CALGARY','OTTAWA','HAMILTON','WINNIPEG','EDMONTON','REGINA','TORONTO','VANCOUVER','HALIFAX','MONTREAL','CHARLOTTETOWN','VICTORIA','QUEBEC','MONCTON','FREDERICTON','WHITEHORSE','YELLOWKNIFE','IQALUIT','KINGSTON','LONDON','WATERLOO','MISSISSAUGA','BRAMPTON','BURLINGTON','SURREY','BURNABY','KELOWNA','NANAIMO') for i in range(3,len(c))}
BUSINESS_WORDS=set(words('MARKET COFFEE DINING RETAIL SHOP STORE PHARMACY FUEL SALON ACADEMY THEATRE AIR SERVICES COLLECTIVE SOFTWARE ENERGY REVENUE FOUNDATION HOMES RENTALS PROPERTIES MANAGEMENT ELECTRONICS HARDWARE BISTRO CAFE TRANSIT ADVISORY'))
CATEGORY_START=re.compile(r'^(?:COFFEE|THEATRE|THEATER|COLLECTIVE|RETAIL|MARKET|PHARMACY|FUEL|SOFTWARE|ACADEMY|ADVISORY)\b',re.I)
MISPLACED_ALIAS=re.compile(r'\b(?:COFFEE|THEATRE|THEATER|COLLECTIVE|RETAIL|MARKET|PHARMACY|FUEL|SOFTWARE|ACADEMY|ADVISORY|DINING)\s+(?:'+'|'.join(ADJ)+r')\s+(?:'+'|'.join(PLACE)+r')\b',re.I)
TITLE=re.compile(r'^(?:PERSONAL BANKING STATEMENT|PERSONAL (?:ACCOUNT |LINE OF CREDIT )?STATEMENT|ACCOUNT STATEMENT|CREDIT CARD STATEMENT|RELEV[EÉ] DE (?:MARGE DE CR[EÉ]DIT|CARTE(?: DE CR[EÉ]DIT)?|COMPTE)(?:\s.*)?)$',re.I)
BOILER=re.compile(r'FICTIONAL\s+SAMPLE|NOT\s+(?:A\s+)?BANK|SAMPLE\s*[—–-]',re.I)
QA_LABELS=[('closing balance',r'closing balance|solde (?:de cloture|final)'),('new balance',r'new balance|nouveau solde'),('opening balance',r'opening balance|solde (?:d.ouverture|initial)'),('previous balance',r'previous balance|solde precedent'),('payment total',r'(?:total )?payments?(?: received| and credits)?|paiements?(?: et credits)?'),('credit total',r'(?:total )?credits?|credits? totaux'),('total credits',r'(?:total )?credits?|credits? totaux'),('total debits',r'(?:total )?debits?|debits? totaux'),('purchase total',r'(?:total )?purchases?|achats'),('fee total',r'(?:total )?fees?|frais'),('interest amount',r'interest(?: charged)?|interets?(?: imputes)?'),('minimum payment',r'minimum payment(?: due)?|paiement minimum'),('credit limit',r'credit limit|limite de credit'),('available credit',r'available credit|credit disponible')]

def printed_qa_total(user):
 q=user.split('Extract only this chunk')[0].lower();matches=[]
 for phrase,label in QA_LABELS:
  if phrase not in q:continue
  for ref,text in LINE.findall(user):
   plain=' '.join(words(text)).lower()
   if not re.match(r'^(?:'+label+r')\b',plain):continue
   amounts=[num(m[0]) for m in MONEY.finditer(text)];amounts=[x for x in amounts if x is not None]
   if len(amounts)==1:matches.append((amounts[0],ref))
  break
 if len({v for v,_ in matches})==1:return matches[0]
 return None,None

def bad_descriptor(desc):
 if re.search(r'\bGENERAL STORE\b',desc,re.I):return 'fallback_general_store_suffix'
 if MISPLACED_ALIAS.search(desc):return 'category_before_appended_generated_alias'
 token=words(desc)
 for a,b in zip(token,token[1:]):
  if len(a)>=3 and len(b)>=3 and (a==b or (min(len(a),len(b))/max(len(a),len(b))>=.6 and (a.startswith(b) or b.startswith(a)))):return 'doubled_or_truncated_doubled_token'
 for i,w in enumerate(token):
  # Canadian city abbreviations at a descriptor's end are printed location
  # conventions, distinct from a clipped merchant name or business noun.
  city=(i==len(token)-1 and w in CITY_PREFIX and bool(set(token[:i])&BUSINESS_WORDS))
  if w in PREFIX and not city:return 'truncated_stem_or_suffix'
 stripped=re.sub(r'^(?:(?:WITHDRAWAL|DEPOSIT|PURCHASE|POS|REFUND|RETOUR)\s+)+','',desc,flags=re.I)
 if CATEGORY_START.search(stripped):return 'category_before_merchant_name'
 return None

def input_descriptor_defects(row):
 user=row['messages'][1]['content'];parsed=csv_view(user) if row['input_format']=='csv' else None;bad=set()
 if parsed:
  for _,data,_ in parsed[-1]:
   desc=data.get('description') or data.get('Libellé') or ''
   if issue:=bad_descriptor(desc):bad.add(issue)
 else:
  # Check whole-input fallback/doubling, but apply the merchant-word lexicon
  # to transaction descriptors rather than unrelated address/title headers.
  for _,text in LINE.findall(user):
   issue=bad_descriptor(text)
   if issue in ('fallback_general_store_suffix','doubled_or_truncated_doubled_token'):bad.add(issue)
   if MONEY.search(text) and (DATE.search(text) or re.match(r'^(?:Withdrawal|Deposit|Purchase|Refund|Retour|POS)\b',text,re.I)):
    desc=DATE.sub('',MONEY.sub('',text));desc=re.sub(r'^[\d\s,.;:$()\-]+','',desc)
    if issue:=bad_descriptor(desc):bad.add(issue)
  target=json.loads(row['messages'][-1]['content'])
  for txn in target.get('transactions') or []:
   desc=txn.get('description') or ''
   if desc and fold(desc) in fold(user):
    if issue:=bad_descriptor(desc):bad.add(issue)
 return bad

def convention(user):
 sm=re.search(r'<state>(.*?)</state>',user,re.S);state=json.loads(sm[1]) if sm else {};c=state.get('date_convention');modes=set()
 if 'JJ/MM/AAAA' in user:modes.add('DMY')
 for a,b in re.findall(r'(?<!\d)(\d{1,2})/(\d{1,2})/\d{4}(?!\d)',user):
  if int(a)>12:modes.add('DMY')
  if int(b)>12:modes.add('MDY')
 return next(iter(modes)) if len(modes)==1 else c

def printed_period(user):
 lines=list(dict(LINE.findall(user)).items());c=convention(user);candidates=[];starts=[];ends=[]
 for i,(ref,text) in enumerate(lines):
  matches=list(DATE.finditer(text));norm=fold(text)
  if len(matches)==2:
   between=text[matches[0].end():matches[1].start()].strip()
   explicit=bool(re.fullmatch(r'(?:to|through|au|à|[-–—])',between,re.I))
   labelled=bool(re.search(r'statement period|period(?:e)?\b|période|date range',norm))
   previous=fold(lines[i-1][1]) if i else ''
   labelled=labelled or bool(re.fullmatch(r'(?:statement period|period|période|periode|date range)\s*[:\-]?',previous))
   if not (explicit or labelled):continue
   end=numeric_date(matches[1][0],c);start=numeric_date(matches[0][0],c,None,end)
   if end and not start:start=numeric_date(matches[0][0],c,(date.fromisoformat(end)-timedelta(days=70)).isoformat(),end)
   if start and end and start<=end:candidates.append((start,end,[ref]))
  elif len(matches)==1:
   value=numeric_date(matches[0][0],c)
   if value and re.search(r'period start|start of (?:statement )?period|d[eé]but.*p[eé]riode',norm):starts.append((value,ref))
   if value and re.search(r'period end|end of (?:statement )?period|fin.*p[eé]riode',norm):ends.append((value,ref))
 if len(starts)==len(ends)==1 and starts[0][0]<=ends[0][0]:candidates.append((starts[0][0],ends[0][0],[starts[0][1],ends[0][1]]))
 unique={(a,b) for a,b,_ in candidates}
 if len(unique)==1:return candidates[0]
 return None,None,[]

def printed_product(user):
 lines=dict(LINE.findall(user));titles=[(text.strip(),ref) for ref,text in lines.items() if TITLE.fullmatch(text.strip()) and not BOILER.search(text)]
 if titles:
  # A single repeated title is one printed product; multiple section titles
  # require explicit account attribution and are conservatively excluded later.
  unique={fold(t) for t,_ in titles}
  if len(unique)==1:return titles[0]
 for ref,text in lines.items():
  if BOILER.search(text):continue
  if match:=PRODUCT.search(text):return match[0],ref
 return None,None

def package_uncertain(row,target):
 if row['input_format'] not in ('package','capture'):return set()
 user=row['messages'][1]['content'];bad=set();lines=dict(LINE.findall(user));meta=target['metadata']
 if meta.get('institution') and (BOILER.search(meta['institution']) or fold(meta['institution']) not in fold(user)):bad.add('unsupported_or_boilerplate_institution')
 accounts={t.get('account') for t in target.get('transactions') or [] if t.get('account')}
 accounts.update(s.get('account') for s in target.get('summary') or [] if s.get('account'))
 # Multiple attributed account sections cannot be certified by this patch.
 headers=[t for t in lines.values() if re.search(r'\b(?:account|compte|card number|num[eé]ro)\b',t,re.I) and re.search(r'\d{4}',t)]
 if len(accounts)>1 or len({fold(t) for t in headers})>1:bad.add('unresolved_cross_section_account_attribution')
 if headers and accounts:
  for account in accounts:
   digits=re.sub(r'\D','',account)
   if not digits or not any(digits in re.sub(r'\D','',h) for h in headers):bad.add('account_label_conflicts_with_printed_section')
 for t in target.get('transactions') or []:
  if t.get('amount') is None or not t.get('description') or not t.get('account'):bad.add('unresolved_transaction_amount_description_or_account')
 for s in target.get('summary') or []:
  if s.get('value') is None:bad.add('unresolved_printed_summary_value')
 if target.get('answer') and target['answer'].get('value') is None:bad.add('unresolved_qa_not_safely_certified')
 for s in target.get('summary') or []:
  if s.get('account') is None and headers:bad.add('unresolved_summary_account_attribution')
 return bad

def fix(row):
 user=row['messages'][1]['content'];target=json.loads(row['messages'][-1]['content']);meta=target['metadata'];changed=Counter();start,end,refs=printed_period(user)
 for field,value in [('period_start',start),('period_end',end)]:
  if meta.get(field)!=value:changed['period_fields_repaired']+=1
  meta[field]=value
  target['unresolved']=[u for u in target['unresolved'] if u['field']!='metadata.'+field]
  if value is None:target['unresolved'].append({'field':'metadata.'+field,'reason':'statement_period_not_printed_as_a_range_in_this_input'})
 if refs:meta['evidence_refs']=list(dict.fromkeys(meta['evidence_refs']+refs))
 product,ref=printed_product(user)
 if product:
  if meta.get('product')!=product:changed['product_labels_repaired']+=1
  meta['product']=product;meta['evidence_refs']=list(dict.fromkeys(meta['evidence_refs']+[ref]));target['unresolved']=[u for u in target['unresolved'] if u['field']!='metadata.product']
 if meta.get('institution') and BOILER.search(meta['institution']):
  candidates=[(t,r) for r,t in LINE.findall(user) if not BOILER.search(t) and re.match(r'^(?:BANQUE\s+.+|.+?\bBANK)\b',t,re.I)]
  meta['institution']=candidates[0][0] if len(candidates)==1 else None;changed['boilerplate_institutions_removed']+=1
  if meta['institution'] is None:target['unresolved'].append({'field':'metadata.institution','reason':'institution_not_identified_by_a_non_boilerplate_header'})
 # Bind a financial QA only to one already evidenced printed summary cell.
 if target.get('answer') and target['answer'].get('value') is None:
  q=user.split('Extract only this chunk')[0].lower();keys=[('closing balance','closing'),('new balance','new_balance'),('opening balance','opening'),('previous balance','previous'),('payment total','payments'),('credit total','credits'),('purchase total','purchases'),('fee total','fees'),('interest amount','interest_charged'),('total credits','total_credits'),('total debits','total_debits'),('minimum payment','minimum'),('payment due date','due_date'),('credit limit','credit_limit'),('available credit','available')]
  for phrase,key in keys:
   if phrase not in q:continue
   choices=[s for s in target.get('summary') or [] if s['field']==key and s.get('value') is not None and s.get('evidence_refs')]
   values={s['value'] for s in choices}
   if len(values)==1:target['answer'].update(value=choices[0]['value'],reason=None,evidence_refs=choices[0]['evidence_refs']);changed['qa_totals_repaired']+=1
   break
  if target['answer'].get('value') is None:
   value,ref=printed_qa_total(user)
   if value is not None:target['answer'].update(value=value,reason=None,evidence_refs=[ref]);changed['literal_qa_totals_repaired']+=1
 if target.get('answer') and 'product' in user.split('Extract only this chunk')[0].lower() and product:target['answer'].update(value=product,reason=None,evidence_refs=[ref])
 row['messages'][-1]['content']=json.dumps(target,ensure_ascii=False,separators=(',',':'))
 return target,changed
