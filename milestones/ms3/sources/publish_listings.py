"""Copy original listings to a private folder, omit FLEXlm checkout lines from published logs."""
from pathlib import Path
import hashlib, json, re, shutil
from prepare import ROOT

def digest(b):return hashlib.sha256(b).hexdigest()

def publish():
    evidence=ROOT/'evidence/listing_hashes.json'
    if evidence.exists():raise SystemExit('Listings were already exported.')
    ledger={}
    for directory in sorted((ROOT/'runs').iterdir()):
        summary=directory/'checked_results.json'
        if not summary.is_file():continue
        r=json.loads(summary.read_text())
        for entry in r['checked']:
            p=directory/(entry['deck']+'.lis')
            rel=p.relative_to(ROOT)
            src=p.read_bytes()
            assert digest(src)==entry['listing_sha256']
            out=ROOT/'work/original'/rel
            out.parent.mkdir(parents=True,exist_ok=True)
            assert not out.exists()
            shutil.copyfile(p,out)
            data=re.sub(rb'(?m)^[ \t]*lic:[^\n]*\n',b'',src)
            ledger[str(rel)]=dict(original_sha256=digest(src),published_sha256=digest(data))
            p.write_bytes(data)
            entry['listing_sha256']=digest(data)
            if entry['deck']=='path':
                fine=directory/'refined_timing.json'
                f=json.loads(fine.read_text())
                assert f['listing_sha256']==digest(src)
                f['listing_sha256']=digest(data)
                fine.write_text(json.dumps(f,indent=2)+'\n')
        summary.write_text(json.dumps(r,indent=2)+'\n')
    evidence.write_text(json.dumps(ledger,indent=2)+'\n')
    print(len(ledger),'listings exported')

if __name__=='__main__':publish()
