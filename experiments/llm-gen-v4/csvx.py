"""Bank-style CSV dialects: one date convention and separate sign/magnitude."""
import csv
import io

COLUMNS=('date','posting_date','description','sign','amount')

def render(fields: dict, dialect: int) -> tuple[str, dict]:
    out=io.StringIO(newline=''); writer=csv.writer(out,delimiter=(',', ';', '\t')[dialect%3],lineterminator='\n')
    manifest={}
    def emit(key):
        value=fields[key]; manifest[key]={'value':value,'literal':value}; return value
    writer.writerow(['FICTIONAL STATEMENT','Dates: YYYY-MM-DD','Separate balance-effect sign and unsigned magnitude'])
    for k in ('institution','language','country'): writer.writerow([k,emit(k)])
    for a in sorted({k.split('.')[1] for k in fields if k.startswith('accounts.')}):
        p=f'accounts.{a}.'
        writer.writerow(['Account',emit(p+'account')])
        for k,value in fields.items():
            if k.startswith(p) and '.transactions.' not in k and k!=p+'account' and not k.endswith('daily_rate') and value is not None:
                writer.writerow([k.split('.')[-1],emit(k)])
        writer.writerow(COLUMNS)
        ids=sorted({int(k.split('.')[3]) for k in fields if k.startswith(p+'transactions.')})
        for t in ids: writer.writerow([emit(p+f'transactions.{t}.'+c) for c in COLUMNS])
    return out.getvalue(),manifest

def continuation(text: str, dialect: int, count: int) -> str:
    rows=list(csv.reader(io.StringIO(text),delimiter=(',', ';', '\t')[dialect%3]))
    transactions=[row for row in rows if row and len(row[0])==10 and row[0][4:5]=='-' and row[0][7:8]=='-']
    out=io.StringIO(newline=''); writer=csv.writer(out,delimiter=(',', ';', '\t')[dialect%3],lineterminator='\n')
    writer.writerow(COLUMNS); writer.writerows(transactions[-count:])
    return out.getvalue()
