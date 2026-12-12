#!/usr/bin/env python3
"""Generate MS3 simulation inputs from the unchanged MS1 transistor network.

No EDA result is inferred from generated files. All output under build/ is
reproducible; simulations/results belong in a separate run directory.
"""
import argparse
import csv
import hashlib
import itertools as it
import json
import re
from pathlib import Path

import ms1_design as d

ROOT = Path(__file__).resolve().parents[1]
VALUES = (-1, 0, 1)
FIELDS = ("X0", "W0", "X1", "W1", "B")
SUPPLY = 0.9
INTERVAL = 400e-12
EDGE = 25e-12


def encode(values):
    bits = {}
    for name, value in zip(FIELDS, values):
        bits[name + "_1"], bits[name + "_0"] = d.ENC[value]
    return bits


def expected(values):
    x0, w0, x1, w1, bias = values
    z = max(0, x0 * w0 + x1 * w1 + bias)
    return {"Z2": 0, "Z1": (z >> 1) & 1, "Z0": z & 1}


def neuron_states():
    return [dict(values=list(v), inputs=encode(v), expected=expected(v))
            for v in it.product(VALUES, repeat=5)]


def cell_states(cell):
    if cell == "NEURON":
        return neuron_states()
    c = d.CELLS[cell]
    states = []
    if cell == "MULT2":
        for a, b in it.product(VALUES, repeat=2):
            p = a * b
            states.append(dict(values=[a, b], inputs=dict(zip(c['ins'], d.ENC[a] + d.ENC[b])),
                               expected=dict(zip(c['outs'], d.ENC[p]))))
        return states
    if cell == "RELU":
        for nz in range(4):
            for ng in range(nz + 1):
                z = max(0, nz - 2 * ng)
                states.append(dict(values=[nz, ng], inputs=dict(zip(c['ins'],
                    (1 - (nz >> 1), 1 - (nz & 1), ng & 1, ng >> 1))),
                    expected={"Z1": (z >> 1) & 1, "Z0": z & 1}))
        return states
    functions = {
        'INV': lambda a: (1-a,),
        'NAND2': lambda a,b: (1-(a&b),),
        'NOR2': lambda a,b: (1-(a|b),),
        'NOR3': lambda a,b,c: (1-(a|b|c),),
        'XNOR2': lambda a,b: (1-(a^b),),
        'AOI211': lambda a,b,c,e: (1-((a&b)|c|e),),
        'TIELO': lambda: (0,),
        'FA_MIRROR': lambda a,b,c: (int(a+b+c < 2), 1-((a+b+c)&1)),
    }
    for bits in it.product((0, 1), repeat=len(c['ins'])):
        states.append(dict(inputs=dict(zip(c['ins'], bits)),
                           expected=dict(zip(c['outs'], functions[cell](*bits)))))
    return states


def timing_batches():
    pairs = list(it.product(VALUES, repeat=2))
    batches = []
    for index, (w0, w1, b) in enumerate(it.product(VALUES, repeat=3)):
        states, transitions = [], []
        for before in pairs:
            for after in pairs:
                if before == after:
                    continue
                a = (before[0], w0, before[1], w1, b)
                z = (after[0], w0, after[1], w1, b)
                slot = len(states) + 1
                states.extend(dict(values=list(v), inputs=encode(v), expected=expected(v))
                              for v in (a, z))
                transitions.append(dict(slot=slot, before=list(a), after=list(z),
                    output_changes=expected(a) != expected(z),
                    launch_s=slot * INTERVAL + EDGE/2,
                    end_s=(slot + 1) * INTERVAL))
        batches.append(dict(name=f'timing_w{index:02}', weights=[w0, w1, b],
                            states=states, transitions=transitions))
    return batches


def write_library(path):
    """Keep Cadence-exported device lines and cell port orders verbatim.

    The MS1 export is a top-level circuit, so wrap just its NEURON instances
    in a .SUBCKT; remove simulator options outside the circuit definitions.
    """
    text = (ROOT / 'sources/ms1_cadence_export.sp').read_text()
    blocks = re.findall(r'(?ims)^\.subckt\s+.*?^\.ends[^\n]*', text)
    ports = {}
    for block in blocks:
        header = block.splitlines()[0].split()
        ports[header[1].upper()] = [x.upper() for x in header[2:]]
    marker = '** Cell name: NEURON\n'
    top = text.split(marker)[1]
    instances = [ln for ln in top.splitlines() if ln.lower().startswith('x')]
    if len(instances) != 8 or len(blocks) != 10:
        raise ValueError('Unexpected MS1 export structure; inspect source before generating.')
    ports['NEURON'] = d.CELLS['NEURON']['ins'] + d.CELLS['NEURON']['outs'] + ['VDD', 'VSS']
    blocks.append('.subckt NEURON ' + ' '.join(ports['NEURON']) + '\n' +
                  '\n'.join(instances) + '\n.ends NEURON')
    path.write_text('* Exact MS1 circuit; NEURON top wrapped for testbench reuse\n' +
                    '\n\n'.join(blocks) + '\n')
    return ports


