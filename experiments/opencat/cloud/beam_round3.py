"""Launch only from cloud directory: no checkout-wide sync."""
from beam import Image, Pod, Volume
import os
arm = os.environ.get("ARM", "C")

pod = Pod(name='s3b-r3-'+arm.lower(), gpu=os.environ.get('BEAM_GPU', 'RTX5090'), cpu=2, memory=os.environ.get('BEAM_MEMORY', '8Gi'),
    keep_warm_seconds=int(os.environ.get('POD_SECONDS', '9000')),
    env={'ARM': arm, 'SOURCE_SHA': 'cb1c24f1069792fc9f988b2236153c813a354a06', 'PYTHONIOENCODING': 'utf-8', 'OMP_NUM_THREADS': '2', 'MKL_NUM_THREADS': '2', 'MAX_MINUTES': os.environ.get('MAX_MINUTES', '135')},
    volumes=[Volume(name='s3b-public', mount_path='/volumes/s3b-public')],
    image=Image(python_version='python3.12', python_packages=[
        'torch==2.11.0', 'transformers==5.21.0', 'peft==0.21.3',
        'bitsandbytes==0.50.2', 'pyyaml==6.0.3', 'scipy==1.18.1', 'numpy==2.5.3'],
        commands=['apt-get update && apt-get install -y git']),
    entrypoint=['timeout', '--signal=KILL', os.environ.get('POD_SECONDS', '9000') + 's', 'bash', '-lc',
        'set -e; cd /volumes/s3b-public; ' + ('' if os.environ.get('STAGE') == 'score' else 'python round3_worker.py/round3_worker.py train; ') + 'python round3_worker.py/round3_worker.py score'])


