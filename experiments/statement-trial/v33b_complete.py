from v33b_build import ROOT
from v33_deadline_build import dump
import v33_deadline_audit as inherited
import v33a_gates as previous
import v33b_gates as current
import v33b_finish as finish
inherited.ROOT=ROOT
old=inherited.audit()
previous.ROOT=ROOT
legacy=previous.audit_new()
new=current.audit_new()
old['gates'].update(legacy['gates']);old['gates'].update(new['gates'])
dump(ROOT/'reports/population_gates.json',old)
finish.main()
current.report()
