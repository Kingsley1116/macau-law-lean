"""Typed Lean source per distinct file, batch checked with Lean --run."""
import hashlib, json, subprocess, os, sys, tempfile, time
from pathlib import Path
from harvest import BASIC,file,LIST
ROOT=Path('.cache/texts')
LEAN=Path('.cache/lean/bin/lean')
os.environ['LEAN_PATH']=str(Path('.lake/build/lib/lean').resolve())
def digest(data):return hashlib.sha256(data).hexdigest()
def code(raw,sha):
    # U+0100..U+01FF needs no Lean escaping.
    mapped=raw.decode('latin1').translate({i:256+i for i in range(256)})
    chunks=',\n'.join('"'+mapped[i:i+16384]+'"' for i in range(0,len(mapped),16384))
    return f'def doc{sha} : MacauLaw.SourceText := ⟨"{sha}", {len(raw)}, #[{chunks}]⟩\n'
def batches(paths):
    batch=[]
    size=0
    for path in paths:
        n=path.stat().st_size
        if batch and (size+n>3000000 or len(batch)>=64):
            yield batch
            batch=[]
            size=0
        batch.append(path)
        size+=n
    if batch: yield batch
def verify(paths):
    docs={}
    for path in paths:
        raw=path.read_bytes()
        sha=digest(raw)
        docs[sha]=(raw,code(raw,sha))
    header='import MacauLaw.SourceText\n'
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        batch=Path(tmp)/'Batch.lean'
        batch.write_text(header+''.join(body for raw,body in docs.values())+
            'def main : IO Unit := MacauLaw.exportTexts #['+','.join('doc'+s for s in docs)+']\n')
        result=subprocess.run([LEAN,'--run',batch],capture_output=True)
        if result.returncode: raise RuntimeError((result.stderr+result.stdout)[:1000])
        pos=0
        for sha,(raw,body) in docs.items():
            end=pos+len(raw)
            restored=result.stdout[pos:end]
            if digest(restored)!=sha or raw!=restored: raise ValueError((sha,pos,result.stdout[:80]))
            pos=end
        if pos!=len(result.stdout): raise ValueError('trailing bytes')
    for sha,(raw,body) in docs.items():
        path=ROOT/(sha+'.lean')
        path.write_text(header+body)
        yield sha,len(raw),digest(path.read_bytes())
def inputs():
    paths=set(LIST.glob('[cp]*[0-9]'))
    paths.update(file(u) for u in BASIC.values())
    paths.update(p for p in Path('.cache/files').glob('*/*') if len(p.name)==64)
    return sorted(paths)
def run(watch=False,force=False):
    ROOT.mkdir(exist_ok=True,parents=True)
    log=ROOT/'pass.tsv'
    stamp=digest(Path('MacauLaw/SourceText.lean').read_bytes()+Path(__file__).read_bytes()+Path('lean-toolchain').read_bytes())
    seen={}
    if log.exists() and not force:
        for row in log.read_text().splitlines():
            sha,n,module,stamp0=row.split('\t')
            path=ROOT/(sha+'.lean')
            if stamp==stamp0 and path.exists() and digest(path.read_bytes())==module: seen[sha]=(n,module)
    checked=set()
    while True:
        pending={}
        for p in inputs():
            if p in checked: continue
            checked.add(p)
            sha=digest(p.read_bytes())
            if sha not in seen: pending[sha]=p
        for batch in batches(pending.values()):
            with log.open('a') as f:
                for sha,n,module in verify(batch):
                    print(sha,n,module,stamp,file=f,sep='\t')
                    seen[sha]=(n,module)
            print('verified',len(seen),flush=True)
        if not watch or Path('.cache/harvest.done').exists(): break
        time.sleep(45)
    output=Path('results/roundtrip.tsv')
    with output.open('w') as f:
        print('path','sha256','bytes','module_sha256',sep='\t',file=f)
        for p in inputs():
            sha=digest(p.read_bytes())
            print(p,sha,*seen[sha],sep='\t',file=f)
if __name__=='__main__':run('--watch' in sys.argv,'--recheck' in sys.argv)
