#!/usr/bin/env python3
"""Prepare and check an extracted-netlist regression and a refined worst case."""
import argparse,hashlib,json,re,shutil,subprocess
from pathlib import Path
import prepare as p
import check_results as c
ap=argparse.ArgumentParser();ap.add_argument('action',choices=['prepare','check']);args=ap.parse_args()
r=p.ROOT/'runs/postlayout-20261201'
if args.action=='prepare':
    r.mkdir(exist_ok=False)
    net=p.ROOT/'layout/NEURON/pex/NEURON.pex.netlist'
    text=net.read_text()
    logical=re.sub(r'\n\s*\+',' ',text)
    ports=re.search(r'^\.subckt\s+NEURON\s+([^\n]+)',logical,re.I|re.M)[1].split()
    expected_ports=p.d.CELLS['NEURON']['ins']+p.d.CELLS['NEURON']['outs']+['VDD','VSS']
    assert set(x.upper() for x in ports)==set(expected_ports),ports
    ports=[x.upper() for x in ports]
    shutil.copyfile(net,r/'neuron_ms1.sp')
    states=p.neuron_states()
    model='/srv/auto/apps-store/data/asap7PDK-2022/asap7PDK_r1p7/models/hspice/7nm_TT_160803.pm'
    p.write_deck(r/'functional_neuron.sp','NEURON',states,{'NEURON':ports},model)
    manifest={'functional':{'functional_neuron':{'cell':'NEURON','states':states}},'timing':[]}
    before=(1,-1,0,1,1);after=(0,-1,0,1,1)
    pair=[dict(values=list(v),inputs=p.encode(v),expected=p.expected(v)) for v in (before,after)]
    p.write_library(r/'schematic.sp')
    for name,lib,order in [('worst_extracted','neuron_ms1.sp',ports),('worst_schematic','schematic.sp',expected_ports)]:
        deck=r/(name+'.sp');p.write_deck(deck,'NEURON',pair,{'NEURON':order},model,True)
        deck.write_text(deck.read_text().replace('.include "neuron_ms1.sp"',f'.include "{lib}"').replace('.tran 1p ','.tran .25p ').replace(' 0 1p',' 0 .25p').replace('.print tran v(Z2) v(Z1) v(Z0)','.print tran v(Z2) v(Z1) v(Z0) v(X0_0)'))
    manifest['decks_sha256']={x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in r.glob('*.sp')}
    (r/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print('Extracted port order:',ports)
else:
    subprocess.run(['python3',str(p.ROOT/'sources/check_results.py'),'--build',str(r),'--runs',str(r),'--functional-only'],check=True)
    pair=[dict(inputs=p.encode(v),expected=p.expected(v)) for v in [(1,-1,0,1,1),(0,-1,0,1,1)]]
    report={}
    for name in ['worst_schematic','worst_extracted']:
        text=(r/(name+'.lis')).read_text()
        assert re.search(r'job (?:concluded|ended)',text,re.I) and not re.search(r'\*\*\s*error|job aborted',text,re.I)
        assert not c.check_samples(text,pair)
        waves=c.waveforms(text)
        launch=c.crossings(waves['x0_0'],390e-12,420e-12)[0]
        output=c.crossings(waves['z0'],launch,800e-12)[-1]
        report[name]={'delay_ps':(output-launch)*1e12,'launch_s':launch,'crossing_s':output,'max_step_ps':.25,'listing_sha256':hashlib.sha256((r/(name+'.lis')).read_bytes()).hexdigest()}
    (r/'refined_timing.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
