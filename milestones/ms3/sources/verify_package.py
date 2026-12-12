#!/usr/bin/env python3
"""Recompute saved evidence in temporary storage and check archive hashes before and after."""
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
from analyze import compare
from finalize import ROOT, audit, sha
from refine import check


def hashes():
    manifest=json.loads((ROOT/'evidence/artifact_manifest.json').read_text())
    for name,rec in manifest.items():
        p=ROOT/name
        assert p.stat().st_size==rec['bytes'] and sha(p)==rec['sha256'],name
    print(len(manifest),'file hashes match',flush=True)


def equivalent(a,b):
    if isinstance(a,dict):return a.keys()==b.keys() and all(equivalent(a[k],b[k]) for k in a)
    if isinstance(a,list):return len(a)==len(b) and all(equivalent(i,j) for i,j in zip(a,b))
    if isinstance(a,float):return math.isclose(a,b,rel_tol=1e-12,abs_tol=1e-12)
    return a==b


def main():
    if not __debug__:raise RuntimeError('Run checks with Python assertions enabled')
    hashes()
    assert equivalent(audit(),json.loads((ROOT/'evidence/acceptance.json').read_text()))
    comparison=compare(ROOT/'baseline/NEURON',ROOT/'layout/NEURON')
    assert equivalent(comparison,json.loads((ROOT/'evidence/comparison.json').read_text()))
    with tempfile.TemporaryDirectory() as tmp:
        for d in sorted((ROOT/'runs').iterdir()):
            if not (d/'manifest.json').is_file():continue
            output=Path(tmp)/(d.name+'.json')
            subprocess.run([sys.executable,'-B',str(ROOT/'sources/check_results.py'),
                            '--build',str(d),'--runs',str(d),'--output',str(output)],check=True)
            assert equivalent(json.loads(output.read_text()),json.loads((d/'checked_results.json').read_text())),d
            if d.name.startswith('refine-'):
                assert equivalent(check(d,save=False),json.loads((d/'refined_timing.json').read_text()))
    hashes()
    print('Verified row geometry, DRC/LVS, extraction, FO4 decks and all saved HSPICE listings.')


if __name__=='__main__':main()
