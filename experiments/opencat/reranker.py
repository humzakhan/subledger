"""Frozen Qwen3 reranker formatting and final-position yes/no scoring."""
from typing import Any

PREFIX = '<|im_start|>system\nJudge whether the Document meets the requirements based on the Query and the Instruct provided. Note that the answer can only be "yes" or "no".<|im_end|>\n<|im_start|>user\n'
SUFFIX = '<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n'

INSTRUCTION = 'Given a business transaction, judge whether the category fits it'

def prompt(ep: dict, cat: dict, orientation: str = 'A', *, transaction: str | None = None) -> str:
    if orientation not in ('A','B'): raise ValueError('Unknown orientation')
    from experiments.opencat.baselines.common import query
    if transaction is None: transaction=query(ep)
    category=f"{cat['label']}: {cat['description']}"
    q,d=(transaction,category) if orientation=='A' else (category,transaction)
    return PREFIX+f"<Instruct>: {INSTRUCTION}\n<Query>: {q}\n<Document>: {d}"+SUFFIX

def encode(tok: Any, texts: list[str], max_length: int = 512) -> Any:
    pre=tok.encode(PREFIX,add_special_tokens=False); suf=tok.encode(SUFFIX,add_special_tokens=False)
    if max_length<=len(pre)+len(suf): raise ValueError('Sequence budget too small')
    if any(not t.startswith(PREFIX) or not t.endswith(SUFFIX) for t in texts): raise ValueError('Prompt contract mismatch')
    body=[t[len(PREFIX):-len(SUFFIX)] for t in texts]
    ids=tok(body,truncation=True,max_length=max_length-len(pre)-len(suf),add_special_tokens=False)['input_ids']
    return tok.pad({'input_ids':[pre+x+suf for x in ids]},padding=True,return_tensors='pt')

def probabilities(logits: Any, no: int, yes: int) -> Any:
    return logits[:,[no,yes]].float().log_softmax(dim=1)[:,1].exp()
