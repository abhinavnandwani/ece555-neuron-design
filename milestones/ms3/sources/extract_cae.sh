#!/usr/bin/env bash
set -eo pipefail
package_dir=$(cd -- "$(dirname -- "$0")/.." && pwd)
cell=${1:-NEURON}
pex_dir=${2:-pex}
[[ "$pex_dir" =~ ^pex[-a-zA-Z0-9_]*$ ]] || exit 2
if ! type module >/dev/null 2>&1; then source /etc/profile.d/95-lmod.sh; fi
module load courses/ece555/asap7-cadence-calibre
calibre_bin=$(type -P calibre)
export VAR_M6_YOFFSET=0 VAR_M4_YOFFSET=0 VAR_M5_XOFFSET=0 VAR_M7_XOFFSET=0
cd "$package_dir/layout/$cell"
test -s verification.json
python3 - <<'PY'
import json
r=json.load(open('verification.json'))
assert r['drc_rule_count']==334 and not r['drc_errors'] and r['lvs_correct'],r
PY
test ! -e "$pex_dir"
mkdir "$pex_dir"
cd "$pex_dir"
cat >pex.ctl <<EOF
LAYOUT PATH "../$cell.gds"
LAYOUT SYSTEM GDSII
LAYOUT PRIMARY "$cell"
SOURCE PATH "../$cell.cdl"
SOURCE SYSTEM SPICE
SOURCE PRIMARY "$cell"
PEX FIELDSOLVER MODE 600
PEX NETLIST "$cell.pex.netlist" HSPICE SOURCENAMES CLOCATION GROUND "VSS" RLAYER RLENGTH RLOCATION RTHICKNESS RVIACOUNT RWIDTH SINGLEFILE
MASK SVDB DIRECTORY "svdb" QUERY XACT CCI IXF NXF SLPH
PEX XACT PDB YES
LVS REPORT "$cell.lvs.report"
PEX REPORT "$cell.pex.report" SOURCENAMES
PEX EXTRACT EXCLUDE LAYOUTNAMES TOPLEVEL "VDD" "VSS"
PEX EXTRACT EXCLUDE SOURCENAMES TOPLEVEL "VDD" "VSS"
LVS POWER NAME "VDD"
LVS GROUND NAME "VSS"
DRC ICSTATION YES
INCLUDE "$PDK_DIR/calibre/ruledirs/rcx/rcxControl_calibre_asap7.rul"
EOF
timeout 300 mentor-run "$calibre_bin" -lvs -hier -spice "svdb/$cell.sp" -automatch pex.ctl >pex_lvs.log 2>&1
timeout 1800 mentor-run "$calibre_bin" -xact -3d -rcc -turbo 4 pex.ctl >pex_xact.log 2>&1
test -s "$cell.pex.netlist"
test -s "$cell.pex.report"
python3 "$package_dir/sources/check_extraction.py" "$cell"
