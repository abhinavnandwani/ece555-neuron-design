#!/usr/bin/env python3
"""ASAP7 2N/3P compact layout of the exact MS1 networks.

Each same-gate NMOS/PMOS pair has isolated diffusion and five independent
escape columns. Pair pitch is 216 nm; neighboring M3 columns are 36 nm apart. M1 connects local contacts, M2 escapes horizontally, M3
rises to an interval-colored M4 channel. MS3 candidate with 216 nm pair pitch and a shortened channel. Geometry derives from the course ASAP7 DRM and the
team's earlier verified 2:3 geometry; every generated cell needs new DRC/LVS.
All coordinates in nanometers, with a 0.25 nm GDS database grid.
"""
import argparse
from collections import defaultdict
import datetime
import json
import math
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


def build(cell):
    devs=flatten(cell); shapes=[]; ports={}; escapes=defaultdict(list)
    def rect(layer,x0,y0,x1,y1):
        assert x1>x0 and y1>y0,(layer,x0,y0,x1,y1)
        shapes.append(dict(layer=layer,xy=[(x0,y0),(x1,y0),(x1,y1),(x0,y1),(x0,y0)]))
    def label(layer,x,y,text):shapes.append(dict(layer=layer,xy=[(x,y)],text=text))
    def pad(layer,x,y,hx=9,hy=9):rect(layer,x-hx,y-hy,x+hx,y+hy)
    def field(x,width,tap=False):
        rect(1,x,270,x+width,675)
        rect(13 if tap else 12,x,0,x+width,270)
        rect(12 if tap else 13,x,270,x+width,675)
        for y in range(10,675,27):rect(2,x,y,x+width,y+7)
        for gx in range(27,width,54):rect(7,x+gx-10,157,x+gx+10,464)
        for y in (162,459):rect(10,x,y-22,x+width,y+22)
        if tap:rect(10,x,248,x+width,292)
        else:
            # Only the center gate bridges the NMOS and PMOS rows.
            rect(10,x,248,x+54,292); rect(10,x+108,248,x+width,292)
    def contact(x,typ,track,escape,net):
        ya,yb,via_y=(189,243,202.5) if typ=='n' else (351,432,418.5)
        rect(88,x-12,ya,x+12,yb);rect(17,x-12,ya,x+12,yb)
        pad(18,x,via_y)
        rect(19,x-9,min(track,via_y)-14,x+9,max(track,via_y)+14)
        pad(21,x,track)
        rect(20,min(x,escape)-14,track-9,max(x,escape)+14,track+9)
        pad(25,escape,track)
        escapes[net].append((escape,track))
    def tap(x):
        field(x,108,True)
        rect(11,x+46,189,x+62,243);rect(11,x+46,351,x+62,432)
        contact(x+54,'n',81,x+27,'VSS')
        contact(x+54,'p',540,x+81,'VDD')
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
        rect(11,x+46,189,x+116,243);rect(11,x+46,351,x+116,432)
        contact(x+54,'n',27,x+27,n['s'])
        contact(x+108,'n',81,x+63,n['d'])
        contact(x+54,'p',486,x+153,p['s'])
        contact(x+108,'p',540,x+189,p['d'])
        gx=x+81; ex=x+99
        pad(16,gx,270,11,11);pad(18,gx,270)
        pad(19,gx,270,9,14);pad(21,gx,270);rect(20,gx-14,261,ex+14,279);pad(25,ex,270)
        escapes[n['g']].append((ex,270))
    width=216+216*len(pairs);tap(width-108)
    # Left-edge interval coloring; 40 nm horizontal M4 tip spacing.
    # Adjacent tracks also need 40 nm between corresponding tips (M4.S.4).
    tracks=[]; assignments={}
    def fits(track,left,right):
        for j,intervals in enumerate(tracks):
            if abs(track-j)>1:continue
            for a,b in intervals:
                gap=max(left-b,a-right)
                overlap=min(right,b)-max(left,a)
                if j==track and gap<40:return False
                # Adjacent M4 tracks need either 40 nm tip separation or
                # at least 44 nm parallel overlap (M4.S.2 through M4.S.5).
                if j!=track and gap<40 and overlap<44:return False
                if j!=track and overlap>=44 and min(abs(left-a),abs(right-b))<40:return False
        return True
    for net,points in sorted(escapes.items(),key=lambda item:(item[0] in ('VDD','VSS'),min(x for x,y in item[1]))):
        left=min(x for x,y in points)-22;right=max(x for x,y in points)+22
        track=0
        while not fits(track,left,right):track+=1
        while len(tracks)<=track:tracks.append([])
        tracks[track].append((left,right))
        assignments[net]=track
        ybus=588+48*track
        rect(40,left,ybus-12,right,ybus+12)
        for x,y in points:
            rect(30,x-9,y-14,x+9,ybus+17);pad(35,x,ybus,9,12)
        if net in d.CELLS[cell]['ins']+d.CELLS[cell]['outs']+['VDD','VSS']:
            px=points[0][0];label(40,px,ybus,net);ports[net]=[px,ybus]
    label(3,54,216,'VSS');label(1,54,391.5,'VDD')
    height=math.ceil((588+48*(len(tracks)-1)+36)/48)*48
    rect(100,0,0,width,height)
    meta=dict(cell=cell,transistors=len(devs),width_nm=width,height_nm=height,
              area_um2=width*height/1e6,m4_tracks=len(tracks),ports_nm=ports,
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
