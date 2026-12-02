#!/usr/bin/env bash
set -eo pipefail
package_dir=$(cd -- "$(dirname -- "$0")/.." && pwd)
cell=${1:?Usage: bash sources/verify_layout_cae.sh CELL}
if ! type module >/dev/null 2>&1; then source /etc/profile.d/95-lmod.sh; fi
module load courses/ece555/asap7-cadence-calibre
calibre_bin=$(type -P calibre)
test -x "$calibre_bin"
export VAR_M6_YOFFSET=0 VAR_M4_YOFFSET=0 VAR_M5_XOFFSET=0 VAR_M7_XOFFSET=0
cd "$package_dir/layout/$cell"
mkdir -p drc lvs
cp test.gds drc/test.gds
printf 'INCLUDE "%s/calibre/ruledirs/drc/drcRules_calibre_asap7.rul"\n' "$PDK_DIR" > drc/drc.ctl
cat >lvs/lvs.ctl <<EOF
LAYOUT PATH "../$cell.gds"
LAYOUT PRIMARY "$cell"
LAYOUT SYSTEM GDSII
SOURCE PATH "../$cell.cdl"
SOURCE PRIMARY "$cell"
SOURCE SYSTEM SPICE
LVS POWER NAME "VDD"
LVS GROUND NAME "VSS"
INCLUDE "$PDK_DIR/calibre/ruledirs/lvs/lvsRules_calibre_asap7.rul"
EOF
(cd drc; timeout 180 mentor-run "$calibre_bin" -drc -hier drc.ctl >drc.log 2>&1)
(cd lvs; timeout 180 mentor-run "$calibre_bin" -lvs -hier -spice extracted.sp -automatch lvs.ctl >lvs.log 2>&1)
python3 - <<'PY'
from pathlib import Path
import re,json
d=Path('drc/drc_report').read_text();l=Path('lvs/mask.lvs.rep').read_text()
rules=re.findall(r'RULECHECK (\S+).*?TOTAL Result Count\s*=\s*(\d+)',d)
errors={n:int(v) for n,v in rules if int(v)}
result=dict(drc_rule_count=len(rules),drc_errors=errors,lvs_correct='CORRECT' in l and 'INCORRECT' not in l)
Path('verification.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))
raise SystemExit(0 if rules and not errors and result['lvs_correct'] else 1)
PY
