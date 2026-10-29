"""Compare Together preview token IDs with pinned CPU tokenizer, without a server."""
import json
import sys
import urllib.request
from pilot import RUN, TOKENIZER
from finlab.train import together as t
from transformers import AutoTokenizer

tok = AutoTokenizer.from_pretrained(TOKENIZER, local_files_only=True)
# Standard GPT-2 byte decoder.
bs = list(range(33,127))+list(range(161,173))+list(range(174,256)); cs=bs[:]; n=0
for b in range(256):
    if b not in bs:
        bs.append(b); cs.append(256+n); n+=1
decoder = dict(zip(map(chr,cs),bs))
def decode(tokens):
    return b''.join(x.encode() if x.startswith('<') and x.endswith('>') else bytes(decoder[c] for c in x) for x in tokens).decode('utf8')

checks=[]
for split in ('train','val'):
    preview=t.read(RUN/f'preview-{split}.json')
    for i,row in enumerate(preview['rows']):
        text=decode(row['tokens'])
        ids=tok.encode(text,add_special_tokens=False)
        spans=row['trained_spans']
        start=spans[0][0]
        prefix=decode(row['tokens'][:start])
        checks.append(dict(split=split,row=i,token_ids_equal=ids==row['input_ids'],
            assistant_only=len(spans)==1 and prefix.endswith('<|im_start|>assistant\n<think>'),
            preview_sha256=t.digest(RUN/f'preview-{split}.json')))
result={'verified':len(checks)==6 and all(c['token_ids_equal'] and c['assistant_only'] for c in checks),'checks':checks}
t.write(RUN/'preview-parity.json',result)
print(json.dumps(result))

if '--server' in sys.argv:
    def post(route, body):
        request=urllib.request.Request('http://127.0.0.1:18081/'+route,data=json.dumps(body).encode(),headers={'Content-Type':'application/json'})
        with urllib.request.urlopen(request,timeout=120) as response:
            return json.load(response)
    checks=[]
    for split in ('train','val'):
        for i,row in enumerate(t.read(RUN/f'preview-{split}.json')['rows']):
            ids=post('tokenize',dict(content=decode(row['tokens']),add_special=False,parse_special=True))['tokens']
            start=row['trained_spans'][0][0]
            before=decode(row['tokens'][:start]); messages=[]
            for part in before.split('<|im_start|>')[1:]:
                role,body=part.split('\n',1)
                if role!='assistant': messages.append(dict(role=role,content=body.split('<|im_end|>')[0]))
            rendered=post('apply-template',dict(messages=messages,add_generation_prompt=True,chat_template_kwargs={'enable_thinking':False}))['prompt']
            checks.append(dict(split=split,row=i,token_ids_equal=ids==row['input_ids'],prefix_equal=rendered==before+'\n\n</think>\n\n'))
    result=dict(verified=all(c['token_ids_equal'] and c['prefix_equal'] for c in checks),checks=checks)
    t.write(RUN/'gguf-preview-parity.json',result)
    print(json.dumps(result))
