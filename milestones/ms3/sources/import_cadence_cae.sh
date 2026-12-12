#!/usr/bin/env bash
set -eo pipefail
package_dir=$(cd -- "$(dirname -- "$0")/.." && pwd)
if ! type module >/dev/null 2>&1; then source /etc/profile.d/95-lmod.sh; fi
module load courses/ece555/asap7-cadence-calibre
cd "$package_dir"
mkdir -p cadence evidence/images
cd cadence
cat > import.lib <<'CDS'
SOFTINCLUDE $CDSHOME/share/cdssetup/cds.lib
DEFINE asap7_TechLib $PDK_DIR/cdslib/asap7_TechLib
DEFINE NEURON_MS3 ./NEURON_MS3
CDS
if [ ! -e .cdsinit ]; then ln -s "$PDK_DIR/cdslib/setup/cdsinit" .cdsinit; fi
cadence-run "$(type -P strmin)" -cdslib import.lib -library NEURON_MS3 -strmFile ../layout/ms3_cells.gds -attachTechFileOfLib asap7_TechLib -layerMap "$PDK_DIR/cdslib/asap7_TechLib/asap7_TechLib.layermap" -logFile import.log -summaryFile import_summary.txt >import_stdout.log 2>&1
printf '%s\n' 'DEFINE NEURON_MS3 ./NEURON_MS3' > cds.lib
tail -10 import.log
