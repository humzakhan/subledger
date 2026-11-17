"""Run from this directory only: prevents implicit checkout synchronization."""
from beam import Image, Pod, Volume

pod = Pod(name='s3b-smoke', gpu='RTX5090', pool='s3b-smoke', cpu=8, memory='24Gi',
    keep_warm_seconds=1200, env={'SOURCE_SHA': 'f1675c3bd1a54cb4fbea3dbf22ec9364a492598c', 'PYTHONIOENCODING': 'utf-8'}, volumes=[Volume(name='s3b-public', mount_path='/volumes/s3b-public')],
    image=Image(python_version='python3.12', python_packages=[
        'torch==2.11.0', 'transformers==5.21.0', 'peft==0.21.3',
        'bitsandbytes==0.50.2', 'pyyaml==6.0.3', 'scipy==1.18.1', 'numpy==2.5.3'],
        commands=['apt-get update && apt-get install -y git']),
    entrypoint=['bash', '-lc', 'cd /volumes/s3b-public && tar xf public-v3.tar && timeout --signal=TERM --kill-after=30s 1200s python code/experiments/opencat/cloud/worker.py'])



