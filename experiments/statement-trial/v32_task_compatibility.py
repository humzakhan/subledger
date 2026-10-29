"""Authoring receipt: unchanged LLM/categorizer code, scoped matcher sampling edit."""
from __future__ import annotations
import ast
import hashlib
import json
from pathlib import Path


def main() -> None:
    here = Path(__file__).resolve().parent
    paths = [here / 'pilot_tasks.py', here / 'v32_pilot_tasks.py']
    trees = [ast.parse(p.read_text(encoding='utf-8-sig')) for p in paths]
    old_guard = ast.parse("root.name == 'v3.1-full'", mode='eval').body
    new_guard = ast.parse("root.name in ('v3.1-full', 'v3.2-full')", mode='eval').body
    # Normalize only this exact release-name extension. The guarded provenance
    # predicates and every target/prompt/serialization operation must still match.
    matches = [node for node in ast.walk(trees[1])
               if ast.dump(node) == ast.dump(new_guard)]
    if len(matches) != 1:
        raise ValueError('expected exactly one explicit summary release guard')
    class NormalizeReleaseGuard(ast.NodeTransformer):
        def visit_Compare(self, node: ast.Compare) -> ast.AST:
            return old_guard if ast.dump(node) == ast.dump(new_guard) else self.generic_visit(node)
    trees[1] = NormalizeReleaseGuard().visit(trees[1])
    def projected(tree: ast.Module) -> str:
        return ast.dump(ast.Module(body=[node for node in tree.body
            if not isinstance(node, ast.FunctionDef) or node.name != 'public_matcher_tasks'], type_ignores=[]), include_attributes=False)
    equal = projected(trees[0]) == projected(trees[1])
    report = {'authoring_AST_only': True, 'runtime_validation': False,
              'all_code_except_public_matcher_tasks_and_summary_release_guard_identical': equal,
              'LLM_prompts_serialization_chunking_token_and_target_code_unchanged': equal,
              'source_sha256': {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
              'summary_release_guard': "extend unchanged summary-provenance validation from v3.1-full to v3.2-full",
              'matcher_change': 'eligible-link availability must be >=12; fill legacy per-case sampling shortfalls from the same eligible deduplicated links; no eligibility/negative/PairGuard edits'}
    out = Path('/mnt/f/projects/finance-models-data/synthetic/v3.2-full/reports/task_source_compatibility.json')
    out.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report))
    if not equal:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
