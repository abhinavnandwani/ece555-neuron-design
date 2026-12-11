#!/usr/bin/env bash
set -eo pipefail
package_dir=$(cd -- "$(dirname -- "$0")/.." && pwd)
if ! type module >/dev/null 2>&1; then source /etc/profile.d/95-lmod.sh; fi
module load courses/ece555/asap7-cadence-calibre
cd "$package_dir"
mkdir -p cadence evidence/images
cd cadence
cat > cds.lib <<'CDS'
SOFTINCLUDE $CDSHOME/share/cdssetup/cds.lib
DEFINE asap7_TechLib $PDK_DIR/cdslib/asap7_TechLib
DEFINE NEURON_MS3 ./NEURON_MS3
CDS
if [ ! -e .cdsinit ]; then ln -s "$PDK_DIR/cdslib/setup/cdsinit" .cdsinit; fi
cadence-run "$(type -P strmin)" -library NEURON_MS3 -strmFile ../layout/ms3_cells.gds -attachTechFileOfLib asap7_TechLib -layerMap "$PDK_DIR/cdslib/asap7_TechLib/asap7_TechLib.layermap" -logFile import.log -summaryFile import_summary.txt >import_stdout.log 2>&1
python3 - <<'PY'
import json
from pathlib import Path
r=Path.cwd().parent
meta=json.loads((r/'layout/metadata.json').read_text())
lines=['envSetVal("graphic" "maskLayoutDefaultApp" \'string "Layout Viewer")',
       'hiRegTimer("when(boundp(\'_icLicLicenseQuestionDBox) hiDBoxOK(_icLicLicenseQuestionDBox))" 30)']
for cell,m in meta.items():
 w=m['width_nm']/1000; h=m['height_nm']/1000
 lines += [f'w=geOpen(?lib "NEURON_MS3" ?cell "{cell}" ?view "layout" ?mode "r")',
           'hiResizeWindow(w list(0:0 1440:900))',
           f'hiZoomIn(w list(list({-.03*w} {-0.05*h}) list({1.03*w} {1.05*h})))',
           'hiRedraw(w)',f'hiExportImage(?fileName "{r}/evidence/images/layout_{cell}.png" ?window w)',
           'hiCloseWindow(w)']
lines += ['w=geOpen(?lib "NEURON_MS3" ?cell "NEURON" ?view "layout" ?mode "r")',
          'hiResizeWindow(w list(0:0 1440:900))',
          'hiZoomIn(w list(list(-0.03 -0.04) list(1.90 1.55)))',
          'hiRedraw(w)',f'hiExportImage(?fileName "{r}/evidence/images/layout_NEURON_detail.png" ?window w)',
          'exit()']
Path('capture.il').write_text('\n'.join(lines)+'\n')
PY
if [ "${CAPTURE_NATIVE:-0}" = 1 ]; then
timeout 240 xvfb-run -a -s '-screen 0 1600x1000x24' cadence-run "$(type -P virtuoso)" -nocdsinit -cdslib "$package_dir/cadence/cds.lib" -log "$package_dir/cadence/virtuoso.log" -replay "$package_dir/cadence/capture.il" > capture.log 2>&1
test -s "$package_dir/evidence/images/layout_NEURON.png"
printf 'Cadence import and image export finished.\n'
tail -n 12 import.log
tail -n 12 capture.log
fi
