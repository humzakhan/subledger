"""Versioned local training recipes and evaluation integration."""
from __future__ import annotations
import hashlib
import json
import math
import subprocess
import time
import tempfile
from pathlib import Path
from uuid import uuid4
from typing import Any
from finlab.lab.data import Registry, canonical, digest, metadata, leakage, sample
from finlab.lab.paths import check_path, lab_root, real_root
from finlab.lab.ledger import append
from finlab.lab.evaluate.io import Inputs, ledgers, statement
from finlab.lab.evaluate import adapters
from finlab.lab.evaluate.metrics import summarize
from finlab.lab.evaluate.runner import evaluate
from .trainers import Trainer, REPO, matcher_contract

MAX_ROWS = 100000

def load_recipe(path: Path) -> dict:
    r = metadata(path)
    if not isinstance(r,dict) or r.get('component') not in {'categorizer','matcher'}:
        raise ValueError('recipe_component')
    if r.get('trainer') not in ({'tfidf','e5'} if r['component']=='categorizer' else {'lightgbm'}):
        raise ValueError('recipe_trainer')
    if not isinstance(r.get('sources'),list) or not 1 <= len(r['sources']) <= 20:
        raise ValueError('recipe_sources')
    for source in r['sources']:
        if not isinstance(source,dict) or not all(isinstance(source.get(k),str) for k in ('name','version')):
            raise ValueError('source_contract')
        w = source.get('weight',1)
        if type(w) not in (int,float) or not math.isfinite(w) or w <= 0:
            raise ValueError('source_weight')
    n = r.get('sample_size','tiny')
    if not (type(n) is int and 1 <= n <= MAX_ROWS or n in ('tiny','pilot','full')):
        raise ValueError('recipe_size')
    if type(r.get('seed')) is not int: raise ValueError('recipe_seed')
    params = r.get('hyperparameters',{})
    allowed = {'tfidf':{'C','max_iter','max_features','threshold'},'e5':{'C','max_iter','threshold','encoder_path'},'lightgbm':{'n_estimators','threshold'}}[r['trainer']]
    if not isinstance(params,dict) or set(params)-allowed: raise ValueError('hyperparameters')
    for k,v in params.items():
        if k == 'encoder_path':
            if not check_path(Path(v)).is_dir(): raise ValueError('local_encoder_required')
        elif type(v) not in (int,float) or not math.isfinite(v) or v <= 0 or v > (1 if k=='threshold' else 100000):
            raise ValueError('hyperparameter_range')
    if r['trainer']=='e5' and 'encoder_path' not in params: raise ValueError('local_encoder_required')
    return r

def registry_rows(spec: dict) -> tuple[list[dict], dict, Registry]:
    root = check_path(Path(spec.get('registry',lab_root()/'registry')))
    # Classification comes from the immutable registry manifest, never recipe private.
    from finlab.lab.data import component
    m = metadata(root/'datasets'/component(spec['name'])/(component(spec['version'])+'.json'))
    if type(m.get('fictional')) is not bool: raise ValueError('registry_privacy')
    reg = Registry(root,fictional=m['fictional']); m = reg.show(spec['name'],spec['version'])
    if m['row_count'] > MAX_ROWS: raise ValueError('training_row_limit')
    rows = []
    for row in reg.read(m):
        if len(rows)>=MAX_ROWS: raise ValueError('training_row_limit')
        rows.append(row)
    return rows,m,reg

def normalized(rows: list[dict], m: dict, component: str) -> list[dict]:
    f = m['fields']; result = []
    for r in rows:
        if component == 'categorizer':
            if not m['fictional']:
                if r['gold'] not in adapters.CATEGORIES: raise ValueError('real_category')
                if r.get('tier') not in {'gold','silver'} or r.get('weight') != (1. if r['tier']=='gold' else .3):
                    raise ValueError('tier_contract')
                if r['tier']=='gold' and (r.get('reviewed') not in (True,'yes') or r.get('eval_eligible') is not True):
                    raise ValueError('review_required')
            r = {**r,'txn_id':r[f['row_id']],'statement_id':r[f['group']],'raw_description':r['raw_description'],'gold':r['gold']}
        else:
            if r['label'] not in ('positive','negative'): raise ValueError('pair_label')
            if not m['fictional'] and r.get('reviewed') not in (True,'yes'): raise ValueError('review_required')
            r = {**r,'pair_id':r[f['row_id']]}
        result.append({**r,'id':r[f['row_id']],'group':r[f['group']],'split':r[f['split']]})
    return result

