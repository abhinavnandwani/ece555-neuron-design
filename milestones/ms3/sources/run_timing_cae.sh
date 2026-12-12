#!/usr/bin/env bash
set -eo pipefail
package_dir=$(cd -- "$(dirname -- "$0")/.." && pwd)
run_dir=$(cd -- "${1:?Run directory required}" && pwd)
export MS3_RESUME=${2:-0}
if ! type module >/dev/null 2>&1; then source /etc/profile.d/95-lmod.sh; fi
module load synopsys/suite
export PDK_DIR=/srv/auto/apps-store/data/asap7PDK-2022/asap7PDK_r1p7
export SINGULARITY_BINDPATH="$PDK_DIR:$PDK_DIR:ro"
export MS3_HSPICE_BIN=$(type -P hspice)
cd "$run_dir"
python3 - <<'PY'
import concurrent.futures,hashlib,json,os,pathlib,re,shutil,subprocess,time
m=json.load(open('manifest.json'))
names=list(m['functional'])+[b['name'] for b in m['timing']]
todo=[]
for name in names:
    path=pathlib.Path(name+'.lis')
    if path.exists():
        if os.environ['MS3_RESUME']!='1':raise RuntimeError('Refusing to overwrite '+str(path))
        text=path.read_text()
        if re.search(r'job (?:concluded|ended)',text,re.I) and not re.search(r'\*\*\s*error|job aborted',text,re.I):
            print(name,'completed listing retained',flush=True);continue
        archive=pathlib.Path('interrupted');archive.mkdir(exist_ok=True)
        for f in pathlib.Path('.').glob(name+'.*'):
            if f.suffix!='.sp':shutil.move(str(f),str(archive/f.name))
    deck=pathlib.Path(name+'.sp')
    assert hashlib.sha256(deck.read_bytes()).hexdigest()==m['decks_sha256'][deck.name]
    m['decks_sha256'][deck.name]=hashlib.sha256(deck.read_bytes()).hexdigest()
    todo.append(name)
pathlib.Path('manifest.json').write_text(json.dumps(m,indent=2)+'\n')
def run(name):
    if pathlib.Path(name+'.lis').exists():
        raise RuntimeError('Refusing to overwrite '+name+'.lis')
    with open(name+'.run.log','w') as f:
        r=subprocess.run(['synopsys-run',os.environ['MS3_HSPICE_BIN'],'-i',name+'.sp','-o',name],stdout=f,stderr=subprocess.STDOUT,timeout=900)
    print(name,'exit',r.returncode,flush=True)
    if r.returncode: raise RuntimeError(name)
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
    list(pool.map(run,todo))
PY
python3 "$package_dir/sources/check_results.py" --build "$run_dir" --runs "$run_dir"
