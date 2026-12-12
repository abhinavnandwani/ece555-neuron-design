# Milestone 3 · Revised layout and FO4 measurements

Group 20 · Arihan Yadav, Abhinav Nandwani and Jackson Ryan · December 11, 2026

- [Revised report (20 pages)](Group20_ECE555_Milestone3_FO4.pdf) and [supporting ZIP](ECE555_Milestone3_FO4_Supporting_Files.zip)
- [Full KLayout screenshot](evidence/images/NEURON_klayout.png), [neuron GDS](layout/NEURON/NEURON.gds) and [all eleven layouts](layout/ms3_cells.gds)
- [Worst-case testbench](testbench/path.sp), [matching extracted netlist](testbench/neuron_ms1.sp) and [measured crossings](testbench/refined_timing.json)
- [Waveforms](evidence/images/worst_waveforms.png), [timing distribution](evidence/images/timing_sweep.png), [capacitance plot](evidence/images/capacitance.png) and [results](evidence/results.json)
- [243 functional cases](evidence/functional.csv), [1,944 directed transitions](evidence/transitions.csv), [physical checks](evidence/acceptance.json) and [file hashes](SHA256SUMS)

The December 11 report supersedes the [December 10 edition](Group20_ECE555_Milestone3.pdf).
It uses the [course layout and timing requirements](https://canvas.wisc.edu/courses/516795/discussion_topics/2557817),
[FO4 clarification](https://canvas.wisc.edu/courses/516795/discussion_topics/2559986)
and [area clarification](https://canvas.wisc.edu/courses/516795/discussion_topics/2576885).
The historical MS2 extraction and the new MS3 extraction were both simulated again.

| Measurement | MS2 baseline | Revised MS3 | Reduction |
| --- | ---: | ---: | ---: |
| Bounding rectangle (µm) | 15.336 × 1.440 | 12.312 × 0.314 | |
| Full area (µm²) | 22.083840 | 3.865968 | 82.49% |
| Unique extracted capacitance (fF) | 39.362873 | 22.607395 | 42.57% |
| Maximum extracted delay (ps) | 148.078465 | 104.222033 | 29.62% |

All 11 revised cells have a **270 nm row height** between the M1 rail centers.
The enclosing rectangle includes GCut from −22 to 292 nm and every gap inside
the row. The [geometry comparison](evidence/comparison.json) measures the
polygons directly. Calibre returned zero violations in 334 checks per cell
and a correct LVS match for every cell. The xACT netlist contains 112 MOS
devices, 3,515 resistors and 4,167 capacitors. Extraction produced zero errors
and six layer warnings.

Both sweeps use 0.9 V, RVT TT at 25 °C and 25 ps rise and fall times. Each of
Z2, Z1 and Z0 drives four parallel schematic RVT inverters with separate outputs.
Each receiver has a 3-fin PMOS and a 2-fin NMOS. The testbench loads are outside
the layout. Both sweeps pass all 243 states and 1,944 fixed-weight transitions.
All 816 output-changing transitions are faster on the revised layout.

The maximum moves from x0 = +1 to 0 at (w0, x1, w1, b) = (+1, 0, +1, +1)
on MS2 to **x0 = −1 to 0** at **(+1, −1, 0, +1)** on MS3.
The revised output changes from 000 to 001. Z0 crosses last, giving
**T = 104.222 ps and 1/T = 9.595 GHz** at a 1 ps maximum timestep. The
isolated 0.25 ps check measures 104.205 ps. The archived deck is reproduced
on page 7. Run it from `testbench/` in the course HSPICE environment with the
included netlist and the course model path. The PDK is not redistributed.

## Recheck the saved results

From the repository root, use Python 3.10 or later. The tests and evidence
checks use only the standard library. The ZIP includes the raw Calibre reports,
Cadence library, both extractions and all seven simulation run directories.

```sh
python3 -B -m unittest discover -s milestones/ms3/tests -v
(cd milestones/ms3 && shasum -a 256 -c SHA256SUMS)
check_dir=$(mktemp -d)
unzip -q milestones/ms3/ECE555_Milestone3_FO4_Supporting_Files.zip -d "$check_dir"
cd "$check_dir/Milestone 3"
python3 -B sources/verify_package.py
python3 -B sources/analyze.py baseline/NEURON layout/NEURON "$check_dir/comparison.json"
shasum -a 256 -c evidence/SHA256SUMS
```

The checker writes recalculated results to temporary files and verifies saved
hashes before and after. The archive README describes new runs. Its Cadence
library file contains only the relative NEURON_MS3 definition. HSPICE listings
omit license checkout lines, with the original and published digests recorded
in the ZIP. The full-layout screenshot is from KLayout. DRC, LVS and extraction
screenshots show the Calibre reports in X11 terminals. The repository's model
workflow covers the October experiment package. The MS3 checks above run separately.

Codex assisted with scripted layout, verification, simulation, analysis and
report preparation.
