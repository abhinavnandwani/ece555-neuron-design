# Group 20 · Final neuron design and demonstration

[Seven-page report](Group20_ECE555_Milestone4.pdf) · [Complete design ZIP](Group20_ECE555_Milestone4_Design.zip) · [Offline demonstration](demo.html) · [Verification summary](evidence/summary.json)

The 112-transistor neuron computes **Z = max(0, x₀w₀ + x₁w₁ + b)**. Download `demo.html` and open it in a browser to replay the slowest transition or compare the measured output voltages with the expected code for any legal input. The demo reads the saved HSPICE results and works offline.

## Review the measurements

| Report | Evidence | Result |
| --- | --- | --- |
| pp. 1–2 · Design and worst input | [Sweep waveform](evidence/worst_waveform.csv) | With w₀ = +1, x₁ = −1, w₁ = 0 and b = +1, x₀ goes from −1 to 0. Z rises from 000 to 001. |
| p. 3 · Functional tests | [Block truth tables](evidence/blocks.csv) and [neuron voltages](evidence/states.csv) | All 66 block cases passed. Schematic and extracted outputs matched all 243 legal states. |
| p. 4 · Timing | [Directed transitions](evidence/transitions.csv) and [isolated measurement](runs/worst/refined_timing.json) | All 1,944 transitions settled correctly. The largest measured sweep delay was **104.221 ps**, giving **9.595 GHz**. The 0.25 ps isolated run gave 104.223 ps. |
| p. 5 · Physical verification | [Layout](evidence/images/NEURON_klayout.png), [cell reports](evidence/images/) and [extraction](evidence/images/extraction_NEURON.png) | All 11 cells passed DRC and LVS. The 270 nm row extends to 314 nm including gate cuts. The full rectangle measures **3.865968 µm²**. Calibre xACT reported zero errors and six layer mapping and profile warnings. |
| p. 6 · Cadence Virtuoso | [Full layout](evidence/images/NEURON_virtuoso_layout.png), [routing detail](evidence/images/NEURON_virtuoso_detail.png) and [top-level schematic](evidence/images/NEURON_virtuoso_schematic.png) | Virtuoso Studio IC25.1 opened both NEURON views read-only from the packaged libraries. Pin text is hidden in the layout viewer for clarity. |
| p. 7 · Testbench | [HSPICE deck](runs/worst/path.sp), [RC netlist](runs/worst/NEURON.pex.netlist) and [measurement output](runs/worst/path.mt0) | Each output drives four schematic RVT inverters with three PMOS fins and two NMOS fins. |

The timing sweep used the extracted RVT neuron at 0.9 V, TT and 25 °C with simultaneous 25 ps edges. For each of the 27 fixed weight and bias settings, it covered all 72 directed changes between distinct input pairs. Delay runs from the input midpoint to the last 0.45 V output crossing. Of the 1,128 transitions with unchanged output codes, 26 had a temporary crossing. The latest returned to the correct code at 102.852 ps.

## Reproduce the checks

The PDF and ZIP are separate files under the [Milestone 4 submission instructions](https://canvas.wisc.edu/courses/516795/discussion_topics/2581734). The ZIP contains the Cadence schematic, symbol and layout libraries, GDS and CDL, Calibre reports, extracted netlist, HSPICE inputs and outputs, demo, report generator and tests. Its README describes the licensed runs on the course installation. The course PDK and EDA tools are external dependencies.

Run these commands from this directory with Bash, Python 3.10 or later, shasum and unzip. They verify both downloads, expand the design into a fresh directory and check the archived results without a simulator license.

```sh
shasum -a 256 -c SHA256SUMS
work=$(mktemp -d)
unzip -q Group20_ECE555_Milestone4_Design.zip -d "$work"
cd "$work/Group20_MS4"
python3 -B -m unittest discover -s tests -v
python3 -B sources/regenerate.py
python3 -B sources/verify.py
```

The demo, evidence and worst-case files linked above are byte-for-byte copies from the ZIP. The archive includes the full listings for all 40 simulations and the verification records for 33 native Cadence views.