FO4 = dict(kind='four parallel schematic RVT inverter gates per output', count=4,
           pmos_fins=3, nmos_fins=2, length_nm=20)


def write_deck(path, cell, states, ports, model, timing=False):
    lines = [f'* MS3 {cell}: {len(states)} states, exact 112T MS1 design for NEURON',
        f'.include "{model}"', '.include "neuron_ms1.sp"', '.temp 25',
        '.option post=0 accurate=1 runlvl=5 method=gear measdgt=8 numdgt=8 ingold=2',
        'VVDD VDD 0 0.9', 'VVSS VSS 0 0',
        'XDUT ' + ' '.join(ports[cell]) + ' ' + cell]
    for pin in d.CELLS[cell]['ins']:
        old = states[0]['inputs'][pin] * SUPPLY
        lines.append(f'V{pin} {pin} 0 PWL(0 {old:.1f}')
        for i, state in enumerate(states[1:], 1):
            new = state['inputs'][pin] * SUPPLY
            if old != new:
                lines.append(f'+ {i*INTERVAL:.12e} {old:.1f} {i*INTERVAL+EDGE:.12e} {new:.1f}')
            old = new
        lines.append('+)')
    lines.extend(['* Four independent receiver inputs on each DUT output',
                  '.subckt FO4_INV A Y VP VN',
                  'MN Y A VN VN nmos_rvt L=20n W=54n nfin=2',
                  'MP Y A VP VP pmos_rvt L=20n W=81n nfin=3',
                  '.ends FO4_INV'])
    for pin in d.CELLS[cell]['outs']:
        for i in range(4):
            lines.append(f'XLOAD_{pin}_{i} {pin} recv_{pin}_{i} VDD VSS FO4_INV')
    for i, state in enumerate(states):
        for pin in d.CELLS[cell]['outs']:
            lines.append(f'.measure tran s{i:04}_{pin.lower()} FIND v({pin}) AT={(i+.9)*INTERVAL:.12e}')
    if timing:
        lines.append('.print tran v(Z2) v(Z1) v(Z0)')
    lines += [f'.tran 1p {len(states)*INTERVAL:.12e} 0 1p', '.end']
    path.write_text('\n'.join(lines) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=ROOT / 'build')
    parser.add_argument('--model', default='/srv/auto/apps-store/data/asap7PDK-2022/asap7PDK_r1p7/models/hspice/7nm_TT_160803.pm')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    ports = write_library(args.out / 'neuron_ms1.sp')
    manifest = dict(vdd_V=SUPPLY, temperature_C=25, load=FO4,
        source_edge_s=EDGE, interval_s=INTERVAL, max_step_s=1e-12,
        input_drive='Ideal PWL sources at DUT pins, no input-driver inverters',
        result_status='Generated only; not simulated', functional={}, timing=[])
    for cell in d.ORDER:
        states = cell_states(cell)
        name = 'functional_' + cell.lower()
        write_deck(args.out / (name + '.sp'), cell, states, ports, args.model)
        manifest['functional'][name] = dict(cell=cell, states=states)
    for batch in timing_batches():
        write_deck(args.out / (batch['name'] + '.sp'), 'NEURON', batch['states'], ports, args.model, True)
        manifest['timing'].append(batch)
    with (args.out / 'neuron_vectors.csv').open('w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['case','x0','w0','x1','w1','bias','x0_bits','w0_bits','x1_bits','w1_bits','bias_bits','y','z','z_bits'])
        for i, state in enumerate(neuron_states()):
            vals = state['values']; x0,w0,x1,w1,b = vals
            y = x0*w0+x1*w1+b
            writer.writerow([i,*vals,*(''.join(map(str,d.ENC[v])) for v in vals),y,max(0,y),f'{max(0,y):03b}'])
    manifest['sources_sha256'] = {p.name:hashlib.sha256(p.read_bytes()).hexdigest()
        for p in (ROOT/'sources').glob('*') if p.is_file()}
    manifest['decks_sha256'] = {p.name:hashlib.sha256(p.read_bytes()).hexdigest()
        for p in args.out.glob('*.sp')}
    (args.out / 'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    inventory = {name: dict(kind=d.CELLS[name]['kind'],
        transistor_count=d.count(name), spice_port_order=ports[name],
        inputs=d.CELLS[name]['ins'], outputs=d.CELLS[name]['outs'],
        devices=d.CELLS[name].get('devs'), instances=d.CELLS[name].get('insts'),
        layout_status='not verified', drc_status='not run', lvs_status='not run')
        for name in d.ORDER}
    (args.out/'layout_inventory.json').write_text(json.dumps(inventory,indent=2)+'\n')
    print(f'Generated {len(manifest["functional"])} functional decks and 27 timing decks in {args.out}')
    print('243 legal neuron states; 1944 fixed-weight directed transitions, 816 output-changing.')


if __name__ == '__main__':
    main()
