#!/usr/bin/env bash
set -eo pipefail
package_dir=$(cd -- "$(dirname -- "$0")/.." && pwd)
if ! type module >/dev/null 2>&1; then source /etc/profile.d/95-lmod.sh; fi
module load synopsys/suite
export PDK_DIR=/srv/auto/apps-store/data/asap7PDK-2022/asap7PDK_r1p7
export SINGULARITY_BINDPATH="$PDK_DIR:$PDK_DIR:ro"
hspice_bin=$(type -P hspice)
python3 "$package_dir/sources/postlayout_cae.py" prepare
cd "$package_dir/runs/postlayout-20261201"
for name in functional_neuron worst_schematic worst_extracted; do
 synopsys-run "$hspice_bin" -i "$name.sp" -o "$name" >"$name.run.log" 2>&1
done
python3 "$package_dir/sources/postlayout_cae.py" check
