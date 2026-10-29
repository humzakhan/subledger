import v33_review_sample as sample
from v33_deadline_build import ROOT
sample.ROOT=ROOT
sample.BASE=ROOT
result=sample.review_and_lengths()
p=ROOT/'reports/review_sample.md'
s=p.read_text().replace('# v3.3 pilot fixed-seed LLM review sample','# v3.3 full fixed-seed LLM review sample')
p.write_text(s)
print(result[0],flush=True)
