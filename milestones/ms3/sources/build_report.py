#!/usr/bin/env python3
"""Build the MS3 report only after all required result checks pass."""
import argparse,json
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.colors import black
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph,Table,TableStyle
from reportlab.lib.utils import ImageReader
import ms1_design as d
import prepare as p

ROOT=Path(__file__).resolve().parents[1];IMAGES=ROOT/'evidence/images'
ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path);args=ap.parse_args()
dest=args.output or ROOT.parents[1]/'output/pdf/ECE555_Milestone3_Optimized_Layout.pdf'
dest.parent.mkdir(parents=True,exist_ok=True)
comp=json.loads((ROOT/'evidence/comparison.json').read_text());base=comp['baseline'];opt=comp['optimized']
meta=json.loads((ROOT/'layout/metadata.json').read_text())
for cell in d.ORDER:
    r=json.loads((ROOT/'layout'/cell/'verification.json').read_text())
    assert r['drc_rule_count']==334 and not r['drc_errors'] and r['lvs_correct'],cell
pex=json.loads((ROOT/'layout/NEURON/pex/extraction_summary.json').read_text())
assert pex['lvs_correct'] and not pex['error_count'] and pex['mos_count']==112
sweeps={name:json.loads((ROOT/'runs'/folder/'checked_results.json').read_text()) for name,folder in [('baseline','baseline-full'),('optimized','optimized-full')]}
assert all(r['passed'] and len(r['checked'])==28 for r in sweeps.values())
assert all(sum(t['output_changes'] for t in r['timing'])==816 for r in sweeps.values())
worst={k:r['worst_output_changing_transition'] for k,r in sweeps.items()}
idx=json.loads((ROOT/'evidence/refinement_index.json').read_text())
for case in idx['cases']:
    for name in ['baseline','optimized']:
        case[name+'_result']=json.loads((ROOT/'runs'/case[name+'_dir']/'refined_timing.json').read_text())
case=idx['cases'][0];before,after=case['pair']
W,H,M=612,792,54;page=0;y=0
pdf=canvas.Canvas(str(dest),pagesize=(W,H));pdf.setTitle('ECE 555 Milestone 3 - Group 20');pdf.setAuthor('Arihan Yadav, Abhinav Nandwani, Jackson Ryan')
style=ParagraphStyle('body',fontName='Times-Roman',fontSize=11,leading=14.5)
small=ParagraphStyle('small',parent=style,fontSize=9.3,leading=12)

def new(title):
    global page,y
    if page:pdf.showPage()
    page+=1;y=H-M;pdf.setFillColor(black);pdf.setFont('Times-Bold',15);pdf.drawString(M,y,title);y-=27
    pdf.setFont('Times-Roman',9);pdf.drawString(M,30,'ECE 555 - Group 20');pdf.drawRightString(W-M,30,str(page))

def para(text,tiny=False):
    global y
    obj=Paragraph(text,small if tiny else style);_,height=obj.wrap(W-2*M,H)
    assert y-height>46,(page,text[:70],y,height)
    obj.drawOn(pdf,M,y-height);y-=height+10

def table(rows,widths):
    global y
    rows=[[Paragraph(str(x),small) for x in row] for row in rows]
    obj=Table(rows,colWidths=widths);obj.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5),('LINEABOVE',(0,0),(-1,0),.7,black),('LINEBELOW',(0,0),(-1,0),.5,black),('LINEBELOW',(0,-1),(-1,-1),.7,black)]))
    _,height=obj.wrap(W-2*M,H);assert y-height>46,(page,'table',height,y);obj.drawOn(pdf,M,y-height);y-=height+15

def fig(name,maxheight,caption):
    global y
    image=ImageReader(str(IMAGES/name));w,h=image.getSize();scale=min((W-2*M)/w,maxheight/h);w*=scale;h*=scale
    assert y-h>46,(page,name,y,h);pdf.drawImage(image,(W-w)/2,y-h,w,h,mask='auto');y-=h+7;para(caption,True)

def pct(a,b):return 100*(b/a-1)
def vector(v):return ', '.join(f'{name}={value:+d}' for name,value in zip(['x0','w0','x1','w1','b'],v))
def zbits(v):return ''.join(str(p.expected(v)[n]) for n in ['Z2','Z1','Z0'])

