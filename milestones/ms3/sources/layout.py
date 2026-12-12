#!/usr/bin/env python3
"""ASAP7 RVT, 270 nm device row with M1 rails and over-cell M4 routing.
The standard-cell boundary runs from VSS center to VDD center. Measure
the enclosing rectangle independently over every GDS polygon, including cuts.
Coordinates are in nm, snapped to a 0.25 nm database grid.
"""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import struct

import ms1_design as d
from placement import optimize
from prepare import ROOT

LAYERS={1:'well',2:'fin',3:'P_SUB',7:'Gate',10:'GCut',11:'Active',12:'Nselect',
        13:'Pselect',16:'LIG',17:'LISD',18:'V0',19:'M1',20:'M2',21:'V1',25:'V2',
        30:'M3',35:'V3',40:'M4',88:'SDT',100:'BOUNDARY'}


def flatten(cell,prefix='',mapping=None):
    mapping=mapping or {}
    def net(n): return mapping.get(n,n if n in ('VDD','VSS') else prefix+n)
    c=d.CELLS[cell]; out=[]
    if c['kind']=='leaf':
        for name,t,dr,g,s,nfin in c['devs']:
            out.append(dict(name=prefix+name,type=t,d=net(dr),g=net(g),s=net(s),
                            b='VDD' if t=='p' else 'VSS',nfin=nfin))
    else:
        for name,sub,pins in c['insts']:
            out+=flatten(sub,prefix+name+'__',{k:net(v) for k,v in pins.items()})
    return out


def rec(kind,data=b''):
    return struct.pack('>HH',len(data)+4,kind)+data


def string(s):
    data=s.encode('ascii'); return data + (b'\0' if len(data)%2 else b'')


def real8(value):
    if value==0:return b'\0'*8
    sign=0x80 if value<0 else 0; value=abs(value); exponent=64
    while value>=1:value/=16;exponent+=1
    while value<1/16:value*=16;exponent-=1
    return bytes([sign|exponent])+round(value*2**56).to_bytes(7,'big')


def gds(cells,path,wrapper=None):
    date=struct.pack('>12h',*([2026,12,10,0,0,0]*2))
    b=rec(0x0002,struct.pack('>h',600))+rec(0x0102,date)+rec(0x0206,string('MS3'))
    b+=rec(0x0305,real8(.00025)+real8(2.5e-10))
    for name,shapes in cells.items():
        b+=rec(0x0502,date)+rec(0x0606,string(name))
        for s in shapes:
            b+=rec(0x0c00 if 'text' in s else 0x0800)
            b+=rec(0x0d02,struct.pack('>h',s['layer']))
            b+=rec(0x1602 if 'text' in s else 0x0e02,struct.pack('>h',251 if 'text' in s else 0))
            points=s['xy']
            b+=rec(0x1003,struct.pack('>'+'i'*(len(points)*2),*(round(v*4) for pt in points for v in pt)))
            if 'text' in s:b+=rec(0x1906,string(s['text']))
            b+=rec(0x1100)
        b+=rec(0x0700)
    if wrapper:
        b+=rec(0x0502,date)+rec(0x0606,string('TOPCELL'))
        b+=rec(0x0a00)+rec(0x1206,string(wrapper))+rec(0x1003,struct.pack('>ii',0,0))+rec(0x1100)+rec(0x0700)
    path.write_bytes(b+rec(0x0400))


def assign(buses):
    # A bounded interval-coloring search. Conflicts on neighboring M4
    # tracks depend on the overlap length and the spacing of both tips.
    same={k:set() for k in buses}
    near={k:set() for k in buses}
    for n,(l,r) in buses.items():
        for k,(a,b) in buses.items():
            if n==k:continue
            if max(l-b,a-r)<40:
                same[n].add(k)
                if min(r,b)-max(l,a)<44 or min(abs(l-a),abs(r-b))<40:
                    near[n].add(k)
    def solve(todo,used):
        nonlocal budget
        if not todo:return used
        budget-=1
        if budget<0:return None
        n=min(todo,key=lambda k:(len(todo[k]),-len(same[k]),-len(near[k]),k))
        for t in todo[n]:
            nxt=todo.copy();del nxt[n]
            for k in sorted(same[n]):
                if k not in nxt:continue
                nxt[k]=[v for v in nxt[k] if v!=t and
                    not (k in near[n] and min(t,v)>=0 and abs(t-v)==1)]
                if not nxt[k]:break
            else:
                answer=solve(nxt,{**used,n:t})
                if answer is not None:return answer
        return None
    for tracks in [[2,4,0,3,1,5],[2,4,0,3,1,5,-1,-2]]:
        budget=10000
        answer=solve({n:tracks for n in buses},{})
        if answer is not None:return answer
    raise ValueError('Routing congestion exceeds the row capacity')


