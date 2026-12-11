#!/usr/bin/env python3
"""Check saved results, record file hashes and build the supporting ZIP."""
from pathlib import Path
import json,hashlib,zipfile,subprocess,sys
import prepare as p
r=p.ROOT;repo=r.parents[1]
sim=json.loads((r/'runs/functional-20261201-03/checked_results.json').read_text());assert sim['passed'] and len(sim['checked'])==38
post=json.loads((r/'runs/postlayout-20261201/checked_results.json').read_text());assert post['passed']
pex=json.loads((r/'layout/NEURON/pex/extraction_summary.json').read_text());assert pex['lvs_correct'] and pex['mos_count']==112
assert hashlib.sha256((r/'layout/NEURON/pex/NEURON.pex.netlist').read_bytes()).hexdigest()==pex['netlist_sha256']
for folder,receipt in [('functional-20261201-03',sim),('postlayout-20261201',post)]:
 run=r/'runs'/folder
 manifest=json.loads((run/'manifest.json').read_text())
 for name,digest in manifest['decks_sha256'].items():assert hashlib.sha256((run/name).read_bytes()).hexdigest()==digest,name
 for item in receipt['checked']:assert hashlib.sha256((run/(item['deck']+'.lis')).read_bytes()).hexdigest()==item['listing_sha256'],item['deck']
for cell in p.d.ORDER:
 v=json.loads((r/'layout'/cell/'verification.json').read_text());assert v['drc_rule_count']==334 and not v['drc_errors'] and v['lvs_correct']
res=subprocess.run([sys.executable,'-m','unittest','discover','-s',str(r/'tests'),'-v'],capture_output=True,text=True)
(r/'evidence/software_tests.txt').write_text(res.stdout+res.stderr);assert res.returncode==0
report=repo/'output/pdf/ECE555_Milestone2_Layout_Verified.pdf';assert report.stat().st_size>100000
(r/'evidence/acceptance.json').write_text(json.dumps({
 'milestone':2,'ready_for_group_review':True,'submitted_to_canvas':False,
 'circuit_transistors':112,'drc_cells':11,'drc_checks_per_cell':334,'drc_violations':0,
 'lvs_correct_cells':11,'schematic_decks_passed':38,'neuron_legal_states_passed':243,
 'fixed_weight_directed_transitions':1944,'output_changing_transitions':816,
 'extracted_neuron_states_passed':243,'extraction':pex,
 'timing':json.loads((r/'runs/postlayout-20261201/refined_timing.json').read_text()),
 'report':str(report.relative_to(repo)),
 'native_layout_graphical_capture':'Unavailable license; GDS figures used and labeled',
 'evidence_screenshots':'Actual X11 terminal display of Calibre report excerpts'
},indent=2)+'\n')
files=[]
for root in ['sources','tests','build','layout','cadence','runs','evidence']:
 for f in sorted((r/root).rglob('*')):
  rel=f.relative_to(r)
  if not f.is_file() or f.is_symlink():continue
  if any(x.startswith('layout-iteration') or x=='__pycache__' for x in rel.parts):continue
  if f.name.endswith(('.cdslck','.cdslck.LCK','.pyc')) or '.cdslck' in f.name:continue
  if f.name in ['SHA256SUMS','artifact_manifest.json','cae-partial.tgz','cae-final.tgz'] or f.suffix in ('.tr0', '.tgz'):continue
  if any(x.startswith('extraction-timeout') for x in rel.parts):continue
  if 'svdb' in rel.parts or '.cadence' in rel.parts:continue
  files.append(f)
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
record={'milestone':'ECE555 MS2','date':'2026-12-01','ms1_repository_commit':'2f57902123a4c45c011b1691d22449cb3b9902db','files':{str(f.relative_to(r)):sha(f) for f in files},'report_sha256':sha(report)}
(r/'evidence/artifact_manifest.json').write_text(json.dumps(record,indent=2)+'\n')
(r/'evidence/SHA256SUMS').write_text(''.join(f'{digest}  {name}\n' for name,digest in record['files'].items()))
files.extend([r/'evidence/artifact_manifest.json',r/'evidence/SHA256SUMS'])
if (r/'README.md').is_file():files.append(r/'README.md')
archive=repo/'output/ECE555_Milestone2_Supporting_Files.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for f in files:z.write(f,'Milestone 2/'+str(f.relative_to(r)))
 z.write(report,report.name)
with zipfile.ZipFile(archive) as z:assert z.testzip() is None
print(json.dumps({'report':str(report),'archive':str(archive),'archive_bytes':archive.stat().st_size,'archive_sha256':sha(archive),'files':len(files)},indent=2))