new('ECE 555 - Milestone 3')
para('Group 20: Arihan Yadav, Abhinav Nandwani, Jackson Ryan<br/>December 10, 2026')
para('<b>1. Optimized neuron layout</b>')
para('The Milestone 3 layout implements the same 112-transistor circuit as Milestones 1 and 2. Its function is z = max(0, x0 w0 + x1 w1 + b). Each input, weight and bias is -1, 0 or +1, encoded as 11, 00 or 01. The unsigned output Z2:Z0 ranges from 000 to 011. Device sizing remains 2-fin NMOS and 3-fin PMOS, with 20 nm gate length in the ASAP7 RVT process.')
para('The changes are physical: smaller transistor-pair pitch, reduced vertical spacing between the device rows and routing channel, placement that reduces signal-net span, and signal buses placed below the power buses. No Boolean logic or transistor sizing was changed.')
table([['Measure','Milestone 2','Milestone 3','Change'],
 ['Boundary area (um<super>2</super>)',f'{base["area_um2"]:.5f}',f'{opt["area_um2"]:.5f}',f'{pct(base["area_um2"],opt["area_um2"]):+.1f}%'],
 ['Unique parasitic C sum (fF)',f'{base["unique_cap_sum_fF"]:.3f}',f'{opt["unique_cap_sum_fF"]:.3f}',f'{pct(base["unique_cap_sum_fF"],opt["unique_cap_sum_fF"]):+.1f}%'],
 ['Worst extracted sweep delay (ps)',f'{worst["baseline"]["delay_ps"]:.3f}',f'{worst["optimized"]["delay_ps"]:.3f}',f'{pct(worst["baseline"]["delay_ps"],worst["optimized"]["delay_ps"]):+.1f}%'],
 ['DRC / LVS','11 cells pass','11 cells pass',''],
 ['Extracted functional states','243 / 243','243 / 243','']], [198,102,102,102])
para('Timing uses the same 1,944 directed input transitions with weights and bias held fixed; 816 change the expected output. The table reports the maximum among output-changing transitions at a 1 ps timestep. Selected worst cases are rerun at 0.25 ps. Parasitic capacitance comes from coupled Calibre xACT extraction, with each explicit capacitor counted once.',True)

new('2. Layout and routing changes')
para('The transistor-pair pitch decreases from 270 to 216 nm. M3 escape columns use 36 nm spacing within a pair, and the PMOS active row moves down by 108 nm. The first M4 bus moves from y = 876 nm to y = 588 nm, on the required routing grid. The final boundary is <b>12.312 x 1.200 um = 14.7744 um<super>2</super></b>, including the device rows, body taps, and all routing.')
fig('layout_comparison.png',205,'Figure 1. Baseline and optimized GDS at the same scale. These are GDS renderings, not Virtuoso screenshots.')
fig('layout_detail.png',265,'Figure 2. Left-side tap and transistor/routing detail from the final GDS.')
para('The placement search minimizes weighted horizontal signal-net spans. Product and count/control nets receive twice the weight of local nodes. The resulting order is checked by LVS, and its timing is evaluated with the extracted netlist.',True)

new('3. Critical path and extracted timing')
para('Both layouts were simulated with the RVT TT model at 25 C, VDD = 0.9 V, a 1 fF load on each output, and ideal PWL inputs with 5 ps edges. Each state is held for 400 ps. Delay is measured from the input 50% crossing to the last output 50% crossing in the transition window. This includes multiple crossings caused by hazards.')
table([['Sweep maximum','Before: (x0, w0, x1, w1, b)','After','Output / delay'],
 ['Milestone 2',str(worst['baseline']['before']),str(worst['baseline']['after']),f'{worst["baseline"]["last_crossing_output"]}: {worst["baseline"]["delay_ps"]:.3f} ps'],
 ['Milestone 3',str(worst['optimized']['before']),str(worst['optimized']['after']),f'{worst["optimized"]["last_crossing_output"]}: {worst["optimized"]["delay_ps"]:.3f} ps']], [75,150,150,129])
fig('timing_sweep.png',215,'Figure 3. Comparison of all 816 output-changing transitions. The dashed line is equal delay; points below it are faster after optimization.')
para((ROOT/'evidence/critical_path_discussion.txt').read_text().strip())
haz=[sweeps[k]['worst_including_same_output_glitches']['delay_ps'] for k in ['baseline','optimized']]
para(f'Including transitions whose expected output is unchanged, the latest observed threshold crossing is {haz[0]:.3f} ps in MS2 and {haz[1]:.3f} ps in MS3. All 1,944 transitions are checked for the expected settled output. This sweep holds weights and bias fixed; it does not characterize weight reprogramming, input skew, PVT corners, or arbitrary loads.',True)

new('4. Refined worst-case check')
para(f'The baseline worst-case vector is repeated as an isolated two-state test on both extracted layouts with a 0.25 ps maximum step. Before the edge: {vector(before)}. After the edge: {vector(after)}. The expected output changes from <b>{zbits(before)}</b> to <b>{zbits(after)}</b>.')
fig('worst_waveforms.png',330,'Figure 4. HSPICE waveforms for the same input transition on both extracted layouts. Internal curves use the receiving transistor terminal listed in the run manifest.')
rows=[['Refined vector','MS2 delay (ps)','MS3 delay (ps)','Expected Z']]
for item in idx['cases']:
    a,b=item['pair'];rows.append([item['label'],f'{item["baseline_result"]["delay_ps"]:.3f}',f'{item["optimized_result"]["delay_ps"]:.3f}',zbits(a)+' -> '+zbits(b)])
