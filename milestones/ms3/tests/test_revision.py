"""Regression checks for the corrected stimulus, receiver banks and physical row."""
import sys
from pathlib import Path
import unittest
import tempfile
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'sources'))
import prepare as p
from bench_audit import check_deck
from analyze import gds_shapes,geometry

class ReviewChecks(unittest.TestCase):
    def test_each_receiver_is_independent_and_edges_are_25ps(self):
        states=[dict(inputs=p.encode(v),expected=p.expected(v)) for v in
                [(1,1,0,1,1),(0,1,-1,1,1),(1,1,0,1,1)]]
        cell=p.d.CELLS['NEURON']
        with tempfile.TemporaryDirectory() as tmp:
            deck=Path(tmp)/'test.sp'
            p.write_deck(deck,'NEURON',states,{'NEURON':cell['ins']+cell['outs']+['VDD','VSS']},'test.pm',True)
            text=deck.read_text()
        def check(s):check_deck(s,cell['ins'],cell['outs'],states)
        check(text)
        for a,b in [('recv_Z0_0','recv_Z0_1'),('nfin=3','nfin=2'),
                    ('4.250000000000e-10','4.050000000000e-10'),('XLOAD_Z2_2','* removed')]:
            with self.subTest(old=a),self.assertRaises(AssertionError):check(text.replace(a,b))

    def test_all_rows_and_outer_bounds(self):
        for name in p.d.ORDER:
            file=ROOT/'layout'/name/(name+'.gds')
            with self.subTest(name=name):
                g=geometry(file)
                self.assertAlmostEqual(g['cell_height_um'],.270)
                self.assertAlmostEqual(g['height_um'],.314)
                self.assertEqual(g['bbox_um'],[0,-.022,g['width_um'],.292])
                polys=gds_shapes(file)
                rails=[s['xy'] for s in polys if s['layer']==19 and s['xy'][0][0]==0 and s['xy'][2][0]==g['width_um']]
                self.assertEqual(len(rails),2)
                centers=sorted((r[0][1]+r[2][1])/2 for r in rails)
                self.assertAlmostEqual(centers[1]-centers[0],.270)
                cut_y=[y for s in polys if s['layer']==10 for x,y in s['xy']]
                self.assertEqual([min(cut_y),max(cut_y)],[-.022,.292])
                self.assertAlmostEqual(g['area_um2'],g['width_um']*.314)
