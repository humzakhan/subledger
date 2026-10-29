from v33_deadline_build import ROOT,BASE,dump,sha
from datetime import datetime,timezone
dump(ROOT/'base_reference.json',{'schema':'v33-immutable-base-overlay-1','base_root':'F:/projects/finance-models-data/synthetic/v3.2-full','base_plan_sha256':sha(BASE/'plan.json'),'current_task_directories':['tasks/llm','tasks/matcher'],'source_references_resolve_relative_to_base':True,'media_copied':False,'source_worlds_copied':False,'earlier_pilot_included':False,'created_utc':datetime.now(timezone.utc).isoformat()})