def work_rows(component: str, root: Path, *, inputs: Inputs | None = None) -> tuple[list[dict],dict]:
    inputs = inputs or Inputs(); source = ledgers(root,inputs)
    if component == 'categorizer':
        data = adapters.reviewed(root,source,inputs)
        return [{**r,'id':r['txn_id'],'group':statement(r)} for r in data], inputs.hashes
    pairs = inputs.read(root/'labels/pairs.jsonl','pairs'); by_id = {r['txn_id']:r for r in source}
    def endpoint(r: dict) -> dict:
        return {**r,'source':r['account'],'row_id':r['txn_id'],'descriptor':r['raw_description'],'posting_date':r.get('posted_date'),'transaction_date':r.get('txn_date'),'direction':matcher_contract().direction(r['amount'])}
    # Group all connected statements, as the evaluator does.
    scored = adapters.matcher(root,source,[],inputs)
    return [{**p,'id':p['pair_id'],'group':s['group'],'left':endpoint(by_id[p['txn_a']]),'right':endpoint(by_id[p['txn_b']]),'label':'positive' if p['label'] else 'negative'} for p,s in zip(pairs,scored)],inputs.hashes

def score_rows(component: str, rows: list[dict], model: Trainer, current: Trainer | None = None) -> dict:
    if any(r.get('tier')=='silver' for r in rows): raise ValueError('silver_primary_eval_refused')
    def scored(predictor: Trainer) -> list[dict]:
        predictions = predictor.predict(rows)
        if component == 'categorizer': return adapters.categorizer(rows,predictions)
        return [{**r,'gold':r['label']=='positive','pred':p['label'],'correct':p['label']==(r['label']=='positive'),'attempted':p['label'],'confidence':p['confidence'],'method':'model'} for r,p in zip(rows,predictions)]
    if current is not None:
        baseline = scored(current)
    elif component == 'categorizer':
        baseline = adapters.categorizer(rows,[{'txn_id':k,**v} for k,v in adapters.no_ml(rows).items()])
    else:
        baseline = [{**r,'pred':False,'correct':r['label']=='negative','gold':r['label']=='positive','attempted':False,'confidence':0.,'method':'abstain'} for r in rows]
    return summarize(scored(model),component,baseline)

def file_sha(path: Path) -> str:
    h=hashlib.sha256()
    with path.open('rb') as stream:
        while block := stream.read(1024*1024): h.update(block)
    return h.hexdigest()

def load_model(path: Path) -> tuple[dict, Trainer]:
    import joblib
    m = metadata(check_path(path))
    import re
    if m.get('schema') != 'lab-model-v1' or not re.fullmatch('[0-9a-f]{32}',m.get('run_id','')) or m.get('component') not in {'categorizer','matcher'}:
        raise ValueError('model_manifest_contract')
    if check_path(path.parent) != (lab_root()/'models'/m['run_id']).resolve(): raise ValueError('manifest_root')
    model = check_path(path.parent/'model.joblib')
    if not model.is_relative_to((lab_root()/'models').resolve()): raise ValueError('model_root')
    if file_sha(model) != m['candidate_sha']: raise ValueError('model_hash')
    if m.get('encoder_hashes'):
        encoder=check_path(Path(m['recipe']['hyperparameters']['encoder_path']))
        inventory={str(p.relative_to(encoder)):file_sha(p) for p in sorted(encoder.rglob('*')) if p.is_file()}
        if inventory != m['encoder_hashes']: raise ValueError('encoder_hash_mismatch')
    return m,joblib.load(model) # Locally authored artifacts only; joblib is executable.

def exportable(manifest: dict) -> None:
    if manifest.get('private') is not False: raise PermissionError('private_model_export_refused')

