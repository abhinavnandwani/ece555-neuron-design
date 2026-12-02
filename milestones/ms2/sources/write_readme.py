#!/usr/bin/env python3
"""Write the package README from the saved results."""
import json
import prepare as p

root = p.ROOT
pex = json.loads((root / 'layout/NEURON/pex/extraction_summary.json').read_text())
timing = json.loads((root / 'runs/postlayout-20261201/refined_timing.json').read_text())
(root / 'README.md').write_text(f'''# ECE 555 Milestone 2

Group 20: Arihan Yadav, Abhinav Nandwani, Jackson Ryan. December 1, 2026.

This package contains the layout and verification files for the 112-transistor
MS1 neuron. The circuit uses ASAP7 RVT devices with 2-fin NMOS, 3-fin PMOS and
20 nm gate length. The flat neuron layout is 15.336 by 1.440 micrometers
(22.08384 square micrometers).

## Results

| Check | Result |
| --- | --- |
| DRC | 0 violations in 334 checks for each of 11 cells |
| LVS | CORRECT for all 11 cells |
| Schematic functional tests | All 11 testbenches pass; neuron 243/243 cases |
| Extracted functional tests | Neuron 243/243 cases |
| Schematic timing sweep | 1,944 transitions; 39.604 ps maximum |
| Selected input, 0.25 ps timestep | {timing['worst_schematic']['delay_ps']:.3f} ps schematic; {timing['worst_extracted']['delay_ps']:.3f} ps extracted |
| Calibre xACT | {pex['resistor_count']:,} resistors, {pex['capacitor_count']:,} capacitors; 0 errors, 6 warnings |

The timing input is X0: +1 to 0, with W0=-1, X1=0, W1=+1 and B=+1.
The expected output changes from 000 to 001. The sweep holds weights and bias
fixed and changes the inputs simultaneously. Extracted timing covers this
selected input; a full extracted timing sweep remains to be done.

Simulation conditions are RVT TT, 25 C, VDD=0.9 V, a 1 fF load on each output,
and ideal PWL input sources with 5 ps edges. Each state is held for 400 ps and
sampled at 360 ps. The accepted ranges are -0.09 to 0.09 V for logic 0 and
0.81 to 0.99 V for logic 1. VDD/VSS parasitics are excluded from extraction.
The six PDK warnings are listed in the extraction log.

## Files

| Directory | Contents |
| --- | --- |
| `sources/` | Circuit, layout, simulation and report scripts |
| `tests/` | Eight tests for circuit equivalence, coverage and result parsing |
| `build/` | Testbench inputs and the 243-case expected-output CSV |
| `layout/<cell>/` | GDS, CDL, geometry, DRC and LVS results |
| `layout/NEURON/pex/` | Extracted RC netlist, settings, reports and database |
| `cadence/NEURON_MS2/` | Imported Cadence layout library |
| `runs/functional-20261201-03/` | Schematic functional and timing simulations |
| `runs/postlayout-20261201/` | Extracted functional test and selected-input timing |
| `evidence/` | Figures, screenshots, result summaries and file checksums |

The ZIP contains the report beside the `Milestone 2/` directory. The netlist
backup is `layout/NEURON/pex/NEURON.pex.netlist`. Its SHA-256 is
`{pex['netlist_sha256']}`.

The layout figures are rendered from GDS. The DRC/LVS and extraction figures
are terminal screenshots of the Calibre reports. All eleven cells imported
into Cadence; graphical capture encountered a layout-viewer license prompt.
The PDK itself is not included.

## Check the saved results

Run from this directory with Python 3:

```sh
python3 -m unittest discover -s tests -v
python3 sources/check_results.py --build runs/functional-20261201-03 --runs runs/functional-20261201-03
python3 sources/postlayout_cae.py check
```

To regenerate simulation inputs or a separate copy of the layout:

```sh
python3 sources/prepare.py
python3 sources/layout.py --out layout-regenerated
```

Licensed runs require the course ASAP7 environment on CAE. Use
`bash sources/run_cae.sh runs/new-schematic all` for a new schematic run.
`verify_layout_cae.sh CELL` checks the GDS in `layout/CELL/`.
`extract_cae.sh NEURON` runs xACT and refuses to overwrite an existing `pex/`
directory. Preserve the saved results before starting another extraction.

The runner uses an absolute HSPICE executable path because the CAE container
resets PATH. The shell scripts omit nounset because the module initialization
reads unset variables. Extraction uses four workers and a 30-minute limit;
the saved run completed in 453 seconds.

Report generation requires numpy, matplotlib and reportlab:

```sh
python3 sources/render_layout.py
python3 sources/plot_results.py
python3 sources/build_report.py --output ../ECE555_Milestone2_Layout_Verified.pdf
```

## Source

The circuit is the group's MS1 design at repository commit
`2f57902123a4c45c011b1691d22449cb3b9902db`. The original circuit file and Cadence
netlist are retained in `sources/`. The older 106T experiment is a different
circuit. Codex assisted with the MS2 scripts, analysis and report preparation.
''')
print('README updated.')
