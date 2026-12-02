#!/usr/bin/env python3
"""Check completed Calibre extraction in the current directory."""
from pathlib import Path
import sys,re,json,hashlib
cell=sys.argv[1]
net=Path(cell+'.pex.netlist').read_text()
log=Path('pex_xact.log').read_text()
lvs=Path(cell+'.lvs.report').read_text()
assert 'HSPICE ASCII CREATION DONE' in log and 'EXTRACTION TOTAL CPU TIME' in log,'Extraction did not complete'
warn=re.search(r'xACT Warnings\s*=\s*(\d+)',log)
err=re.search(r'xACT Errors\s*=\s*(\d+)',log)
assert warn and err and int(err[1])==0,'Missing or nonzero extraction error summary'
r=dict(cell=cell,lvs_correct='CORRECT' in lvs and 'INCORRECT' not in lvs,
       resistor_count=len(re.findall(r'^r\S+',net,re.M|re.I)),
       capacitor_count=len(re.findall(r'^c\S+',net,re.M|re.I)),
       mos_count=len(re.findall(r'^m\S+',net,re.M|re.I)),
       warning_count=int(warn[1]),error_count=int(err[1]),
       warnings=re.findall(r'^WARNING:.*',log,re.M),
       netlist_sha256=hashlib.sha256(net.encode()).hexdigest())
Path('extraction_summary.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(r))
assert r['lvs_correct'] and r['resistor_count']>0 and r['capacitor_count']>0,r
assert not re.search(r'xACT Errors\s*(?:=|:)\s*[1-9]',log),r
