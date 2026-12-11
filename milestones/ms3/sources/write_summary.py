#!/usr/bin/env python3
"""Write the handoff from verified result files."""
import json
from pathlib import Path
R=Path(__file__).resolve().parents[1]
c=json.loads((R/'evidence/comparison.json').read_text());a,b=c['baseline'],c['optimized']
t={k:json.loads((R/'runs'/f/'checked_results.json').read_text())['worst_output_changing_transition'] for k,f in [('baseline','baseline-full'),('optimized','optimized-full')]}
pex=json.loads((R/'layout/NEURON/pex/extraction_summary.json').read_text())
text=f'''# ECE 555 Milestone 3

Group 20: Arihan Yadav, Abhinav Nandwani, Jackson Ryan. December 10, 2026.

The optimized layout preserves the exact 112T MS1/MS2 circuit and its 2-fin
NMOS / 3-fin PMOS sizing. It reduces pair pitch, shortens the vertical routing
channel, reorders transistor pairs to reduce signal-net span, and places signal
buses below the power buses. All eleven cells pass DRC and LVS.

| Result | Milestone 2 | Milestone 3 |
| --- | ---: | ---: |
| Boundary dimensions (um) | 15.336 x 1.440 | 12.312 x 1.200 |
| Boundary area (um^2) | {a['area_um2']:.5f} | {b['area_um2']:.5f} |
| Unique extracted capacitor sum (fF) | {a['unique_cap_sum_fF']:.6f} | {b['unique_cap_sum_fF']:.6f} |
| Grounded capacitance (fF) | {a['ground_cap_fF']:.6f} | {b['ground_cap_fF']:.6f} |
| Coupling capacitance, counted once (fF) | {a['unique_coupling_cap_fF']:.6f} | {b['unique_coupling_cap_fF']:.6f} |
| Maximum output-changing extracted sweep delay (ps) | {t['baseline']['delay_ps']:.6f} | {t['optimized']['delay_ps']:.6f} |
| Extracted functional states | 243/243 | 243/243 |
| Fixed-weight directed input transitions | 1,944 | 1,944 |

The full sweeps contain 816 output-changing transitions. They use RVT TT at
25 C, VDD=0.9 V, 1 fF on each output, 5 ps ideal PWL edges, 400 ps state
intervals and 1 ps maximum timestep. Output samples must be within 10% of the
supply rails. Delay is the last output 50% crossing after the input 50%
crossing, including hazards. Selected vectors are also run as isolated
two-state tests at 0.25 ps; see `evidence/refinement_index.json` and the
corresponding `refined_timing.json` files. This is a fixed-weight sweep, not
a PVT, input-skew, load, or weight-reprogramming characterization.

The final xACT netlist has 112 MOS devices, {pex['resistor_count']:,} resistors
and {pex['capacitor_count']:,} capacitors, with zero extraction errors and six
PDK warnings. Both extractions use the same typical_27 corner and exclude
VDD/VSS RC. The unique C sum counts each explicit capacitor once. The sum of
per-net C counts coupling at both endpoints. These sums exclude transistor
compact-model intrinsic capacitance and the external output loads.

## Files

- `layout/`: final GDS, CDL, geometry, DRC/LVS reports, and extracted netlist.
- `baseline/NEURON/`: unchanged MS2 GDS and extraction used for comparison.
- `cadence/NEURON_MS3/`: imported OpenAccess layout library; import log has
  zero errors and the standard read-only technology warning.
- `runs/`: simulator decks, expected states, text waveforms and checks.
- `evidence/`: comparison data, verification screenshots, acceptance audit,
  reproducibility check, file manifest and SHA-256 checksums.
- `sources/`, `tests/`: generation, analysis, report and verification code.

The final netlist is `layout/NEURON/pex/NEURON.pex.netlist`.
SHA-256: `{pex['netlist_sha256']}`.

Layout figures are rendered from GDS. DRC/LVS and extraction screenshots show
actual Calibre report excerpts in X11 terminals. No RVE or Virtuoso GUI
screenshot is claimed. The PDK is not included. Load the course environment
and use `cadence/cds.lib` to open the native library.

## Check saved results

Run from this directory:

```sh
python3 -m unittest discover -s tests -v
python3 sources/check_results.py --build runs/baseline-full --runs runs/baseline-full
python3 sources/check_results.py --build runs/optimized-full --runs runs/optimized-full
python3 sources/analyze.py baseline/NEURON layout/NEURON evidence/comparison.json
```

`sources/finalize.py` additionally checks raw DRC/LVS reports, the DRC GDS
copies, extracted netlist, simulator listing hashes, boundaries, and the
ground/coupling capacitance reconciliation before creating the archive.

## Regenerate or rerun

Geometry and analysis use Python's standard library. Report generation also
needs the packages in `requirements.txt`.

```sh
python3 sources/layout.py --out layout-regenerated
python3 sources/figures.py
python3 sources/build_report.py --output Group20_ECE555_Milestone3.pdf
```

For new physical verification on CAE, make a separate directory so the saved
results are preserved, put `sources/` and newly generated `layout/` in it,
then run `bash sources/run_physical_cae.sh`. Extraction refuses to overwrite
an existing directory. For a new extracted sweep:

```sh
python3 sources/timing.py layout/NEURON/pex/NEURON.pex.netlist runs/new-sweep
bash sources/run_timing_cae.sh runs/new-sweep
```

The run script uses two HSPICE jobs and disables binary waveform dumps with
`post=0`; all required output waveforms are in the text listings. The first
baseline attempt used `post=2` and filled the CAE home quota. Its redundant
binary traces were removed, valid completed listings were preserved, and
incomplete cases were rerun in `runs/baseline-recovered` on CAE. That complete
recovered run is packaged here as `runs/baseline-full`. Extraction was rerun
in `layout/NEURON/pex-recovered` on CAE and packaged here as `pex`.
The original MS2 files remain unchanged.

The PDF and this package were prepared for group review. Canvas submission
is separate. Codex assisted with the optimization scripts, verification,
analysis and report preparation.
'''
(R/'README.md').write_text(text)
print(R/'README.md')
