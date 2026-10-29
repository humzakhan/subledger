"""Enforce the 19:45 Toronto process-group cutoff, then export gated batches."""
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
import json,os,signal,subprocess,sys,time
from release import FULL,export,dump


def main() -> None:
    from build import ROOT
    from batch import source_snapshot
    pilot=json.loads((ROOT/'reports/pilot.json').read_text())
    if pilot['violation_count'] or not pilot.get('strict_row_local') or pilot['statements']!=300: raise ValueError('corrected pilot gate required')
    if pilot['source_sha256']!=source_snapshot(): raise ValueError('source changed after corrected pilot audit')
    if not (ROOT/'reports/review_sample.md').is_file(): raise ValueError('pilot review sample required')
    now=datetime.now(ZoneInfo('America/Toronto'))
    deadline=now.replace(hour=19,minute=45,second=0,microsecond=0)
    seconds=max(0,(deadline-now).total_seconds())
    stopped=False
    if seconds:
        process=subprocess.Popen([sys.executable,'-u',str(Path(__file__).with_name('batch.py'))],start_new_session=True)
        try: code=process.wait(timeout=seconds)
        except subprocess.TimeoutExpired:
            stopped=True
            os.killpg(process.pid,signal.SIGTERM)
            try: process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid,signal.SIGKILL); process.wait()
            code=process.returncode
        # Terminate any remaining owned worker descendants at the cutoff too.
        if stopped:
            try: os.killpg(process.pid,signal.SIGKILL)
            except ProcessLookupError: pass
    else: code=None; stopped=True
    report=export(FULL)
    batches=[{'batch':p.name,**json.loads((p/'reports/pilot.json').read_text())} for p in sorted((FULL/'batches').glob('[0-9][0-9][0-9]'))]
    dump(FULL/'reports/final.json',{'batches':batches,'statements':sum(b['statements'] for b in batches),
         'examples':sum(b['examples'] for b in batches),'deadline_stop':stopped,'batch_process_exit':code,
         'export':report,'status':'pending_independent_review','finished_local':datetime.now(ZoneInfo('America/Toronto')).isoformat()})
    print(json.dumps({'finalized':str(FULL/'reports/final.json'),'statements':sum(b['statements'] for b in batches)}),flush=True)

if __name__=='__main__': main()
