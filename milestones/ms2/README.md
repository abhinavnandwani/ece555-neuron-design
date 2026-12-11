# Milestone 2: layout and verification

Group 20: Arihan Yadav, Abhinav Nandwani, Jackson Ryan. December 1, 2026.

- [December 4 report edition](https://github.com/abhinavnandwani/ece555-neuron-design/blob/522c06d081b0de0ff667534d1d63fa14d2650b8c/milestones/ms2/Group20_ECE555_Milestone2_final.pdf)
- [December 1 baseline report](Group20_ECE555_Milestone2.pdf)
- [Supporting ZIP](ECE555_Milestone2_Supporting_Files.zip): Cadence library, GDS, CDL, DRC/LVS reports, extraction files, HSPICE results, figures and scripts
- [Extracted RC netlist](netlist/NEURON.pex.netlist)
- [GDS for all eleven cells](layout/ms2_cells.gds)
- [Result summary](results.json) and [file checksums](SHA256SUMS)

The layout implements the 112-transistor MS1 circuit in ASAP7 RVT, with 2-fin
NMOS, 3-fin PMOS and 20 nm gate length. The neuron layout is flat; the submodules
are also laid out separately and checked against their MS1 netlists. Its boundary
is 15.336 by 1.440 micrometers, or 22.08384 square micrometers.

## Results

| Check | Result |
| --- | --- |
| DRC | 0 violations in 334 checks for each of 11 cells |
| LVS | CORRECT for all 11 cells |
| Schematic functional tests | All 11 testbenches pass; neuron 243/243 cases |
| Extracted functional tests | Neuron 243/243 cases |
| Schematic timing sweep | 1,944 fixed-weight transitions; 39.604 ps maximum |
| Selected input, 0.25 ps timestep | 39.735 ps schematic; 142.122 ps extracted |
| Calibre xACT | 4,425 resistors, 5,814 capacitors; 0 errors, 6 PDK warnings |

The selected input is X0: +1 to 0, with W0=-1, X1=0, W1=+1 and B=+1.
The output changes from 000 to 001. The sweep holds weights and bias fixed
and changes the inputs simultaneously. Extracted timing covers this one input;
a full extracted timing sweep remains to be done.

The simulations use RVT TT at 25 C, VDD=0.9 V, a 1 fF load on each output,
and ideal PWL inputs with 5 ps edges. VDD/VSS parasitics are excluded from
extraction. These conditions differ from the input-driver inverters used in
the repository's older optimization experiments.

The report's layout figures are rendered from GDS. DRC/LVS and extraction
figures are terminal screenshots of the Calibre reports. All eleven cells
imported into Cadence; a layout-viewer license prompt prevented graphical
capture. The PDK is not included.

## Check or reproduce the results

The [source scripts](sources/) and [eight software tests](tests/test_ms2.py)
are included separately for review. From the repository root:

```sh
python3 -m unittest discover -s milestones/ms2/tests -v
(cd milestones/ms2 && shasum -a 256 -c SHA256SUMS)
mkdir -p build/ms2
unzip milestones/ms2/ECE555_Milestone2_Supporting_Files.zip -d build/ms2
cd "build/ms2/Milestone 2"
python3 sources/check_results.py --build runs/functional-20261201-03 --runs runs/functional-20261201-03
python3 sources/postlayout_cae.py check
```

The ZIP contains the full saved results needed by those last two commands.
Its README covers new CAE runs and figure generation. Licensed EDA runs require
the course ASAP7 environment. To rebuild the report from the saved figures,
install the packages in [requirements.txt](requirements.txt), then run this
from the unpacked `Milestone 2/` directory:

```sh
python3 sources/build_report.py --output ../Group20_ECE555_Milestone2.pdf
```

The extracted netlist's SHA-256 is
`5c01a22c23fdf1e00bf98b3c1dee2d5797756416d6e6b7572371248ff009013f`.
The ZIP also contains checksums for the saved simulation decks and listings.
The repository workflow checks the older model and experiment package; it does
not run the MS2 EDA simulations.

The circuit source comes from MS1 at commit
`2f57902123a4c45c011b1691d22449cb3b9902db`. Codex assisted with the MS2 scripts,
analysis and report preparation.
