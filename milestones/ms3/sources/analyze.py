#!/usr/bin/env python3
"""Compare saved Calibre extraction evidence and independently read GDS area."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import struct
from check_results import number

def gds_shapes(path):
    data=path.read_bytes();i=0;shape=None;shapes=[]
    while i<len(data):
        size,kind=struct.unpack('>HH',data[i:i+4])
        if size<4 or size%2 or i+size>len(data):raise ValueError(f'Invalid GDS record at {i}')
        if kind==0x0400:break
        raw=data[i+4:i+size];i+=size
        if kind==0x0800:shape={}
        elif kind==0x0c00:shape=None
        elif kind==0x0d02 and shape is not None:shape['layer']=struct.unpack('>h',raw)[0]
        elif kind==0x1003 and shape is not None:
            xy=struct.unpack('>'+'i'*(len(raw)//4),raw)
            shape['xy']=[(xy[j]/4000,xy[j+1]/4000) for j in range(0,len(xy),2)]
        elif kind==0x1100 and shape is not None:shapes.append(shape);shape=None
    return shapes

def geometry(path):
    shapes=gds_shapes(path);bounds=[s for s in shapes if s['layer']==100]
    assert len(bounds)==1
    # Layer 100 defines the tiling row. Account for the full outer
    # extent of every polygon, including GCut and any interior whitespace.
    row_x,row_y=zip(*bounds[0]['xy'])
    xs,ys=zip(*(pt for shape in shapes for pt in shape['xy']))
    width=max(xs)-min(xs);height=max(ys)-min(ys)
    bbox=[min(xs),min(ys),max(xs),max(ys)]
    row_height=max(row_y)-min(row_y)
    lengths={}
    for layer in [19,20,30,40]:
        lengths['M'+str({19:1,20:2,30:3,40:4}[layer])]=sum(max(max(x for x,y in s['xy'])-min(x for x,y in s['xy']),max(y for x,y in s['xy'])-min(y for x,y in s['xy'])) for s in shapes if s['layer']==layer)
    return dict(width_um=width,height_um=height,bbox_um=bbox,cell_height_um=row_height,area_um2=width*height,metal_rectangle_length_um=lengths,
                gds_sha256=hashlib.sha256(path.read_bytes()).hexdigest())

def extraction(directory):
    net=directory/'NEURON.pex.netlist';text=net.read_text();logical=re.sub(r'\n\s*\+',' ',text)
    blocks={m[1].upper():m[2] for m in re.finditer(r'(?ims)^\.subckt\s+(\S+)[^\n]*\n(.*?)^\.ends[^\n]*',logical)}
    top=blocks['NEURON'];rcblocks={k:v for k,v in blocks.items() if k!='NEURON'}
    inst=Counter(line.split()[-1].upper() for line in top.splitlines() if line.lower().startswith('x'))
    assert set(inst)==set(rcblocks) and all(n==1 for n in inst.values()),'Capacitor sum requires each RC subcircuit instantiated once'
    grounded=[];coupled=[]
    for name,block in blocks.items():
        for line in block.splitlines():
            if not re.match(r'^c\S+',line,re.I):continue
            fields=line.split();value=number(fields[3]);assert value>=0
            if 'VSS' in (fields[1].upper(),fields[2].upper()) or '0' in fields[1:3]:grounded.append(value)
            else:coupled.append(value)
    report=(directory/'NEURON.pex.report').read_text()
    rows=re.findall(r'^\s*\d+\s+([0-9.eE+-]+)\s+([0-9.eE+-]+)\s+([0-9.eE+-]+)\s+([0-9.eE+-]+)\s+(\S+)\s*$',report,re.M)
    netcaps={name.upper():float(cap)*1e15 for r,cap,percent,rc,name in rows}
    assert netcaps and grounded and coupled
    return dict(netlist_sha256=hashlib.sha256(net.read_bytes()).hexdigest(),
                capacitor_count=len(grounded)+len(coupled),ground_cap_fF=sum(grounded)*1e15,
                unique_coupling_cap_fF=sum(coupled)*1e15,
                unique_cap_sum_fF=(sum(grounded)+sum(coupled))*1e15,
                summed_net_cap_fF=sum(netcaps.values()),net_cap_fF=netcaps,
                resistor_count=len(re.findall(r'^r\S+',text,re.M|re.I)),
                mos_count=len(re.findall(r'^m\S+',text,re.M|re.I)))

def compare(base,final):
    a=dict(geometry(base/'NEURON.gds'),**extraction(base/'pex'))
    b=dict(geometry(final/'NEURON.gds'),**extraction(final/'pex'))
    delta={key:100*(b[key]/a[key]-1) for key in ['area_um2','ground_cap_fF','unique_coupling_cap_fF','unique_cap_sum_fF','summed_net_cap_fF']}
    return dict(baseline=a,optimized=b,change_percent=delta,
                note='Unique capacitance counts each explicit capacitor once; summed net capacitance counts coupling on both endpoints. Values exclude MOS compact-model intrinsic capacitance, external FO4 receivers, and extracted VDD/VSS networks.')

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('baseline',type=Path);ap.add_argument('optimized',type=Path);ap.add_argument('output',type=Path)
    args=ap.parse_args()
    if args.output.exists():ap.error('Choose a new output file to preserve the saved result.')
    r=compare(args.baseline,args.optimized);args.output.write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r['change_percent'],indent=2))
