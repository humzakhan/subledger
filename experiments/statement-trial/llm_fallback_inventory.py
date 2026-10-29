"""Syntax and installed API inventory, no model inference."""
import ast
import inspect
from pathlib import Path
from transformers import Qwen3_5ForConditionalGeneration
here=Path(__file__).resolve().parent
for name in ('llm_fallback_setup.py','llm_fallback_run.py'):
    ast.parse((here/name).read_text())
print('API',inspect.signature(Qwen3_5ForConditionalGeneration.forward))
print('SYNTAX OK')
