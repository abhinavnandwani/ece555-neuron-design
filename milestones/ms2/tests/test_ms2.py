"""Tests for circuit equivalence, coverage and HSPICE result parsing."""
import collections
import importlib.util
import itertools
from pathlib import Path
import re
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'sources'))
import prepare as p
import check_results as c
import layout


def flatten_spice(text, cell, nets=None, prefix=''):
    blocks = {}
    for b in re.findall(r'(?ims)^\.subckt\s+.*?^\.ends[^\n]*', text):
        lines = b.lower().splitlines()
        h = lines[0].split()
        blocks[h[1]] = (h[2:],lines[1:-1])
    def recurse(name, mapping, label):
        def net(s):
            return mapping.get(s,label+s)
        out=[]
        for line in blocks[name][1]:
            f=line.split()
            if not f: continue
            if f[0].startswith('m'):
                out.append((f[5],net(f[2]),tuple(sorted((net(f[1]),net(f[3])))),net(f[4]),
                            int(next(s[5:] for s in f if s.startswith('nfin=')))))
            elif f[0].startswith('x'):
                sub=f[-1]
                assert len(blocks[sub][0])==len(f)-2
                out += recurse(sub,dict(zip(blocks[sub][0],map(net,f[1:-1]))),
                               label+f[0][1:]+'/')
        return out
    name=cell.lower()
    return recurse(name,nets or {pin:pin for pin in blocks[name][0]},prefix)


def flatten_design(cell,prefix='',mapping=None):
    mapping=mapping or {}
    def net(n): return mapping.get(n,n if n in ('VDD','VSS') else prefix+n).lower()
    out=[]
    cell=p.d.CELLS[cell]
    if cell['kind']=='leaf':
        for _,typ,dr,g,s,nfin in cell['devs']:
            out.append((typ+'mos_rvt',net(g),tuple(sorted((net(dr),net(s)))),
                        net('VDD' if typ=='p' else 'VSS'),nfin))
    else:
        for name,sub,pins in cell['insts']:
            out+=flatten_design(sub,prefix+name+'/',{k:net(v) for k,v in pins.items()})
    return out


class SourceAndCoverage(unittest.TestCase):
    def test_layout_source_matches_ms1(self):
        for cell in p.d.ORDER:
            expected=collections.Counter((m,g.replace('/','__'),tuple(n.replace('/','__') for n in ds),b,nfin)
                for m,g,ds,b,nfin in flatten_design(cell))
            got=collections.Counter((dev['type']+'mos_rvt',dev['g'].lower(),
                tuple(sorted((dev['d'].lower(),dev['s'].lower()))),dev['b'].lower(),dev['nfin'])
                for dev in layout.flatten(cell))
            self.assertEqual(got,expected,cell)

    def test_cadence_export_matches_design(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'library.sp'; p.write_library(path)
            for cell in p.d.ORDER:
                self.assertEqual(collections.Counter(flatten_spice(path.read_text(),cell)),
                                 collections.Counter(flatten_design(cell)),cell)
            self.assertEqual(len(flatten_spice(path.read_text(),'NEURON')),112)

    def test_states_and_transition_coverage(self):
        states=p.neuron_states()
        self.assertEqual(len({tuple(s['values']) for s in states}),243)
        transitions=[t for b in p.timing_batches() for t in b['transitions']]
        self.assertEqual(len(transitions),1944)
        self.assertEqual(sum(t['output_changes'] for t in transitions),816)
        self.assertEqual(len({(tuple(t['before']),tuple(t['after'])) for t in transitions}),1944)
        for t in transitions:
            self.assertEqual([t['before'][i] for i in (1,3,4)],
                             [t['after'][i] for i in (1,3,4)])

    def test_submodule_truth_tables(self):
        for cell in p.d.ORDER:
            if cell=='NEURON': continue  # separately rerun unchanged MS1 exhaustive checker
            for state in p.cell_states(cell):
                for initial in (0,1):
                    got=p.d.switch_sim(p.d.flatten(cell),state['inputs'],initial)
                    self.assertEqual({pin:got[pin] for pin in state['expected']},state['expected'],cell)


class EvidenceParser(unittest.TestCase):
    def test_rail_margin_missing_and_failed_measurements(self):
        states=[dict(expected=dict(Z2=0,Z1=1,Z0=0))]
        text='s0000_z2= 0\ns0000_z1= 8.9e-1\ns0000_z0= 2m\n'
        self.assertFalse(c.check_samples(text,states))
        self.assertTrue(c.check_samples(text.replace('8.9e-1','0.5'),states))
        self.assertTrue(c.check_samples(text.replace('s0000_z0= 2m',''),states))
        with self.assertRaises(ValueError):
            c.check_samples(text.replace('8.9e-1','failed'),states)

    def test_last_crossing_and_window_boundaries(self):
        # Two crossings within the window; a later transition belongs elsewhere.
        wave=[(0,0),(1,.9),(2,.9),(3,0),(4,0),(5,.9)]
        self.assertEqual(c.crossings(wave,0,4),[.5,2.5])
        self.assertEqual(c.crossings(wave,.5,2.5),[.5])

    def test_split_and_repeated_print_tables(self):
        text='time voltage voltage\nz2 z1\n0 0 0\n1p 0 900m\ny\n'
        text+='time voltage\nz0\n0 0\n1p 900m\ny\n'
        text+='time voltage voltage\nz2 z1\n1p 0 900m\n2p 0 900m\ny\n'
        waves=c.waveforms(text)
        self.assertEqual(waves['z0'],[(0,0),(1e-12,.9)])
        self.assertEqual(len(waves['z1']),3)
        with self.assertRaises(ValueError):
            c.waveforms(text+'time voltage\nz0\n0 1\ny\n')

    def test_incomplete_timing_does_not_pass(self):
        batch={'transitions':[{'end_s':4e-12}]}
        incomplete='time voltage voltage voltage\nz2 z1 z0\n0 0 0 0\n1p 0 0 0\ny\n'
        with self.assertRaisesRegex(ValueError,'incomplete'):
            c.check_timing(incomplete,batch)
        missing_middle='time voltage voltage voltage\nz2 z1 z0\n0 0 0 0\n4p 0 0 0\ny\n'
        with self.assertRaisesRegex(ValueError,'missing samples'):
            c.check_timing(missing_middle,batch)


if __name__=='__main__':
    unittest.main()
