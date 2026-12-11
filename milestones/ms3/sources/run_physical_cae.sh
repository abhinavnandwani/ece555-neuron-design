#!/usr/bin/env bash
set -eo pipefail
cd -- "$(dirname -- "$0")/.."
for cell in NEURON INV NAND2 NOR2 NOR3 XNOR2 AOI211 TIELO FA_MIRROR MULT2 RELU; do
  bash sources/verify_layout_cae.sh "$cell"
done
bash sources/extract_cae.sh NEURON
