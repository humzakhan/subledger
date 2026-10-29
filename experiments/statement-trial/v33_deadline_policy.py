"""Final descriptor vocabulary policy, including opaque fused brand stems."""
import re,hashlib
import v32_descriptors as names
from v33_deadline_labels import NOUNS
OPAQUE=sorted({s.upper() for s in names.OPAQUE_BRANDS if len(s)>=7 and re.fullmatch('[A-Z]+',s.upper())},key=len,reverse=True)
PATTERN=re.compile(r'(?<!\w)(?:'+ '|'.join(map(re.escape,OPAQUE))+r')(?!\w)',re.I)
ADJ=('CEDAR','MAPLE','WILLOW','BIRCH','SILVER','HARBOUR','LAKE','NORTH','RIVER','PINE','OAK','ELM')
PLACE=('GROVE','POINT','HILL','SHORE','PARK','SQUARE','VALLEY','RIDGE','GARDEN','LANE','BAY','CORNER')
FINANCIAL=re.compile(r'INTEREST|INT[EÉ]R[EÊ]T|FRAIS|PAYMENT|PAIEMENT|TRANSFER|VIREMENT|PAYROLL|PAIE|SALAR|CHEQUE|CH[EÈ]QUE|CHECK|SERVICE CHARGE|CASH|ATM|INTERAC|PENSION|DIRECT DEPOSIT|RETRAIT GAB|ABONNEMENT|MONTHLY FEE|REVERSAL|BALANCE|SOLDE|DEBIT MEMO',re.I)
def replacement(m):
 n=int.from_bytes(hashlib.sha256(m[0].upper().encode()).digest()[:4],'big')
 return ADJ[n%len(ADJ)]+' '+PLACE[(n//len(ADJ))%len(PLACE)]+' #'+str(1000+n%9000)
def opaque_repair(desc):return PATTERN.sub(replacement,desc)
def bare(desc):
 if not desc or desc.upper().startswith('AMZN MKTP CA*') or FINANCIAL.search(desc):return False
 return len(re.findall('[A-Za-z]{2,}',desc))>=2 and not any(w in desc.upper() for w in NOUNS+('WORKS','SHIELD','ATM','BOOKS','HOTEL','TAXI','INSURANCE','EPICERIE','ÉPICERIE','BOULANGERIE','RESTAURANT','TELECOM','MOBILE','INTERNET'))
