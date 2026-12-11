#!/usr/bin/env python3
"""Generate comparable extracted-netlist sweeps and fine path-probe decks."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import prepare as p
from layout_baseline import flatten

MODEL='/srv/auto/apps-store/data/asap7PDK-2022/asap7PDK_r1p7/models/hspice/7nm_TT_160803.pm'
PROBES=['PA0','PA1','PB0','PB1','NZ_CON','NZ_SN','NG_CON','NG_SN','NG_C','NG_S']
TARGETS={'PA0':'U2__MN3','PB0':'U2__MN2','PA1':'U3__MN3','PB1':'U3__MN2',
         'NZ_CON':'U2__MN8','NZ_SN':'U6__I1__MN2','NG_CON':'U3__MN8',
         'NG_SN':'U4__MN0','NG_C':'U6__I1__MN3','NG_S':'U6__I1__MN1'}

def generate(netlist, out, pair=None):
    out.mkdir(parents=True, exist_ok=False)
    logical=re.sub(r'\n\s*\+',' ',netlist.read_text())
    ports=re.search(r'^\.subckt\s+NEURON\s+([^\n]+)',logical,re.I|re.M)[1].upper().split()
    assert set(ports)==set(p.d.CELLS['NEURON']['ins']+p.d.CELLS['NEURON']['outs']+['VDD','VSS'])
    shutil.copyfile(netlist,out/'neuron_ms1.sp')
    manifest=dict(functional={},timing=[],netlist_sha256=hashlib.sha256(netlist.read_bytes()).hexdigest(),
                  vdd_V=.9,temperature_C=25,load_fF=1,edge_ps=5,interval_ps=400,
                  max_step_ps=.25 if pair else 1,input_drive='Ideal PWL at DUT ports')
    if pair:
        probe_nodes={}
        devices=flatten('NEURON')
        for name in PROBES:
            match=re.search(r'^x_PM_NEURON%'+name+r'\s+([^\n]+)',logical,re.M|re.I)
            assert match, name
            nodes=match[1].split()[:-1]
            gates=[n for n in nodes if re.match(r'^N_M\d+_g$',n,re.I)]
            drains=[n for n in nodes if re.match(r'^N_M\d+_d$',n,re.I)]
            assert gates or drains, name
            dev_index=next(i for i,d in enumerate(devices) if d['name']==TARGETS[name])
            assert devices[dev_index]['g']==name
            node=f'N_M{dev_index}_g'
            assert node in nodes,(name,node)
            probe_nodes[name]=node
        states=[dict(values=v,inputs=p.encode(v),expected=p.expected(v)) for v in pair]
        p.write_deck(out/'path.sp','NEURON',states,{'NEURON':ports},MODEL,True)
        f=out/'path.sp';s=f.read_text().replace('.tran 1p ','.tran .25p ').replace(' 0 1p',' 0 .25p')
        s=s.replace('.print tran v(Z2) v(Z1) v(Z0)', '.print tran '+' '.join('v('+n+')' for n in p.d.CELLS['NEURON']['ins']+p.d.CELLS['NEURON']['outs'])+'\n.print tran '+' '.join('v(XDUT.'+n+')' for n in probe_nodes.values()))
        f.write_text(s)
        manifest['functional']['path']=dict(cell='NEURON',states=states)
        manifest['pair']=pair
        manifest['probe_nodes']=probe_nodes
        manifest['probe_devices']=TARGETS
    else:
        states=p.neuron_states()
        p.write_deck(out/'functional_neuron.sp','NEURON',states,{'NEURON':ports},MODEL)
        manifest['functional']['functional_neuron']=dict(cell='NEURON',states=states)
        for batch in p.timing_batches():
            p.write_deck(out/(batch['name']+'.sp'),'NEURON',batch['states'],{'NEURON':ports},MODEL,True)
            manifest['timing'].append(batch)
    for f in out.glob('*.sp'):
        if f.name!='neuron_ms1.sp':f.write_text(f.read_text().replace('post=2','post=0'))
    manifest['decks_sha256']={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in out.glob('*.sp')}
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('netlist',type=Path);ap.add_argument('out',type=Path)
    ap.add_argument('--pair',help='JSON list of before/after [x0,w0,x1,w1,b]')
    args=ap.parse_args();generate(args.netlist,args.out,json.loads(args.pair) if args.pair else None)
