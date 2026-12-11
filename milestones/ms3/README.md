# Milestone 3: optimized layout

Group 20: Arihan Yadav, Abhinav Nandwani, Jackson Ryan. December 10, 2026.

- [Report](Group20_ECE555_Milestone3.pdf)
- [Supporting ZIP](ECE555_Milestone3_Supporting_Files.zip): native Cadence library, GDS/CDL, raw DRC/LVS and extraction reports, baseline comparison, HSPICE decks and listings, figures and scripts
- [Extracted RC netlist](netlist/NEURON.pex.netlist)
- [GDS for all eleven cells](layout/ms3_cells.gds) and [individual cell layouts](layout/)
- [Physical and simulation audit](evidence/acceptance.json), [area and capacitance comparison](evidence/comparison.json), and [file checksums](SHA256SUMS)

The optimized layout preserves the exact 112-transistor MS1/MS2 circuit,
with 2-fin NMOS, 3-fin PMOS and 20 nm gate length in ASAP7 RVT. Smaller pair
pitch, a shorter routing channel, reordered transistor pairs, and signal buses
below the power buses reduce area and parasitics. The nonzero-count path through
the multiplier, full adder and ReLU remains the limiting path in the refined
cases. The report includes internal-node waveforms and possible further improvements.

## Results

| Measurement | MS2 baseline | MS3 optimized | Reduction |
| --- | ---: | ---: | ---: |
| Boundary area (µm²) | 22.08384 | 14.77440 | 33.10% |
| Unique extracted capacitor sum (fF) | 39.362873 | 34.263472 | 12.95% |
| Grounded capacitance (fF) | 21.877375 | 19.284434 | 11.85% |
| Coupling capacitance, counted once (fF) | 17.485498 | 14.979038 | 14.33% |
| Maximum output-changing extracted sweep delay (ps) | 143.227312 | 125.982207 | 12.04% |

The final boundary is 12.312 × 1.200 µm. All eleven cells have zero violations
across 334 DRC checks and LVS CORRECT. Both extracted layouts pass all 243 legal
states and all 1,944 directed fixed-weight input transitions, including 816
output-changing transitions. Calibre xACT reports 112 MOS devices, 4,204 resistors,
5,458 capacitors, zero errors and six PDK warnings for the optimized layout.

The full extracted sweeps use RVT TT at 25 °C, VDD=0.9 V, 1 fF per output,
5 ps ideal PWL edges, 400 ps state intervals and a 1 ps maximum timestep.
Delay includes the last output 50% crossing after the input 50% crossing,
including hazards. Selected worst vectors from both layouts were rerun on both
layouts at 0.25 ps; the [refinement index](evidence/refinement_index.json) links
those saved runs. This is a fixed-weight comparison; PVT, input skew, other
loads and weight-reprogramming timing have not been characterized.

Both extractions use the same typical_27 corner and exclude VDD/VSS RC. The
unique capacitor sum counts each explicit capacitor once and excludes compact-model
intrinsic capacitance and the external output loads. Per-net capacitance counts
coupling at both endpoints and is reported separately.

Layout figures are rendered from GDS. Verification screenshots show actual Calibre
report excerpts in X11 terminals. All eleven cells imported into Cadence with zero
errors and the standard read-only technology warning. The PDK is not included.

## Check or reproduce the results

The [source scripts](sources/) and [ten software tests](tests/) are included
separately for review. From the repository root:

```sh
python3 -m unittest discover -s milestones/ms3/tests -v
(cd milestones/ms3 && shasum -a 256 -c SHA256SUMS)
mkdir -p build/ms3
unzip milestones/ms3/ECE555_Milestone3_Supporting_Files.zip -d build/ms3
cd "build/ms3/Milestone 3"
shasum -a 256 -c evidence/SHA256SUMS
python3 sources/check_results.py --build runs/baseline-full --runs runs/baseline-full
python3 sources/check_results.py --build runs/optimized-full --runs runs/optimized-full
python3 sources/analyze.py baseline/NEURON layout/NEURON evidence/comparison.json
```

The ZIP is self-contained and includes the unchanged MS2 GDS and extracted
netlist used for the comparison, so it does not depend on merging
[the MS2 PR](https://github.com/abhinavnandwani/ece555-neuron-design/pull/4).
Its README describes new CAE runs and report generation. Licensed EDA runs
require the course ASAP7 environment. To regenerate the figures and report,
install [requirements.txt](requirements.txt) and run the following from the
unpacked `Milestone 3/` directory:

```sh
python3 sources/figures.py
python3 sources/build_report.py --output ../Group20_ECE555_Milestone3.pdf
```

All 34 generated GDS/CDL files reproduced byte-for-byte; see the
[reproducibility check](evidence/reproducibility.json). All 18 PDF pages were
rendered and visually reviewed. The extracted netlist SHA-256 is
`553742f11d32f3304a1269110112f19c4c9834c1f5ada568001808642b78d65d`.
The repository workflow checks the older model and experiment package; it does
not rerun the MS3 licensed EDA simulations.

Codex assisted with the optimization scripts, verification, analysis and report
preparation. These files are for group review. Canvas submission is separate.
