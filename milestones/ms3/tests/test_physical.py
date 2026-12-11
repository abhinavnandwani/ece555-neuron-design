"""Independent geometric guards for issues found in Calibre iterations."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'sources'))
from analyze import gds_shapes, geometry, extraction
ROOT=Path(__file__).resolve().parents[1]

class PhysicalEvidence(unittest.TestCase):
    def test_saved_gds_boundary_contains_geometry(self):
        for path in (ROOT/'layout').glob('*/*.gds'):
            if path.name!='test.gds':self.assertGreater(geometry(path)['area_um2'],0)

    def test_m4_tracks_and_neighbor_tips(self):
        for path in (ROOT/'layout').glob('*/*.gds'):
            if path.name=='test.gds':continue
            rects=[]
            for s in gds_shapes(path):
                if s['layer']!=40:continue
                xs,ys=zip(*s['xy']);l,r=min(xs)*1000,max(xs)*1000;b,t=min(ys)*1000,max(ys)*1000
                self.assertAlmostEqual((b/48)%1,0,places=5,msg=str(path))
                self.assertAlmostEqual(t-b,24,places=5)
                rects.append((l,r,(b+t)/2))
            for i,(l,r,y) in enumerate(rects):
                for a,b,z in rects[:i]:
                    if abs(y-z)>48.01:continue
                    gap=max(l-b,a-r);overlap=min(r,b)-max(l,a)
                    if abs(y-z)<.01:self.assertGreaterEqual(gap,39.99)
                    elif gap<39.99:
                        self.assertGreaterEqual(overlap,43.99)
                        self.assertGreaterEqual(min(abs(l-a),abs(r-b)),39.99)

if __name__=='__main__':unittest.main()
