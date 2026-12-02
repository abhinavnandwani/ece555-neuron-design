#!/usr/bin/env bash
set -eo pipefail
# Run from CAE after transferring this package. Outputs never overwrite build/.
package_dir=$(cd -- "$(dirname -- "$0")/.." && pwd)
run_dir=${1:?Usage: bash sources/run_cae.sh NEW_RUN_DIRECTORY [functional|all]}
mode=${2:-functional}
if [[ "$mode" != functional && "$mode" != all ]]; then
  echo 'Mode must be functional or all' >&2; exit 2
fi
if [[ -e "$run_dir" ]]; then
  echo 'Choose a new run directory to preserve existing evidence.' >&2; exit 2
fi
if ! type module >/dev/null 2>&1; then source /etc/profile.d/95-lmod.sh; fi
module load synopsys/suite
hspice_bin=$(type -P hspice)
test -x "$hspice_bin"
export PDK_DIR=${PDK_DIR:-/srv/auto/apps-store/data/asap7PDK-2022/asap7PDK_r1p7}
export SINGULARITY_BINDPATH="$PDK_DIR:$PDK_DIR:ro${SINGULARITY_BINDPATH:+,$SINGULARITY_BINDPATH}"
model="$PDK_DIR/models/hspice/7nm_TT_160803.pm"
test -s "$model"
python3 "$package_dir/sources/prepare.py" --model "$model"
mkdir -p -- "$run_dir"
cp "$package_dir"/build/*.sp "$package_dir/build/manifest.json" "$run_dir/"
cd -- "$run_dir"
decks=(functional_*.sp)
if [[ "$mode" == all ]]; then decks+=(timing_*.sp); fi
for deck in "${decks[@]}"; do
  name=${deck%.sp}
  # The current container runscript resets PATH; use the module-resolved binary.
  synopsys-run "$hspice_bin" -i "$deck" -o "$name" >"$name.run.log" 2>&1
done
check_args=()
if [[ "$mode" == functional ]]; then check_args+=(--functional-only); fi
python3 "$package_dir/sources/check_results.py" --build "$PWD" --runs "$PWD" "${check_args[@]}"
