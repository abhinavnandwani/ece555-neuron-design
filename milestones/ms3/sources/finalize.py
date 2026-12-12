#!/usr/bin/env python3
"""Audit final evidence, save checksums, and create the supporting archive."""
import argparse,hashlib,json,re,zipfile
from pathlib import Path
import analyze
from bench_audit import check_run
import ms1_design as d

ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def audit(save=False):
    assert (ROOT/'cadence/cds.lib').read_text().strip()=='DEFINE NEURON_MS3 ./NEURON_MS3'
    assert (ROOT/'evidence/images/NEURON_klayout.png').is_file()
    result={'physical':{},'simulation':{},'extraction':{}}
    assert all((ROOT/'runs'/name/'checked_results.json').exists() for name in ['baseline-full','optimized-full'])
    index=json.loads((ROOT/'evidence/refinement_index.json').read_text())
    for case in index['cases']:
        for name in ['baseline','optimized']:
            folder=ROOT/'runs'/case[name+'_dir']
            fine=json.loads((folder/'refined_timing.json').read_text())
            assert fine['pair']==case['pair'] and fine['max_step_ps']==.25
            assert sha(folder/'path.lis')==fine['listing_sha256']
    meta=json.loads((ROOT/'layout/metadata.json').read_text())
    for cell in d.ORDER:
        p=ROOT/'layout'/cell;dr=(p/'drc/drc_report').read_text();lv=(p/'lvs/mask.lvs.rep').read_text()
        rules=re.findall(r'RULECHECK (\S+).*?TOTAL Result Count\s*=\s*(\d+)',dr)
        assert len(rules)==334 and all(int(n)==0 for _,n in rules),cell
        assert 'CORRECT' in lv and 'INCORRECT' not in lv,cell
        assert sha(p/'test.gds')==sha(p/'drc/test.gds'),cell
        assert analyze.gds_shapes(p/(cell+'.gds'))==analyze.gds_shapes(p/'test.gds'),cell
        geom=analyze.geometry(p/(cell+'.gds'));assert abs(geom['area_um2']-meta[cell]['area_um2'])<1e-9
        assert geom['cell_height_um']==.27 and geom['bbox_um'][1::2]==[-.022,.292]
        assert all(abs(a-b*1000)<1e-6 for a,b in zip(meta[cell]['bbox_nm'],geom['bbox_um']))
        assert (ROOT/'cadence/NEURON_MS3'/cell/'layout/layout.oa').is_file()
        assert (ROOT/'evidence/images'/('verification_'+cell+'.png')).is_file()
        result['physical'][cell]=dict(drc_checks=334,drc_errors=0,lvs_correct=True,**geom)
    for path in sorted((ROOT/'runs').iterdir()):
        if not path.is_dir() or not (path/'manifest.json').exists():continue
        m=json.loads((path/'manifest.json').read_text());r=json.loads((path/'checked_results.json').read_text())
        assert r['passed'] and len(r['checked'])==len(m['functional'])+len(m['timing']),path
        check_run(path,m)
        if path.name!='blocks':
            net=ROOT/('baseline' if path.name.startswith(('baseline','refine-baseline')) else 'layout')/'NEURON/pex/NEURON.pex.netlist'
            assert sha(net)==m['netlist_sha256']==sha(path/'neuron_ms1.sp')
        else:
            assert len(m['functional'])==10
        for name,digest in m['decks_sha256'].items():assert sha(path/name)==digest,(path,name)
        for check in r['checked']:assert sha(path/(check['deck']+'.lis'))==check['listing_sha256'],(path,check['deck'])
        if m['timing']:
            assert len(m['functional']['functional_neuron']['states'])==243
            w=max((t for t in r['timing'] if t['output_changes']),key=lambda t:t['delay_ps'])
            assert w==r['worst_output_changing_transition']
            assert any(case['pair']==[w['before'],w['after']] for case in index['cases'])
            assert len(m['timing'])==27 and sum(len(b['transitions']) for b in m['timing'])==1944
            assert sum(t['output_changes'] for t in r['timing'])==816
        result['simulation'][path.name]=dict(passed=True,listings=len(r['checked']),netlist_sha256=sha(path/'neuron_ms1.sp'))
    p=ROOT/'layout/NEURON/pex';r=json.loads((p/'extraction_summary.json').read_text());text=(p/'pex_xact.log').read_text()
    assert r['lvs_correct'] and r['error_count']==0 and r['mos_count']==112
    assert sha(p/'NEURON.pex.netlist')==r['netlist_sha256']
    assert 'HSPICE ASCII CREATION DONE' in text and 'EXTRACTION TOTAL CPU TIME' in text
    result['extraction']=r
    for directory in [p,ROOT/'baseline/NEURON/pex']:
        cap=analyze.extraction(directory)
        assert abs(cap['summed_net_cap_fF']-(cap['ground_cap_fF']+2*cap['unique_coupling_cap_fF']))<.002
    result['passed']=True
    if save:(ROOT/'evidence/acceptance.json').write_text(json.dumps(result,indent=2)+'\n')
    return result

def included(path):
    rel=path.relative_to(ROOT)
    if path.is_symlink() or not path.is_file():return False
    if any(x in ('__pycache__','svdb','interrupted','work') or x.startswith('.') for x in rel.parts):return False
    if '.cdslck' in path.name or path.suffix in ('.pyc','.tgz','.tr0','.st0','.ic0','.mt0'):return False
    if len(rel.parts)==1:return path.name in ('README.md','requirements.txt')
    if rel.parts[0]=='cadence':
        return rel.parts[1]=='NEURON_MS3' or path.name in ('cds.lib','import.log','import_summary.txt')
    if rel.parts[0]=='evidence':
        return rel.parts[1]=='images' or path.name in ('acceptance.json','comparison.json','refinement_index.json',
            'reproducibility.json','software_tests.txt','results.json','functional.csv','transitions.csv','listing_hashes.json')
    if rel.parts[0]=='runs':return path.suffix in ('.sp','.lis','.json')
    if rel.parts[0]=='sources':return path.suffix in ('.py','.sh','.sp') and path.name not in ('write_summary.py','layout_baseline.py')
    if rel.parts[0]=='tests':return path.suffix=='.py'
    if rel.parts[0] in ('layout','baseline'):
        return path.suffix in ('.gds','.json','.cdl','.ctl','.rep','.sp','.report','.netlist') or path.name in ('drc_report','pex_xact.log')
    return False

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('pdf',type=Path);ap.add_argument('zip',type=Path);args=ap.parse_args()
    r=audit(save=True);assert args.pdf.is_file()
    files=sorted(p for p in ROOT.rglob('*') if included(p))
    manifest={str(p.relative_to(ROOT)):dict(sha256=sha(p),bytes=p.stat().st_size) for p in files}
    (ROOT/'evidence/artifact_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    (ROOT/'evidence/SHA256SUMS').write_text(''.join(x['sha256']+'  '+name+'\n' for name,x in manifest.items()))
    files.extend([ROOT/'evidence/artifact_manifest.json',ROOT/'evidence/SHA256SUMS'])
    args.zip.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(args.zip,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        z.write(args.pdf,args.pdf.name)
        for p in files:z.write(p,'Milestone 3/'+str(p.relative_to(ROOT)))
    with zipfile.ZipFile(args.zip) as z:assert z.testzip() is None
    print('PASS:',len(r['physical']),'physical cells;',len(r['simulation']),'simulation runs;',len(files),'archived files')
    print(args.zip)
