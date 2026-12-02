#!/usr/bin/env python3
"""Build the MS2 report from the saved simulation and layout results."""
import argparse
import json
from pathlib import Path

from reportlab.pdfgen import canvas
from reportlab.lib.colors import black
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph, Table, TableStyle
from reportlab.lib.utils import ImageReader

import prepare as p

parser = argparse.ArgumentParser()
parser.add_argument('--output', type=Path)
args = parser.parse_args()
root = p.ROOT
images = root / 'evidence/images'
destination = args.output or root.parents[1] / 'output/pdf/ECE555_Milestone2_Layout_Verified.pdf'
destination.parent.mkdir(parents=True, exist_ok=True)
metadata = json.loads((root / 'layout/metadata.json').read_text())
for cell in p.d.ORDER:
    result = json.loads((root / 'layout' / cell / 'verification.json').read_text())
    assert result['drc_rule_count'] == 334 and not result['drc_errors'] and result['lvs_correct']
schematic = json.loads((root / 'runs/functional-20261201-03/checked_results.json').read_text())
extracted = json.loads((root / 'runs/postlayout-20261201/checked_results.json').read_text())
assert schematic['passed'] and extracted['passed']
pex = json.loads((root / 'layout/NEURON/pex/extraction_summary.json').read_text())
timing = json.loads((root / 'runs/postlayout-20261201/refined_timing.json').read_text())

WIDTH, HEIGHT, MARGIN = 612, 792, 54
page = 0
y = 0
pdf = canvas.Canvas(str(destination), pagesize=(WIDTH, HEIGHT))
pdf.setTitle('ECE 555 Milestone 2 - Group 20')
pdf.setAuthor('Arihan Yadav, Abhinav Nandwani, Jackson Ryan')
body = ParagraphStyle('body', fontName='Times-Roman', fontSize=11, leading=14.5, textColor=black)
caption = ParagraphStyle('caption', parent=body, fontSize=9.3, leading=12)


def new_page(title):
    global page, y
    if page:
        pdf.showPage()
    page += 1
    y = HEIGHT - MARGIN
    pdf.setFillColor(black)
    pdf.setFont('Times-Bold', 15)
    pdf.drawString(MARGIN, y, title)
    y -= 27
    pdf.setFont('Times-Roman', 9)
    pdf.drawString(MARGIN, 30, 'ECE 555 - Group 20')
    pdf.drawRightString(WIDTH - MARGIN, 30, str(page))


def paragraph(text, small=False):
    global y
    paragraph = Paragraph(text, caption if small else body)
    _, height = paragraph.wrap(WIDTH - 2 * MARGIN, HEIGHT)
    assert y - height > 46, (page, text[:60], y, height)
    paragraph.drawOn(pdf, MARGIN, y - height)
    y -= height + 10


def figure(filename, max_height, text):
    global y
    image = ImageReader(str(images / filename))
    width, height = image.getSize()
    scale = min((WIDTH - 2 * MARGIN) / width, max_height / height)
    width, height = width * scale, height * scale
    assert y - height > 46, (page, filename)
    pdf.drawImage(image, (WIDTH - width) / 2, y - height, width, height, mask='auto')
    y -= height + 7
    paragraph(text, small=True)