table(rows,[174,100,100,130])
para('The refined runs confirm the selected transitions at a smaller timestep. The complete sweep remains a 1 ps measurement. Initial and final logic levels pass the same voltage-margin checks as the exhaustive functional test.',True)

new('5. Parasitic capacitance comparison')
table([['Extracted capacitance','Milestone 2 (fF)','Milestone 3 (fF)','Change'],
 ['Grounded capacitance',f'{base["ground_cap_fF"]:.3f}',f'{opt["ground_cap_fF"]:.3f}',f'{pct(base["ground_cap_fF"],opt["ground_cap_fF"]):+.1f}%'],
 ['Coupling, counted once',f'{base["unique_coupling_cap_fF"]:.3f}',f'{opt["unique_coupling_cap_fF"]:.3f}',f'{pct(base["unique_coupling_cap_fF"],opt["unique_coupling_cap_fF"]):+.1f}%'],
 ['Unique capacitor sum',f'{base["unique_cap_sum_fF"]:.3f}',f'{opt["unique_cap_sum_fF"]:.3f}',f'{pct(base["unique_cap_sum_fF"],opt["unique_cap_sum_fF"]):+.1f}%'],
 ['Sum of reported net C',f'{base["summed_net_cap_fF"]:.3f}',f'{opt["summed_net_cap_fF"]:.3f}',f'{pct(base["summed_net_cap_fF"],opt["summed_net_cap_fF"]):+.1f}%']], [192,108,108,96])
para('The unique sum counts every extracted capacitor once. Summing the Calibre per-net capacitances counts a coupling capacitor on both of its connected nets. Neither total includes MOS compact-model intrinsic capacitance or the external 1 fF testbench loads. Supply-network parasitics are excluded in both extractions; the extraction setup and PDK corner are unchanged.')
fig('capacitance.png',230,'Figure 5. Calibre per-net capacitance for product and count/control signals. These values include each net\'s coupling contributions.')
para((ROOT/'evidence/capacitance_discussion.txt').read_text().strip())

new('6. Verification and remaining layout improvements')
para('Every separately generated submodule and the flat neuron pass all 334 Calibre DRC rule checks with zero violations and LVS CORRECT. The following pages show actual Calibre report excerpts captured in X11 terminal windows. The GDS used for each DRC run is checked against the delivered file.')
table([['Cell','Transistors','Boundary area (um<super>2</super>)','DRC / LVS']]+[[cell,d.count(cell),f'{meta[cell]["area_um2"]:.6f}','0 errors / CORRECT'] for cell in d.ORDER],[140,85,159,120])
para('Both extracted neurons pass all 243 legal combinations of inputs, weights and bias. Logic 0 must be between -0.09 and 0.09 V; logic 1 must be between 0.81 and 0.99 V. Every state in the timing sweep is sampled 360 ps into its 400 ps interval. The source equivalence, vector coverage, result parser, routing grid and boundary containment checks are included in the supporting files.')
para('Further compaction is possible. The current layout still isolates each transistor pair and uses M3/M4 for channel routing. Shared diffusion, local connections within a gate, and a folded or multi-row floorplan could reduce wire length further. Restricting this flat routing scheme to M1/M2 would create crossing and escape constraints; it would require a different placement and routing strategy. The present optimization retains M3/M4 and is verified with the course rule deck.')

for i,cell in enumerate(d.ORDER,7):
    new(f'{i}. {cell} DRC and LVS')
    para(f'{cell}: {d.count(cell)} transistors; boundary area {meta[cell]["area_um2"]:.6f} um<super>2</super>. Calibre reports zero DRC violations across 334 checks and LVS CORRECT.')
    fig('verification_'+cell+'.png',565,'Calibre report screenshot. The DRC test cell is a TOPCELL wrapper around the delivered cell; LVS compares the cell GDS against its flattened source CDL.')

new('18. Calibre extraction and supporting files')
para(f'Calibre xACT coupled RC extraction completes with {pex["error_count"]} errors and {pex["warning_count"]} PDK warnings. The final netlist contains {pex["mos_count"]} MOS devices, {pex["resistor_count"]:,} resistors and {pex["capacitor_count"]:,} capacitors. Extraction uses the same typical_27 PDK corner and signal-network settings as MS2.')
fig('extraction_NEURON.png',465,'Calibre xACT report and completion-log screenshot. The warnings are retained in the full extraction log.')
para('The supporting archive contains the final GDS/CDL, separately imported NEURON_MS3 Cadence library, DRC/LVS and xACT reports, extracted netlist backup, simulation decks and text waveforms, input/expected-output manifests, analysis scripts and SHA-256 receipts. The PDK is not redistributed.',True)
para('The source circuit is the group\'s MS1 design. Codex assisted with scripted layout optimization, simulation and verification tooling, analysis, and report preparation. All numerical results above come from the saved CAD outputs; layout figures are rendered from GDS.',True)
pdf.save();print(dest);print('Pages:',page)
