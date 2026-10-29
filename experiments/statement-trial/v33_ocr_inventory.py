import json,sys
from importlib.metadata import version,PackageNotFoundError
result={}
for name in ('rapidocr','onnxruntime-gpu','onnxruntime','pdfplumber','weasyprint'):
 try:result[name]=version(name)
 except PackageNotFoundError:result[name]=None
print(json.dumps({'python':sys.executable,'packages':result}))
