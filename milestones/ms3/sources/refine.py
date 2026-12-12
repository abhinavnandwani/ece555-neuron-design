#!/usr/bin/env python3
"""Check and summarize 0.25 ps paired extracted timing runs."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import check_results as c
import prepare as p

def check(path,save=True):
    m=json.loads((path/'manifest.json').read_text());text=(path/'path.lis').read_text()
    assert re.search(r'job (?:concluded|ended)',text,re.I) and not re.search(r'\*\*\s*error|job aborted',text,re.I)
    for name,digest in m['decks_sha256'].items():assert hashlib.sha256((path/name).read_bytes()).hexdigest()==digest
    assert not c.check_samples(text,m['functional']['path']['states'])
    waves=c.waveforms(text);before,after=m['pair'];a,b=p.encode(before),p.encode(after)
    changed=[name for name in a if a[name]!=b[name]]
    launches=[c.crossings(waves[name.lower()],p.INTERVAL-1e-12,p.INTERVAL+p.EDGE+1e-12)[0] for name in changed]
    assert max(launches)-min(launches)<1e-15
    launch=launches[0]
    edges={name:c.crossings(waves[name.lower()],launch,800e-12) for name in ['Z2','Z1','Z0']}
    t,pin=max((t,pin) for pin,ts in edges.items() for t in ts)
    probe={name:[(t-launch)*1e12 for t in c.crossings(waves['xdut.'+node.lower()],launch,800e-12)] for name,node in m['probe_nodes'].items()}
    report=dict(pair=m['pair'],changed_inputs=changed,delay_ps=(t-launch)*1e12,last_output=pin,
                launch_s=launch,crossing_s=t,output_crossings_ps={k:[(s-launch)*1e12 for s in v] for k,v in edges.items()},
                probe_crossings_ps=probe,probe_nodes=m['probe_nodes'],max_step_ps=.25,
                listing_sha256=hashlib.sha256((path/'path.lis').read_bytes()).hexdigest())
    if save:(path/'refined_timing.json').write_text(json.dumps(report,indent=2)+'\n')
    return report

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('directories',nargs='+',type=Path);args=ap.parse_args()
    for path in args.directories:
        r=check(path);print(path.name,r['delay_ps'],r['pair'])
