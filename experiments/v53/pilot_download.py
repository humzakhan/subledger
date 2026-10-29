"""Download completed pilot through existing ledger; extract only named inert files."""
import shutil
import tarfile
import zstandard
from pilot import RUN
from finlab.train import together as t

def main() -> None:
    for kind in ('adapter','merged'):
        archive=RUN/f'pilot-4b-{kind}.tar.zst'
        if not archive.exists():
            print(t.network('download',RUN,'pilot-4b',True,True,'4',None,kind,False),flush=True)
        destination=RUN/('adapter' if kind=='adapter' else 'merged-meta')
        destination.mkdir(exist_ok=True)
        names=('adapter_config.json','adapter_model.safetensors','config.json','tokenizer.json','tokenizer_config.json','chat_template.jinja','special_tokens_map.json') if kind=='adapter' else ('config.json','tokenizer.json','tokenizer_config.json','chat_template.jinja','model.safetensors.index.json','vocab.json','merges.txt')
        # One streaming pass; archive names never become output paths.
        found=set()
        with archive.open('rb') as raw, zstandard.ZstdDecompressor().stream_reader(raw) as decoded, tarfile.open(fileobj=decoded,mode='r|') as tar:
            for index,member in enumerate(tar):
                t.require(index<10000, 'Too many archive members')
                name=member.name.removeprefix('./')
                if name not in names: continue
                t.require(name not in found and member.isfile() and member.size <= (1_000_000_000 if name.endswith('.safetensors') else 50_000_000), 'Unsafe or oversized member')
                output=destination/name
                t.require(not output.exists(), 'Refuse overwrite during extraction')
                with tar.extractfile(member) as source, output.open('xb') as stream:
                    shutil.copyfileobj(source,stream,length=1024*1024)
                t.require(output.stat().st_size==member.size, 'Incomplete extracted member')
                found.add(name)
        t.require(found==set(names), 'Missing archive metadata')
        t.write(RUN/f'{kind}-extracted.json',{p.name:t.digest(p) for p in destination.iterdir() if p.is_file()})

if __name__=='__main__': main()