def table(rows, widths):
    global y
    table = Table(rows, colWidths=widths)
    table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, -1), 'Times-Roman'),
        ('FONTNAME', (0, 0), (-1, 0), 'Times-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('LEADING', (0, 0), (-1, -1), 12),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('LINEABOVE', (0, 0), (-1, 0), .7, black),
        ('LINEBELOW', (0, 0), (-1, 0), .5, black),
        ('LINEBELOW', (0, -1), (-1, -1), .7, black),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    _, height = table.wrap(WIDTH - 2 * MARGIN, HEIGHT)
    assert y - height > 46, (page, 'table', y, height)
    table.drawOn(pdf, MARGIN, y - height)
    y -= height + 15


new_page('ECE 555 - Milestone 2')
paragraph('Group 20: Arihan Yadav, Abhinav Nandwani, Jackson Ryan<br/>December 1, 2026')
paragraph('<b>1. Neuron circuit</b>')
paragraph('The layout implements the 112-transistor neuron from Milestone 1 in ASAP7 RVT. '
          'Its output is z = max(0, x0 w0 + x1 w1 + b), where each input, weight and bias '
          'can be -1, 0 or +1. The two-bit encodings are 11, 00 and 01, respectively. '
          'Z2:Z0 is an unsigned output from 000 to 011, with Z2 tied low.')
paragraph('The circuit uses 2-fin NMOS and 3-fin PMOS devices with a 20 nm gate length. '
          'The top-level layout is flat. The submodules are also laid out separately '
          'and checked against their MS1 netlists.')
table([['Block', 'Instances', 'Transistors per block', 'Total'],
       ['MULT2', '2', '22', '44'], ['FA_MIRROR', '2', '24', '48'],
       ['INV', '2', '2', '4'], ['RELU', '1', '14', '14'],
       ['TIELO', '1', '2', '2'], ['Neuron', '', '', '112']], [170, 80, 174, 80])
paragraph('All eleven cells pass DRC and LVS. HSPICE simulations at 0.9 V produce the '
          'expected outputs for all 243 legal neuron input combinations, both before '
          'and after RC extraction.')
paragraph('The schematic timing sweep covers 1,944 input transitions at fixed weights '
          'and bias. The longest measured delay is 39.60 ps. A smaller-step rerun of '
          'that input gives 39.735 ps for the schematic and 142.122 ps after extraction.')
paragraph('Tools: Cadence XStream IC25.1, Calibre 2017.4_19.14, HSPICE Y-2026.03, '
          'and the course ASAP7 r1p7 PDK.', small=True)

new_page('2. Layout')
neuron = metadata['NEURON']
paragraph(f'The neuron measures {neuron["width_nm"]/1000:.3f} by '
          f'{neuron["height_nm"]/1000:.3f} micrometers, with an area of '
          f'{neuron["area_um2"]:.5f} square micrometers. M1-M3 connect the device '
          'contacts to horizontal M4 buses. Substrate and well taps connect to VSS and VDD.')
figure('layout_NEURON.png', 200, 'Figure 1. Full neuron layout, rendered from the GDS file.')
figure('layout_NEURON_detail.png', 350,
       'Figure 2. Detail of the left-side tap and transistor rows in the same layout.')
paragraph('The flat layout preserves the MS1 circuit connections. Its long routes add '
          'substantial delay after extraction. Reducing the routing length is a priority for Milestone 3.')

new_page('3. Functional simulation')
paragraph('Simulations use the RVT TT model at 25 C and VDD = 0.9 V. Each output has a '
          '1 fF load. Ideal PWL sources drive the inputs with 5 ps edges. Each state is '
          'held for 400 ps and sampled at 360 ps. The accepted voltage ranges are '
          '-0.09 to 0.09 V for logic 0 and 0.81 to 0.99 V for logic 1.')
figure('functional_neuron.png', 295,
       'Figure 3. HSPICE output samples for all 243 legal input, weight and bias combinations. '
       'The schematic and extracted circuit both match the expected outputs.')
table([['x0', 'w0', 'x1', 'w1', 'b', 'Sum', 'Expected Z'],
       ['0', '0', '0', '0', '0', '0', '000 (0)'],
       ['+1', '+1', '+1', '+1', '+1', '3', '011 (3)'],
       ['-1', '+1', '-1', '+1', '-1', '-3', '000 (0)'],
       ['+1', '-1', '0', '+1', '+1', '0', '000 (0)'],
       ['0', '-1', '0', '+1', '+1', '1', '001 (1)']], [50, 50, 50, 50, 50, 80, 174])
paragraph('The complete set of inputs and expected outputs is saved in build/neuron_vectors.csv. '
          'The eleven schematic functional testbenches also cover the leaf-cell truth '
          'tables and legal MULT2 and RELU inputs.', small=True)

new_page('4. Worst-case input tested')
paragraph('For each of the 27 fixed combinations of W0, W1 and B, the nine legal '
          '(X0, X1) states are each transitioned to the other eight states. This gives '
          '1,944 directed transitions, including 816 that change the output. Delay is '
          'measured from the input 0.45 V crossing to the last output 0.45 V crossing, '
          'including glitches on output bits that return to their starting values.')
paragraph('The longest schematic delay is 39.60 ps when X0 changes from +1 (01) to '
          '0 (00), with W0 = -1 (11), X1 = 0 (00), W1 = +1 (01), and B = +1 (01). '
          'The sum changes from 0 to 1, so Z changes from 000 to 001.')
figure('worst_transition.png', 270,
       'Figure 4. The selected transition, rerun with a 0.25 ps maximum timestep. '
       'The original sweep used a 1 ps maximum timestep.')
table([['Circuit', 'Delay for the selected input'],
       ['Schematic', f'{timing["worst_schematic"]["delay_ps"]:.3f} ps'],
       ['Extracted RC', f'{timing["worst_extracted"]["delay_ps"]:.3f} ps']], [250, 254])
paragraph('These results cover fixed weights and bias with simultaneous input changes. '
          'Changing weights, bias, or relative input timing may produce a different '
          'worst case. The extracted timing simulation repeats this one selected input; '
          'a complete extracted timing sweep remains to be done.', small=True)

new_page('5. RC extraction')
paragraph(f'Calibre xACT extracted {pex["resistor_count"]:,} resistors and '
          f'{pex["capacitor_count"]:,} capacitors from the 112-transistor neuron. '
          'The extraction includes signal resistance and coupling capacitance. '
          'VDD and VSS parasitics are excluded, so the supplies are ideal in simulation.')
figure('extraction_NEURON.png', 475,
       'Figure 5. Calibre xACT report and completion log, displayed in a terminal.')
paragraph('Extraction completed with zero errors and six PDK warnings concerning '
          'layer connectivity and profile definitions. The full warning text is saved '
          'in the extraction log. The extracted circuit passes all 243 functional cases.')
paragraph('The netlist backup is layout/NEURON/pex/NEURON.pex.netlist in the supporting '
          'ZIP. The same directory contains the extraction settings, reports and database.', small=True)

new_page('6. DRC and LVS')
table([['Cell', 'Transistors', 'Area (um^2)', 'DRC errors', 'LVS']] +
      [[name, str(metadata[name]['transistors']), f'{metadata[name]["area_um2"]:.5f}', '0', 'CORRECT']
       for name in p.d.ORDER], [108, 88, 110, 90, 108])
paragraph('Calibre ran 334 DRC rulechecks for each cell. DRC uses a TOPCELL wrapper '
          'containing one instance of the cell. LVS compares each cell with its '
          'flattened MS1 netlist. No DRC waivers or virtual supply connections were used.')
paragraph('The following pages show the DRC and LVS reports for each cell. The full '
          'reports are saved under layout/&lt;cell&gt;/drc/ and layout/&lt;cell&gt;/lvs/. '
          'The supporting ZIP also contains GDS files, the imported Cadence library, '
          'simulation inputs and results, and the scripts used for this milestone.')
paragraph('<b>References</b><br/>F26-Project-ECE555.pdf, Milestone 2 requirements.<br/>'
          'Group 20, Milestone 1 report and circuit netlist.<br/>ASAP7 r1p7 design rules '
          'and course simulation setup.', small=True)
paragraph('Codex assisted with the layout scripts, verification scripts, analysis and report preparation.', small=True)
for index, name in enumerate(p.d.ORDER, 1):
    new_page(f'Appendix A{index}. {name}')
    paragraph(f'{metadata[name]["transistors"]} transistors. DRC: 0 errors in 334 checks. LVS: CORRECT.', small=True)
    figure('verification_' + name + '.png', 600,
           f'Calibre DRC and LVS reports for {name}, displayed in a terminal.')

pdf.save()
print(destination)