def build(cell):
    devs=flatten(cell); shapes=[]; ports={}; escapes=defaultdict(list)
    def rect(layer,x0,y0,x1,y1):
        assert x1>x0 and y1>y0,(layer,x0,y0,x1,y1)
        shapes.append(dict(layer=layer,xy=[(x0,y0),(x1,y0),(x1,y1),(x0,y1),(x0,y0)]))
    def label(layer,x,y,text):shapes.append(dict(layer=layer,xy=[(x,y)],text=text))
    def pad(layer,x,y,hx=9,hy=9):rect(layer,x-hx,y-hy,x+hx,y+hy)
    def field(x,width,tap=False):
        rect(1,x,135,x+width,270)
        rect(13 if tap else 12,x,0,x+width,135)
        rect(12 if tap else 13,x,135,x+width,270)
        for y in range(10,270,27):rect(2,x,y,x+width,y+7)
        for gx in range(27,width,54):rect(7,x+gx-10,-5,x+gx+10,275)
        for y in (0,270):rect(10,x,y-22,x+width,y+22)
        if tap:rect(10,x,113,x+width,157)
        else:
            rect(10,x,113,x+54,157);rect(10,x+108,113,x+width,157)
    via_candidates=[]
    diffusion = defaultdict(list)
    def contact(x,typ,escape,net):
        ya,yb,via_y=(54,108,67.5) if typ=='n' else (162,243,202.5)
        rect(88,x-12,ya,x+12,yb);rect(17,x-12,ya,x+12,yb)
        pad(18,x,via_y)
        if net in ('VSS','VDD'):
            assert net==('VSS' if typ=='n' else 'VDD')
            lo,hi=(0,via_y+14) if typ=='n' else (via_y-14,270)
            rect(19,x-9,lo,x+9,hi)
            return
        diffusion[net].append((typ,x,via_y,escape))
    def route_diffusion():
        # Preserve one track per diffusion net where possible. A local M2
        # connection replaces two or more vias, vertical stubs and a long M4 bus.
        signals=set(d.CELLS[cell]['ins']+d.CELLS[cell]['outs'])|set(escapes)
        for typ,levels in [('n',(50,86)),('p',(184,220))]:
            spans={}
            for net,points in diffusion.items():
                for t,x,y,ex in points:
                    if t==typ:spans[x]=(min(x,ex)-14,max(x,ex)+14,net,y,ex)
            local={net for net,points in diffusion.items() if net not in signals
                   and all(t==typ for t,_,_,_ in points) and len(points)>1}
            # Source and drain use separate tracks. For an internal connection,
            # try either track and check that the remaining escapes still fit.
            def solve(local):
                items=[]
                for net in sorted(local):
                    xs=[x for _,x,_,_ in diffusion[net]]
                    items.append((min(xs)-14,max(xs)+14,xs))
                items.extend((l,r,[x]) for x,(l,r,net,_,_) in spans.items() if net not in local)
                track_end=[-100,-100];result={}
                for l,r,xs in sorted(items):
                    free=[i for i in range(2) if track_end[i]+32<=l]
                    if not free:return None
                    t=free[0];track_end[t]=r
                    for x in xs:result[x]=levels[t]
                return result
            selected=set()
            for net in sorted(local,key=lambda n:(-len(diffusion[n]),n)):
                if solve(selected|{net}) is not None:selected.add(net)
            ytracks=solve(selected)
            assert ytracks is not None
            for x,(l,r,net,y,ex) in spans.items():
                track=ytracks[x]
                rect(19,x-9,min(track,y)-14,x+9,max(track,y)+14)
                pad(21,x,track)
                if net not in selected:
                    rect(20,l,track-9,r,track+9)
                    via_candidates.append((len(shapes),ex,track,net))
                    escapes[net].append((ex,track))
            for net in sorted(selected):
                xs=[x for _,x,_,_ in diffusion[net]];track=ytracks[xs[0]]
                rect(20,min(xs)-14,track-9,max(xs)+14,track+9)
    def tap(x):
        field(x,108,True)
        rect(11,x+46,54,x+62,108);rect(11,x+46,162,x+62,243)
        contact(x+54,'n',0,'VSS')
        contact(x+54,'p',0,'VDD')
    tap(0)
    pmos=defaultdict(list)
    for dev in devs:
        if dev['type']=='p':pmos[dev['g']].append(dev)
    pairs=[]
    for n in (dev for dev in devs if dev['type']=='n'):
        if not pmos[n['g']]:raise ValueError('No complementary same-gate pair: '+n['g'])
        pairs.append((n,pmos[n['g']].pop(0)))
    assert not any(pmos.values())
    pairs,placement=optimize(pairs,cell)
    for i,(n,p) in enumerate(pairs):
        assert n['nfin']==2 and p['nfin']==3
        x=108+i*216; field(x,216)
        rect(11,x+46,54,x+116,108);rect(11,x+46,162,x+116,243)
        contact(x+54,'n',x+27,n['s'])
        contact(x+108,'n',x+63,n['d'])
        contact(x+54,'p',x+153,p['s'])
        contact(x+108,'p',x+189,p['d'])
        gx=x+81; ex=x+99
        pad(16,gx,135,11,11);pad(18,gx,135)
        pad(19,gx,135,9,14);pad(21,gx,135);rect(20,gx-14,126,ex+14,144)
        via_candidates.append((len(shapes),ex,135,n['g']))
        escapes[n['g']].append((ex,135))
    width=216+216*len(pairs);tap(width-108)
    route_diffusion()
    for rail,y in [('VSS',0),('VDD',270)]:
        rect(19,0,y-9,width,y+9)
        label(19,54,y,rail);ports[rail]=[54,y]
    # Route above the device row on six M4 tracks. The two outer M2
    # tracks carry long inter-block signals with direct V2 landings.
    # M4 wires on adjacent tracks have additional parallel-run rules.
    # Adjacent tracks also need 40 nm between corresponding tips (M4.S.4).
    for index,x,y,net in reversed(via_candidates):
        if len(escapes[net])>1:
            pad(25,x,y)
            shapes.insert(index,shapes.pop())
    buses={}
    for net,points in escapes.items():
        if len(points)==1:
            x,y=points[0]
            assert net in d.CELLS[cell]['ins']+d.CELLS[cell]['outs']
            label(20,x,y,net);ports[net]=[x,y]
        else:
            buses[net]=(min(x for x,y in points)-22,max(x for x,y in points)+22)
    assignments=assign(buses)
    for net,track in assignments.items():
        left,right=buses[net]
        points=escapes[net]
        layer=20 if track<0 else 40
        ybus=12+48*track if track>=0 else (10 if track==-1 else 260)
        half=12 if track>=0 else 9
        rect(layer,left,ybus-half,right,ybus+half)
        for x,y in points:
            rect(30,x-9,min(y-14,ybus-17),x+9,max(y+14,ybus+17))
            pad(35 if track>=0 else 25,x,ybus,9,half)
        if net in d.CELLS[cell]['ins']+d.CELLS[cell]['outs']:
            px=points[0][0];label(layer,px,ybus,net);ports[net]=[px,ybus]
    # Extend close, diagonally facing M3 tips past each other on adjacent
    # columns. Corner spacing is 20 nm, parallel-edge spacing is 18 nm.
    cols=sorted((r['xy'] for r in shapes if r['layer']==30),key=lambda r:r[0][0])
    for a,b in zip(cols,cols[1:]):
        if b[0][0]-a[0][0]>=38:continue
        lo,hi=sorted([a,b],key=lambda r:r[0][1])
        gap=hi[0][1]-lo[2][1]
        if 0<=gap<9:
            for i in (2,3):lo[i]=(lo[i][0],hi[0][1]+5)
    label(3,54,81,'VSS');label(1,54,202.5,'VDD')
    height=270
    ys=[y for shape in shapes for x,y in shape['xy']]
    bottom,top=min(ys),max(ys)
    rect(100,0,0,width,height)
    meta=dict(cell=cell,transistors=len(devs),width_nm=width,height_nm=height,
              row_height_nm=270,bbox_nm=[0,bottom,width,top],area_um2=width*(top-bottom)/1e6,m4_tracks=max(assignments.values())+1,ports_nm=ports,
              placement=placement, pair_order=[n["name"] for n,p in pairs],
              net_tracks=assignments,verification='Generated; DRC/LVS required')
    return shapes,devs,meta


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--cells',nargs='+',default=d.ORDER,choices=d.ORDER)
    ap.add_argument('--out',type=Path,default=ROOT/'layout')
    args=ap.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    cells={};metadata={}
    for cell in args.cells:
        shapes,devs,meta=build(cell);cells[cell]=shapes;metadata[cell]=meta
        path=args.out/cell;path.mkdir(exist_ok=True)
        gds({cell:shapes},path/(cell+'.gds'))
        gds({cell:shapes},path/'test.gds',wrapper=cell)
        ports=d.CELLS[cell]['ins']+d.CELLS[cell]['outs']+['VDD','VSS']
        lines=['* Exact MS1 circuit, flattened source for physical verification',
               '.SUBCKT '+cell+' '+' '.join(ports)]
        for i,dev in enumerate(devs):
            lines.append(f'M{i} {dev["d"]} {dev["g"]} {dev["s"]} {dev["b"]} '+
                f'{dev["type"]}mos_rvt L=20n W={27*dev["nfin"]}n nfin={dev["nfin"]}')
        lines.append('.ENDS '+cell)
        (path/(cell+'.cdl')).write_text('\n'.join(lines)+'\n')
        (path/'geometry.json').write_text(json.dumps(shapes)+'\n')
        print(json.dumps(meta))
    gds(cells,args.out/'ms3_cells.gds')
    (args.out/'metadata.json').write_text(json.dumps(metadata,indent=2)+'\n')


if __name__=='__main__':main()
