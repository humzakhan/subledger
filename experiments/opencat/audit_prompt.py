import ast,json
from pathlib import Path
from transformers import AutoTokenizer
from experiments.opencat.reranker import PREFIX,SUFFIX,encode,prompt
D=Path('F:/projects/finance-models-data/opencat');p=D/'base/Qwen3-Reranker-0.6B'
card=(p/'README.md').read_text(encoding='utf8')
block=card.split('def format_instruction',1)[1].split('task =',1)[0]
import re
prefix=ast.literal_eval(re.search(r'^prefix = (.+)$',block,re.M).group(1));suffix=ast.literal_eval(re.search(r'^suffix = (.+)$',block,re.M).group(1))
tok=AutoTokenizer.from_pretrained(p,local_files_only=True,padding_side='left')
a=dict(prefix_bytes_equal=prefix.encode()==PREFIX.encode(),suffix_bytes_equal=suffix.encode()==SUFFIX.encode(),no=tok.convert_tokens_to_ids('no'),yes=tok.convert_tokens_to_ids('yes'),no_encoded=tok.encode('no',add_special_tokens=False),yes_encoded=tok.encode('yes',add_special_tokens=False),prefix_ids=tok.encode(PREFIX,add_special_tokens=False),suffix_ids=tok.encode(SUFFIX,add_special_tokens=False),card_sha256=__import__('hashlib').sha256((p/'README.md').read_bytes()).hexdigest())
(D/'s2c-parity/audit.json').write_text(json.dumps(a,indent=2));print(a)
