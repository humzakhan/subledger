"""Package the interim rc2.1 release at private/lab/models/rc2.1/ (NOT models/final/, which stays rc2). Counts and hashes only.

  python experiments/fresh/package_rc21.py

rc2.1 = rc2 household categorizer + H0 harness (memory provenance, confirmed-only calibration) + H3 local 9B reranker (suggest-only), as decided
at checkpoint B (planning/plans/2026-11-15-rc3-v3.md section 9). The folder holds COPIES of the final household/matcher/business model files (their
hashes must equal FINAL.json), the frozen H3 assets, README.txt and RC21.json (FINAL.json style: sha256 and size of every file, plus the 9B GGUF and
llama-server by path and sha256, the replay inputs, the git blob and sha256 of every pinned rc3 module, and the confirm-03 ticket sha256).
Refuses when the folder exists, FINAL.json does not verify, the rc3 module blobs differ from the ticket, or the frozen H3 hashes differ.
The replay re-fits the rc2 A0p recipe each month (it does not load household-cat-rc2/model.pkl); the pickle is packaged because the fresh scorer
also reports the frozen-model cold-start numbers, and so the three models travel together.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys

from common import EXPECTED_MODELS, REPO, fail, git_blob, roots, sha_file, utc, verify_final, write_once

TICKET = 'private/lab/rc3/tickets/03-assembled.json'
TICKET_SHA = '358b1e6589125565d46a03e650cf609be2c7e71fa3f0f449eeca70113dcaccf9'
RC3_MODULES = ('experiments/rc3/harness.py', 'experiments/rc3/candidates.py', 'experiments/rc3/rerank.py', 'experiments/rc3/build_chain_list.py')
EXTERNAL = {'qwen3.5-9b-Q4_K_M.gguf': 'models/qwen3.5-9b/Qwen3.5-9B-Q4_K_M.gguf',
            'llama-server-b11972.exe': 'runtime/llama.cpp/b11972/llama-server.exe'}
REPLAY_INPUTS = {'rc3-pool.jsonl': 'private/lab/rc3/pool.jsonl', 'rc3-split.json': 'private/lab/rc3/split.json',
                 'rc1-household_rows.jsonl': 'private/lab/release/rc1/categorizer/household_rows.jsonl',
                 'rc2-places-feat.jsonl': 'private/lab/release/rc2/places-feat.jsonl', 'rc2-v7-text.jsonl': 'private/lab/release/rc2/v7-text.jsonl',
                 'v6-pilot50k-m2-rows.jsonl': 'v6/pilot50k-m2/rows.jsonl'}
README = """rc2.1 (interim) = rc2 household categorizer + H0 harness + H3 9B reranker (suggest-only). The default final models stay in ../final/ (rc2).
Contents: household-cat-rc2, matcher-rc2, business-cat-rc1 (copies of final, same sha256), h3-rerank (frozen prompt v2, brand chain list, category guide,
H3 freeze record). RC21.json pins every file, the 9B GGUF and llama-server (by path under the data root), the replay inputs, the git blobs of the rc3
modules and the confirm-03 ticket. H0 and H3 are code, not weights: experiments/rc3/{harness,candidates,rerank}.py. Replace nothing here; a new
release gets a new folder. Never train into this folder.
"""


def info(path: Path) -> dict:
    return {'bytes': path.stat().st_size, 'sha256': sha_file(path)}


def lock(path: Path) -> None:
    os.chmod(path, stat.S_IREAD)


def main() -> int:
    dest = None
    created = False
    try:
        data, _real, lab = roots()
        dest = lab / 'models' / 'rc2.1'
        if dest.exists():
            raise FileExistsError('rc21_exists')
        final_dir = lab / 'models' / 'final'
        final = verify_final(final_dir)
        head = subprocess.run(['git', 'rev-parse', 'HEAD'], capture_output=True, text=True, check=True, cwd=REPO).stdout.strip()
        ticket = json.loads((data / TICKET).read_text(encoding='utf-8'))
        if sha_file(data / TICKET) != TICKET_SHA:
            raise ValueError('ticket_sha')
        blobs = {f'experiments/rc3/{n}': b for n, b in ticket['blobs'].items()}
        modules = {}
        for rel in RC3_MODULES:
            blob = git_blob(REPO / rel)
            if rel in blobs and blobs[rel] != blob:
                raise ValueError('module_differs_from_ticket')
            modules[rel] = {'git_blob': blob, 'sha256': sha_file(REPO / rel)}
        if {k: v['git_blob'] for k, v in modules.items() if k in blobs} != blobs:
            raise ValueError('module_blobs')
        sys.path.insert(0, str(REPO / 'experiments' / 'rc3'))
        import rerank as rr  # noqa: PLC0415 - heavy import, only here
        if rr.prompt_sha('v2') != rr.FROZEN_PROMPT_SHA or sha_file(rr.CHAIN) != rr.FROZEN_CHAIN_SHA:
            raise ValueError('frozen_h3')
        if sha_file(rr.GUIDE) != ticket['category_guide_sha256']:
            raise ValueError('frozen_h3')

        dest.mkdir(parents=True)
        created = True
        models: dict = {}
        for name in EXPECTED_MODELS:
            folder = dest / name
            folder.mkdir()
            files = {}
            for fname, meta in final['models'][name]['files'].items():
                shutil.copy2(final_dir / name / fname, folder / fname)
                files[fname] = info(folder / fname)
                if files[fname] != meta:
                    raise ValueError('copy_differs_from_final')
            models[name] = {**{k: v for k, v in final['models'][name].items() if k != 'files'}, 'files': files}
        h3 = dest / 'h3-rerank'
        h3.mkdir()
        prompt = {'schema': 'h3-prompt-1', 'prompt': 'v2', 'prompt_sha256': rr.FROZEN_PROMPT_SHA, 'system': rr.SYSTEM['v2'], 'user': rr.USER['v2'],
                  'settings': rr.SETTINGS['v2'], 'model': rr.MODEL.name,
                  'llama_server': {'version': 'b11972', 'args': ['-c', '8192', '-ngl', '99', '--host', '127.0.0.1', '--parallel', '1', '-t', '12',
                                                                  '--jinja', '--no-warmup'], 'note': 'descriptive; rerank.Server is the executed truth'},
                  'candidate_list': 'candidates.build_list: memory labels, rc2 month-model top-10, chain-list brand prior (2 slots reserved), cap 10'}
        (h3 / 'prompt-v2.json').write_text(json.dumps(prompt, indent=1, sort_keys=True) + '\n', encoding='utf-8')
        shutil.copy2(rr.CHAIN, h3 / 'chain_list.jsonl')
        shutil.copy2(rr.GUIDE, h3 / 'category-guide.md')
        shutil.copy2(rr.H3 / 'freeze.json', h3 / 'h3-freeze.json')
        models['h3-rerank'] = {'build_commit': head, 'files': {p.name: info(p) for p in sorted(h3.iterdir())},
                               'source_path': 'experiments/rc3/chain_list.jsonl + docs/category-guide.md + private/lab/rc3/h3/freeze.json',
                               'source_release': 'rc3-h3-v2'}
        external = {name: {'path': rel, **info(data / rel)} for name, rel in EXTERNAL.items()}
        replay_inputs = {name: {'path': rel, **info(data / rel)} for name, rel in REPLAY_INPUTS.items()}
        release = {
            'schema': 'rc21-models-1', 'release': 'rc2.1', 'date': utc()[:10], 'code_commit_at_registration': head,
            'composition': 'rc2 household categorizer + H0 harness (provenance memory, confirmed-only calibration) + H3 9B reranker, suggest-only',
            'decision': 'checkpoint B, planning/plans/2026-11-15-rc3-v3.md section 9: interim release, not rc3; models/final stays rc2',
            'models': models, 'external': external, 'replay_inputs': replay_inputs, 'repo_modules': modules,
            'ticket': {'path': TICKET, 'sha256': TICKET_SHA, 'stage': ticket['stage'],
                       'confirm_use': '2 of 6 (the ticket label says 3 of 6; ticket 02 was never spent)'},
            'settings': {'harness': 'H0 (Chain h0=True) full-timeline warm replay, rc2 A0p, harness.SEED 20261114', 'reranker': 'Qwen3.5-9B Q4_K_M, '
                         'llama.cpp b11972, temperature 0, seed 0, thinking off, max 8 tokens, prompt v2', 'suggest_only': True},
            'rule': 'Never train into this folder; a new release gets a new folder. models/final/ is unchanged (rc2).',
            'sibling': 'private/lab/models/final/FINAL.json'}
        write_once(dest / 'RC21.json', release)
        (dest / 'README.txt').write_text(README, encoding='utf-8')
        for path in dest.rglob('*'):
            if path.is_file():
                lock(path)
        print(json.dumps({'rc21_json_sha256': sha_file(dest / 'RC21.json'), 'files': sum(len(m['files']) for m in models.values()),
                          'external': {k: v['sha256'][:8] for k, v in external.items()}}))
        return 0
    except SystemExit:
        raise
    except BaseException as error:  # noqa: BLE001 - class name only
        if created and dest is not None:
            shutil.rmtree(dest, ignore_errors=True)  # nothing is locked before the last step
        return fail('rc21 package', error)


if __name__ == '__main__':
    raise SystemExit(main())
