import v33a_build as build
import v33a_gates as policy
import v33_deadline_audit as inherited
import v33a_finish as finish
from v33a_build import ROOT
from v33_deadline_build import dump
build.main()
policy.filter_remaining()
inherited.ROOT=ROOT
old=inherited.audit()
new=policy.audit_new()
old['gates'].update(new['gates'])
dump(ROOT/'reports/population_gates.json',old)
finish.main()
