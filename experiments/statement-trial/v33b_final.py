import v33b_build as build
import runpy
from pathlib import Path
build.main()
runpy.run_path(str(Path(__file__).with_name('v33b_complete.py')),run_name='__main__')
