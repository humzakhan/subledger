"""One-time v4.4 adapter; existing v4.3 files and data are read-only inputs."""
from pathlib import Path

HERE=Path(__file__).resolve().parent

def main() -> None:
    for name in ('common','amounts','build','diagnostics','audit','extra_audit','baselines','direct_identity','report','preflight'):
        target=HERE/f'catv44_{name}.py'
        if target.exists():raise FileExistsError(target)
        text=(HERE/f'catv43_{name}.py').read_text(encoding='utf-8')
        text=text.replace('catv43','catv44').replace('categorizer-v4.3','categorizer-v4.4').replace('v4.3','v4.4').replace('202610277','202610278')
        if name=='common':
            text=text.replace("V42=DATA/'synthetic/categorizer-v4.2'", "V42=DATA/'synthetic/categorizer-v4.3'")
            # Keep sourced v4.3 marker for inherited authored subscription rows.
            text=text.replace('authored_sourced_subscription_provider_v44','authored_sourced_subscription_provider_v43')
            text=text.replace("    for r in events:apply_amount(r,p,ranges)", "    for r in events:apply_amount(r,p,ranges)")
            text=text.replace("if i in (2,3):display=token_truncate(display,22 if i==2 else 25)","if i in (2,3) and not p.get('brand_display'):display=token_truncate(display,22 if i==2 else 25)")
            text=text.replace("    return events\n", "    for r in events:\n        r.update(brand_region_id=p.get('brand_region_id'),l3_contract=p.get('l3_contract'),name_subtype=p.get('name_subtype'))\n    return events\n")
        if name=='amounts':
            text=text.replace('def apply_amount(', 'def inherited_apply_amount(')
            text=text.replace('authored_sourced_subscription_provider_v44','authored_sourced_subscription_provider_v43')
        if name=='extra_audit':
            text=text.replace("if profile in (2,3):","if profile in (2,3) and not p.get('brand_display'):")
        if name=='report':
            text=text.replace("'v42'","'v43'").replace("'v43',new","'v44',new").replace("scores('v43')", "scores('v44')").replace("scores('v42')", "scores('v43')")
            text=text.replace('v4.2 L3 row / macro; L2 row / macro | v4.4', 'v4.3 L3 row / macro; L2 row / macro | v4.4')
            text=text.replace("'target':'<=3% wrong in independent 300 merchant row review'", "'target':'<=2% WRONG and <=3% MINOR in independent 300 merchant row review'")
        target.write_text(text,encoding='utf-8')

if __name__=='__main__':main()
