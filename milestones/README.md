# Group 20 neuron reports and design history

Arihan Yadav, Abhinav Nandwani, and Jackson Ryan are credited on the reports. The history tracks report revisions alongside the underlying circuit and verification work.

| Milestone | Report edition | Supporting design files |
| --- | --- | --- |
| 1. Gate-level design | [November 13, 2026 · 7 pages](ms1/Group20_ECE555_Milestone1.pdf) | [Word source](ms1/Group20_ECE555_Milestone1.docx), [editable datapath](ms1/Carry-save%20datapath.excalidraw), [schematic and simulation sources](ms1/README.md) |
| 2. Layout and verification | [December 4, 2026 · 11 pages](ms2/Group20_ECE555_Milestone2_final.pdf) | [Baseline layouts, extraction and simulation evidence](ms2/README.md) |
| 3. Optimized layout | [December 11, 2026 · 20 pages](ms3/Group20_ECE555_Milestone3_FO4.pdf) | [270 nm layouts, FO4 testbench and measured results](ms3/README.md) |

## Revision history

| Date in 2026 | Recorded contribution | Source |
| --- | --- | --- |
| October 16 | Jackson Ryan uploaded a design screenshot. His separate XOR2 commit includes the Cadence schematic and SPICE export. | [2ea3e44](https://github.com/abhinavnandwani/ece555-neuron-design/commit/2ea3e44848fa8a8df40257d986dbe1f4aedc48af), [a17eb11](https://github.com/abhinavnandwani/ece555-neuron-design/commit/a17eb11954b9a5c2875e537a9b56f11013c1da54) |
| October 16 | Abhinav Nandwani committed the neuron design-space model, its Spectre calibration and carry-save validation, then published measured layout areas and the sizing sweep. | [Model PR](https://github.com/abhinavnandwani/ece555-neuron-design/pull/1), [calibration PR](https://github.com/abhinavnandwani/ece555-neuron-design/pull/2), [1ed65ec](https://github.com/abhinavnandwani/ece555-neuron-design/commit/1ed65ecd758b21d0abc29545a439238bfad17fa6) |
| October 17 | Arihan Yadav committed the gate-level design and eight-page schematic report, followed by schematic and symbol images, the HSPICE testbench and saved results. | [Original report](ms1/original/ECE555_Milestone1_GateLevel.pdf), [ef08b17](https://github.com/abhinavnandwani/ece555-neuron-design/commit/ef08b17257c60bec4b2ef07ca220bd5808a18c31), [eaca60b](https://github.com/abhinavnandwani/ece555-neuron-design/commit/eaca60b8aedb4b3087e74cde547b4ad98d46b1e0), [3f1af29](https://github.com/abhinavnandwani/ece555-neuron-design/commit/3f1af29ab66404f1b88aad8878c2d24679ee9b1e) |
| November 12 | Arihan committed a 20-page expanded gate-level report with the reproducible source package. | [Expanded PDF in Git history](https://github.com/abhinavnandwani/ece555-neuron-design/blob/b93b615325932f5e0e708e18cc157602d9784047/milestones/ms1/ECE555_Milestone1_GateLevel_Ready.pdf) |
| November 13 | Abhinav replaced the expanded report with the seven-page Word export and committed the editable Word and Excalidraw files. | [43afc22](https://github.com/abhinavnandwani/ece555-neuron-design/commit/43afc2201236b23984e0ec2f9a7b5308bff2ee98), [MS1 PR](https://github.com/abhinavnandwani/ece555-neuron-design/pull/3) |
| December 1 | Arihan committed the [17-page MS2 report](ms2/Group20_ECE555_Milestone2.pdf) and baseline physical-verification package. | [0c9585a](https://github.com/abhinavnandwani/ece555-neuron-design/commit/0c9585a4f847100725669af0cca04367b18ba6b4), [MS2 PR](https://github.com/abhinavnandwani/ece555-neuron-design/pull/4) |
| December 4 | Jackson Ryan revised the MS2 report to follow the MS1 format. His 11-page edition includes the functional testbench, worst-case transition, extraction summary and per-cell DRC/LVS evidence. | [Revised MS2 PDF](ms2/Group20_ECE555_Milestone2_final.pdf) |
| December 10 | Arihan committed the [original MS3 report](ms3/Group20_ECE555_Milestone3.pdf) and optimized-layout package, including the extracted timing comparison with MS2. | [9bb17a3](https://github.com/abhinavnandwani/ece555-neuron-design/commit/9bb17a3a4ffaa566c2a63c08df5720bee69fba8d), [MS3 PR](https://github.com/abhinavnandwani/ece555-neuron-design/pull/5) |
| December 11 | Rebuilt the cells at a 270 nm row height, included the gate cuts in area, and reran both extracted layouts with 25 ps input edges and four RVT inverters per output. | [Revised report](ms3/Group20_ECE555_Milestone3_FO4.pdf), [measurements](ms3/evidence/results.json) |

## Identifying a report copy

The SHA-256 digests below identify the exact editions linked above. Run `shasum -a 256 <report.pdf>` on a downloaded copy to compare it.

| Edition | SHA-256 |
| --- | --- |
| MS1 | `5b16f7a3a0da74c7b115acf858e89599dbedc65a173a58f8e8fe48704a3957a7` |
| MS2 · December 4 | `a467ebee63e5e1f8980e4a0622b194181e7edca154079a7128c304f7af44680b` |
| MS2 · December 1 | `a989b3d4c9799c7624cac781d92f3b01d3e99114bf19e51291c330974df6ff43` |
| MS3 · December 10 | `13aa297d915f71f012c6e422437aa68e504f887f3afc2e8fb7df99314533ab36` |
| MS3 · December 11 | `dcc6b5160d205b9161887b719c6d485711a8588dcc56ec6b0993bea46b09f3cb` |
