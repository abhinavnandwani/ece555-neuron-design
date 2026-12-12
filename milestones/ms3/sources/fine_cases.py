#!/usr/bin/env python3
"""Re-simulate both sweep maxima on each extracted layout, even if they differ."""
from pathlib import Path
import json
import subprocess
import sys
from timing import generate
from refine import check

ROOT=Path(__file__).resolve().parents[1]


def main():
    cases=[]
    for source in ('baseline','optimized'):
        result=json.loads((ROOT/'runs'/(source+'-full')/'checked_results.json').read_text())
        assert result['passed'] and sum(r['output_changes'] for r in result['timing'])==816
        worst=result['worst_output_changing_transition']
        pair=[worst['before'],worst['after']]
        if any(case['pair']==pair for case in cases):
            cases[0]['label']='Both sweep maxima'
            continue
        case=dict(label=source.title()+' sweep maximum',pair=pair)
        for design in ['baseline','optimized']:
            net=ROOT/('baseline' if design=='baseline' else 'layout')/'NEURON/pex/NEURON.pex.netlist'
            run=ROOT/'runs'/f'refine-{design}-{source}'
            if not run.exists():
                generate(net,run,pair)
            m=json.loads((run/'manifest.json').read_text())
            assert m['pair']==pair and m['max_step_ps']==.25
            if not (run/'checked_results.json').exists():
                subprocess.run(['bash',str(ROOT/'sources/run_timing_cae.sh'),str(run)],check=True)
            r=check(run)
            print(run.name,r['delay_ps'],r['last_output'],flush=True)
            case[design+'_dir']=run.name
        cases.append(case)
    (ROOT/'evidence').mkdir(exist_ok=True)
    (ROOT/'evidence/refinement_index.json').write_text(json.dumps(dict(cases=cases),indent=2)+'\n')


if __name__=='__main__':main()
