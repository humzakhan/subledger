"""Sequential local work; stop on material errors, never silently accept failures."""
from pathlib import Path
import subprocess,sys,os,select,json,signal,time
HERE=Path(__file__).resolve().parent
OUT=Path('/mnt/f/projects/finance-models-data/synthetic/categorizer-v4.6')
def run(name: str,*args: str) -> None:
    print('START46',name,flush=True)
    subprocess.run([sys.executable,'-u',str(HERE/f'catv46_{name}.py'),*args],check=True,cwd=HERE)
    print('DONE46',name,flush=True)
def stop_server() -> None:
    p=json.loads((OUT/'audit/server_pid.json').read_text())['pid']
    try:
        fd=os.pidfd_open(p);os.kill(p,signal.SIGTERM);select.select([fd],[],[],30);os.close(fd)
    except ProcessLookupError:pass
def main() -> None:
    for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[key]='4'
    if len(sys.argv)>1 and sys.argv[1].isdigit():
        fd=os.pidfd_open(int(sys.argv[1]));select.select([fd],[],[]);os.close(fd)
    if '--cpu' not in sys.argv and '--readback' not in sys.argv and '--review-only' not in sys.argv:
        run('llm','--prefix','--compact')
        stop_server()
        run('freeze')
    stages=('diagnostics','audit','extra_audit','new_gates','metadata','gates')
    if '--readback' not in sys.argv:stages=('build',*stages)
    if '--review-only' in sys.argv:stages=()
    for name in stages:
        run(name)
    failures=json.loads((OUT/'reports/v46_gates.json').read_text())
    if any(not g['pass'] for g in failures['gates'].values()):raise ValueError('v4.6 structural gates failed; no fit')
    if '--review-only' not in sys.argv:run('baselines');run('regression')
    server=subprocess.Popen([sys.executable,str(HERE/'catv46_server.py')])
    try:
        import urllib.request
        deadline=time.monotonic()+180
        while True:
            try:
                with urllib.request.urlopen('http://127.0.0.1:8145/health',timeout=2) as response:
                    if response.status==200:break
            except OSError:
                if time.monotonic()>deadline:raise TimeoutError('own Q6 server startup')
                time.sleep(1)
        run('q6_local')
    finally:stop_server();server.wait(timeout=30)
    run('report')
    print('MEASUREMENTS FINISHED; publication still required.',flush=True)
if __name__=='__main__':main()
