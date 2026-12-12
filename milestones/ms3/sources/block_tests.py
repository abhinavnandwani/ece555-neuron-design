"""Build ten exhaustive schematic tests under the same FO4 and slew settings."""
import json,hashlib
from prepare import ROOT, d, FO4, write_library, write_deck, cell_states
from timing import MODEL

out=ROOT/'runs'/'blocks'
out.mkdir(parents=True,exist_ok=False)
ports=write_library(out/'neuron_ms1.sp')
m=dict(functional={},timing=[],vdd_V=.9,temperature_C=25,load=FO4,edge_ps=25,
       interval_ps=400,max_step_ps=1)
for cell in d.ORDER[:-1]:
    states=cell_states(cell)
    name='functional_'+cell.lower()
    write_deck(out/(name+'.sp'),cell,states,ports,MODEL)
    m['functional'][name]=dict(cell=cell,states=states)
m['decks_sha256']={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in out.glob('*.sp')}
(out/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
