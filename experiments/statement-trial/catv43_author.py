"""One-time authoring adapter; run before the build, never over final sources."""
from pathlib import Path

HERE=Path(__file__).resolve().parent
for module in ('common','build','baselines','diagnostics','direct_identity','audit','report','local_pipeline'):
    text=(HERE/f'catv42_{module}.py').read_text(encoding='utf-8')
    text=text.replace('catv42','catv43').replace('categorizer-v4.2','categorizer-v4.3').replace('202610276','202610277')
    if module=='common':
        text=text.replace("V41=DATA/", "V42=DATA/'synthetic/categorizer-v4.2'\nV41=DATA/")
        text=text.replace("name=repair(p['name']);local=p['city']+' '+p['region']", "name=clean_name(repair(p['name']));local=p['city']+' '+p['region']")
        text=text.replace("display=display[:22 if i==2 else 25]", "display=token_truncate(display,22 if i==2 else 25)")
        text=text.replace("text=wrapper+proc+display+suffix+locality", "text=wrapper+proc+display+suffix+(' |'+locality if locality else '')")
        text=text.replace("    return events", "    for r in events:apply_amount(r,p,ranges)\n    return events")
        text=text.replace("    return r\n", "    apply_amount(r,p,ranges)\n    return r\n")
        text+='\nfrom catv43_rules import clean_name,token_truncate\nfrom catv43_amounts import apply_amount\n'
    if module=='report':
        text=text.replace("(V41/'reports/baselines.json')", "(V42/'reports/baselines.json')").replace("(V41/'reports/lookup.json')", "(V42/'reports/lookup.json')")
        text=text.replace("('v41',old),('v42',new)", "('v42',old),('v43',new)")
        text=text.replace("scores('v41')", "scores('v42')").replace("scores('v42')} |", "scores('v43')} |")
        text=text.replace('v4.1 L3 row / macro / L2 row | v4.2', 'v4.2 L3 row / macro / L2 row | v4.3')
        text=text.replace('<=5% wrong','<=3% wrong')
    if module=='local_pipeline':
        # A concurrent sibling is building the LLM dataset: serialize our heavy jobs.
        text=text.replace("with ThreadPoolExecutor(max_workers=2) as pool:\n        jobs=[pool.submit(measurements),pool.submit(run,'catv43_baselines')]\n        for job in jobs:job.result()", "measurements()\n    run('catv43_baselines')")
    (HERE/f'catv43_{module}.py').write_text(text,encoding='utf-8',newline='\n')
