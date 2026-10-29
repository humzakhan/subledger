from v33_deadline_build import ROOT,BASE,records,read
for r in records(ROOT/'tasks/llm/train.jsonl'):
 if r['input_format']=='capture':
  obj=read(BASE/'ocr/aligned'/(r['source_sha256']+'.json'));print(obj['metrics']);print({k:v for k,v in obj.items() if isinstance(v,(str,int,float,bool))});break