def run(path: Path, *, unmapped: str = 'drop') -> dict:
    r = load_recipe(path); start = time.monotonic(); run_id = uuid4().hex
    directory = check_path(lab_root()/'models'/run_id); directory.mkdir(parents=True)
    entry = {'run_id':run_id,'plan_id':r.get('plan_id'),'recipe_hash':digest(r),'component':r['component'],'n':0,'data_hashes':[],'sample_size':r.get('sample_size','tiny'),'status':'failed','headline':None,'slice_deltas':{}}
    staging_temp = None
    try:
        sources = []; mapping_counts = []
        from .real import map_fictional, real_evaluation
        for spec in r['sources']:
            raw,m,reg = registry_rows(spec); data = normalized(raw,m,r['component'])
            if m.get('split_receipt'):
                data = [x for x in data if x['split']=='real-train']
            if m['fictional'] and r['component']=='categorizer':
                data, count = map_fictional(data, unmapped); mapping_counts.append(count)
            if any(x['split'] not in {'train','real-train'} for x in data): raise ValueError('train_split_required')
            sources.append((spec,data,m,reg))
            if sum(len(source[1]) for source in sources)>MAX_ROWS: raise ValueError('combined_source_row_limit')
        private = any(not m['fictional'] for _,_,m,_ in sources)
        target = r.get('eval_target','real-dev')
        if target == 'real-dev':
            if r['component']=='categorizer':
                from .real import dev_rows
                evaluation,hashes = dev_rows(r.get('real_dataset', {'name':'real-gold-split','version':'v1'}))
            else:
                evaluation,hashes = work_rows(r['component'],check_path(real_root()))
            fictional_eval = False
        else:
            raw,em,_ = registry_rows(target); evaluation = normalized(raw,em,r['component']); hashes={'registry':em['sha256']}; fictional_eval=em['fictional']
            if any(x['split'] not in {'work','dev','real-dev'} for x in evaluation): raise ValueError('eval_split_required')
        if not evaluation: raise ValueError('empty_eval')
        # Common staging registry allows the existing leakage checker to compare
        # different source registries, using every source row before sampling.
        staging_temp = tempfile.TemporaryDirectory(prefix='leakage-',dir=directory)
        staging = Registry(Path(staging_temp.name))
        def register(name: str, data: list[dict]) -> None:
            sha,n = staging.write(iter(data),{'row_id':'id','group':'group','split':'split'})
            staging.save(name,'v1',{'sha256':sha,'row_count':n,'fields':{'row_id':'id','group':'group','split':'split'},'base':{},'patches':[]})
        register('evaluation',evaluation)
        selected=[]; weights=[]; samples=[]
        seen_ids=set(); seen_groups=set()
        for i,(spec,data,m,reg) in enumerate(sources):
            register('source'+str(i),data)
            if not leakage(staging,('source'+str(i),'v1'),('evaluation','v1'))['ok']: raise ValueError('train_eval_leakage')
            ids={x['id'] for x in data}; groups={x['group'] for x in data}
            if ids & seen_ids or groups & seen_groups: raise ValueError('train_source_overlap')
            seen_ids |= ids; seen_groups |= groups
            # Sample the filtered/mapped population, never the source containing dev rows.
            name = 'source'+str(i)
            sm = sample(staging,name,'v1','sample-'+run_id,r.get('sample_size','tiny'),r['seed'],stratify='gold' if r['component']=='categorizer' else 'label')
            samples.append({'sha256':sm['sha256'],'sample':sm['sample']})
            part = list(staging.read(sm))
            selected.extend(part); weights.extend([spec.get('weight',1)*(x.get('weight',1) if not m['fictional'] else 1) for x in part]); entry['data_hashes'].append(m['sha256'])
        if not selected or len(selected)>MAX_ROWS: raise ValueError('training_size')
        entry.update(n=len(selected),private=private,eval_hashes=hashes,sampled_hashes=[s['sha256'] for s in samples])
        if r['trainer']=='e5':
            entry['encoder_hashes']={str(p.relative_to(Path(r['hyperparameters']['encoder_path']))):file_sha(p) for p in sorted(Path(r['hyperparameters']['encoder_path']).rglob('*')) if p.is_file()}
        trainer=Trainer(r['trainer'],r.get('hyperparameters',{}),r['seed']); trainer.fit(selected,weights)
        import joblib
        joblib.dump(trainer,directory/'model.joblib')
        sha=file_sha(directory/'model.joblib')
        if target == 'real-dev' and r['component']=='categorizer':
            report = real_evaluation(evaluation, selected, trainer, hashes)
        elif target == 'real-dev':
            pred=directory/'predictions.jsonl'
            pred.write_bytes(b''.join(canonical(p)+b'\n' for p in trainer.predict(evaluation)))
            report=evaluate('matcher',pred,root=real_root(),out=directory/'evaluation')
        else:
            report={'schema':'lab-evaluate-v1','component':r['component'],'split':'work','fictional':fictional_eval,'input_sha256':hashes,'results':score_rows(r['component'],evaluation,trainer)}
        code = subprocess.check_output(['git','rev-parse','HEAD'],cwd=REPO,text=True).strip()
        manifest={'schema':'lab-model-v1','candidate_sha':sha,'run_id':run_id,'recipe_hash':digest(r),'recipe':r,'data_hashes':entry['data_hashes'],'samples':samples,'mapping':mapping_counts,'effective_weight_sum':sum(weights),'encoder_hashes':entry.get('encoder_hashes',{}),'sample_weights':[s.get('weight',1) for s in r['sources']],'code_version':code,'code_hash':digest({str(p.relative_to(REPO)):file_sha(p) for p in sorted((REPO/'src/finlab/lab').rglob('*.py'))}),'private':private,'component':r['component'],'eval_target':target,'fictional_eval':fictional_eval,'metrics':report,'eval_data_hashes':hashes,'threshold':r.get('hyperparameters',{}).get('threshold',.5)}
        (directory/'manifest.json').write_bytes(canonical(manifest))
        entry['slice_deltas']={k:v.get('candidate_minus_baseline',{}) for k,v in report['results']['slices'].items()}
        headline='accuracy' if r['component']=='categorizer' else 'f1'
        entry.update(status='completed',headline=report['results']['metrics'][headline],error_shapes=report['results']['error_shapes'],metrics=report['results']['metrics'])
        return {'run_id':run_id,'status':'completed','private':private,'headline':entry['headline']}
    finally:
        if staging_temp is not None: staging_temp.cleanup()
        entry['wall_seconds']=time.monotonic()-start
        append(entry)
