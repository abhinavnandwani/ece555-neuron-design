#!/usr/bin/env python3
"""Capture real Calibre report excerpts in X11 terminal windows, not RVE UI."""
from pathlib import Path
import argparse, os, subprocess, time, re, shlex, json
ap=argparse.ArgumentParser();ap.add_argument('--pex-dir',default='pex');ap.add_argument('--extraction-only',action='store_true');args=ap.parse_args()
root=Path(__file__).resolve().parents[1]
img=root/'evidence/images';img.mkdir(parents=True,exist_ok=True)
display=os.environ['DISPLAY']
def shot(name,title,cmd,rows=48):
    proc=subprocess.Popen(['xterm','-display',display,'-title',title,'-fa','DejaVu Sans Mono','-fs','12','-bg','white','-fg','black','-geometry',f'105x{rows}+0+0','-e','bash','-c',cmd+'; sleep 45'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        for _ in range(30):
            time.sleep(.2)
            tree=subprocess.check_output(['xwininfo','-display',display,'-root','-tree'],text=True)
            m=re.search(r'(0x[0-9a-f]+) "'+re.escape(title)+'"',tree)
            if m:break
        else:raise RuntimeError('No window '+title)
        time.sleep(.7)
        subprocess.run(['import','-display',display,'-window',m[1],str(img/name)],check=True)
    finally:
        proc.terminate();proc.wait(timeout=5)
for cell in ([] if args.extraction_only else json.loads((root/'layout/metadata.json').read_text())):
    path=root/'layout'/cell
    r=json.loads((path/'verification.json').read_text())
    assert r['drc_rule_count']==334 and not r['drc_errors'] and r['lvs_correct'],(cell,r)
    cmd=f'cd {shlex.quote(str(path))}; '+"printf 'Calibre DRC report excerpt (test.gds = TOPCELL wrapper)\\n\\n'; head -n 13 drc/drc_report; tail -n 9 drc/drc_report; printf '\\nCalibre LVS report excerpt\\n'; awk 'NF' lvs/mask.lvs.rep | head -n 23"
    shot('verification_'+cell+'.png','MS3 '+cell+' Calibre DRC and LVS',cmd,52)
p=root/'layout/NEURON'/args.pex_dir
if not (p/'NEURON.pex.report').exists():
    print('Captured verification windows; extraction report not available yet.');raise SystemExit(0)
shot('extraction_NEURON.png','MS3 NEURON Calibre xACT extraction',f'cd {shlex.quote(str(p))}; '+"printf 'Calibre xACT RC extraction report excerpt\\n\\n'; awk 'NF' NEURON.pex.report | head -n 28; printf '\\nExtraction completion log\\n'; tail -n 14 pex_xact.log",49)
print('Captured 11 verification windows and one extraction window.')
