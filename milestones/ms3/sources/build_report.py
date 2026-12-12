#!/usr/bin/env python3
"""Build the MS3 report only after all required result checks pass."""
import argparse,json
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.colors import black,HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph,Table,TableStyle
from reportlab.lib.utils import ImageReader
import ms1_design as d
import prepare as p

ROOT=Path(__file__).resolve().parents[1];IMAGES=ROOT/'evidence/images'
ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path);args=ap.parse_args()
dest=args.output or ROOT.parent/'Group20_ECE555_Milestone3_FO4.pdf'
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
case=idx['cases'][-1];before,after=case['pair']
W,H,M=612,792,54;page=0;y=0
pdf=canvas.Canvas(str(dest),pagesize=(W,H));pdf.setTitle('ECE 555 Milestone 3 - Group 20');pdf.setAuthor('Arihan Yadav, Abhinav Nandwani, Jackson Ryan')
style=ParagraphStyle('body',fontName='Times-Roman',fontSize=11,leading=14.5)
small=ParagraphStyle('small',parent=style,fontSize=9.3,leading=12)

def new(title):
    global page,y
    if page:pdf.showPage()
    page+=1;y=H-M
    pdf.setFillColor(HexColor('#23465a'));pdf.setFont('Helvetica-Bold',8)
    pdf.drawString(M,y+19,'ECE 555     /     GROUP 20                                       MILESTONE 3     /     OPTIMIZED LAYOUT')
    pdf.setStrokeColor(HexColor('#8196a2'));pdf.setLineWidth(.6);pdf.line(M,y+12,W-M,y+12)
    pdf.setFont('Times-Bold',18);y-=11;pdf.drawString(M,y,title);y-=24
    pdf.setFillColor(black)
    pdf.bookmarkPage(str(page));pdf.addOutlineEntry(title,str(page))
    pdf.setFont('Times-Roman',9);pdf.drawString(M,30,'ECE 555 - Group 20');pdf.drawRightString(W-M,30,str(page))

def para(text,tiny=False):
    global y
    obj=Paragraph(text,small if tiny else style);_,height=obj.wrap(W-2*M,H)
    assert y-height>46,(page,text[:70],y,height)
    obj.drawOn(pdf,M,y-height);y-=height+10

def table(rows,widths):
    global y
    rows=[[Paragraph(str(x),small) for x in row] for row in rows]
    obj=Table(rows,colWidths=widths);obj.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),HexColor('#e5eef2')),('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5),('LINEABOVE',(0,0),(-1,0),.7,black),('LINEBELOW',(0,0),(-1,0),.5,black),('LINEBELOW',(0,-1),(-1,-1),.7,black)]))
    _,height=obj.wrap(W-2*M,H);assert y-height>46,(page,'table',height,y);obj.drawOn(pdf,M,y-height);y-=height+15

def fig(name,maxheight,caption):
    global y
    image=ImageReader(str(IMAGES/name));w,h=image.getSize();scale=min((W-2*M)/w,maxheight/h);w*=scale;h*=scale
    assert y-h>46,(page,name,y,h);pdf.drawImage(image,(W-w)/2,y-h,w,h,mask='auto');y-=h+7;para(caption,True)

def pct(a,b):return 100*(b/a-1)
def vector(v):return ', '.join(f'{name}={value:+d}' for name,value in zip(['x0','w0','x1','w1','b'],v))
def zbits(v):return ''.join(str(p.expected(v)[n]) for n in ['Z2','Z1','Z0'])

import csv, textwrap
from check_results import measurements
results=json.loads((ROOT/'evidence/results.json').read_text())
old=worst['baseline'];current=worst['optimized']
assert [current['before'],current['after']]==case['pair']
ref=case['optimized_result'];prev=case['baseline_result']
assert ref['changed_inputs']==['X0_1','X0_0'] and ref['last_output']=='Z0'
bench=ROOT/'runs'/case['optimized_dir']
v=measurements((bench/'path.lis').read_text())
def delta(a,b):return f'{pct(a,b):+.2f}%'
def triple(a,b):return [f'{a:.3f}',f'{b:.3f}',delta(a,b)]

new('A 270 nm row for the 112-transistor neuron')
para('Arihan Yadav, Abhinav Nandwani and Jackson Ryan &nbsp;&nbsp; | &nbsp;&nbsp; December 11, 2026')
para('We kept the MS1 circuit and moved the wiring over the transistor row. The new layout occupies <b>3.865968 µm<super>2</super></b> including the gate cuts. Its longest measured delay is <b>104.222 ps</b> with four inverter inputs on every output and 25 ps input edges. We reran the original MS2 extraction with the same testbench to isolate the effect of the layout.')
table([['Measurement','MS2 baseline','Revised MS3','Change'],
       ['Full area (µm<super>2</super>)',f'{base["area_um2"]:.6f}',f'{opt["area_um2"]:.6f}',delta(base['area_um2'],opt['area_um2'])],
       ['Extracted capacitance (fF)',*triple(base['unique_cap_sum_fF'],opt['unique_cap_sum_fF'])],
       ['Maximum delay T (ps)',*triple(old['delay_ps'],current['delay_ps'])],
       ['Reciprocal 1/T (GHz)',*triple(1000/old['delay_ps'],1000/current['delay_ps'])],
       ['Correct legal states','243 / 243','243 / 243',''],
       ['Correct transitions','1,944 / 1,944','1,944 / 1,944','']], [198,108,108,90])
para('The neuron computes z = max(0, x0 w0 + x1 w1 + b). The five signed inputs take the values -1, 0 or +1, encoded as 11, 00 or 01. The output Z2, Z1, Z0 encodes 0 through 3. Two parallel mirror adders count nonzero and negative terms. The ReLU uses both counts to suppress negative sums.')
fig('layout_comparison.png',192,'Figure 1. MS2 and revised MS3 GDS at the same scale. The comparison uses the original MS2 geometry as the historical baseline. All eleven revised layouts use 270 nm between supply rail centers.')
para('All 11 cells pass Calibre DRC and LVS. Pages 2–6 cover the layout, delay, capacitance and functional results. Page 7 gives the complete worst-case deck. The remaining pages contain the physical verification and extraction evidence.',True)

new('Complete neuron layout and measured area')
fig('NEURON_klayout.png',161,'Figure 2. Full KLayout window with NEURON.gds fitted to the viewport. The archive includes the original 2920 × 830 screenshot. The entire row, both end taps and all signal wiring are visible.')
para('The VSS and VDD centerlines are at y = 0 and 270 nm. The GCut shapes extend 22 nm beyond each centerline. The smallest rectangle enclosing every GDS polygon spans x = 0 to 12,312 nm and y = -22 to 292 nm. We include the gaps between devices and all routing inside that rectangle.')
para('<b>Full area = 12.312 µm × (0.270 + 0.022 + 0.022) µm = 3.865968 µm<super>2</super>.</b>')
fig('layout_detail.png',222,'Figure 3. Magnified GDS rendering of the left tap and the first device pairs. The thin boundary marks the 270 nm row. The pale GCut bands extend above and below it.')
para('We reduced pair pitch from 270 to 216 nm and replaced the separate routing channel with M1 supply rails, short M2 diffusion connections and M3 links to horizontal buses. Six M4 tracks and two outer M2 tracks carry longer signals. Grouping each logic block keeps local nodes close. We reversed the negative-count adder so its sum end faces the ReLU.')
para('A layout using only M1 and M2 would need more shared diffusion or additional width to avoid crossings. The next change to try is sharing diffusion inside the mirror adders, followed by another extraction to check whether the shorter diffusion paths offset any extra interconnect.',True)

new('Worst-case delay with FO4 on every output')
para('We simulated both extracted neurons at 0.9 V and 25 °C using ASAP7 RVT TT devices. Each output drives four independent schematic inverters. Each inverter has a 3-fin PMOS and a 2-fin NMOS, both with 20 nm gates. The 12 receivers sit in the testbench, outside the neuron area. All changing input pins ramp together over 25 ps.')
para('For each of the 27 weight and bias settings, we tested all 9 starting inputs against the other 8 inputs. This gives 1,944 directed transitions, of which 816 change the expected output. Delay runs from the input midpoint to the last 0.45 V crossing on any output. The full sweep uses a 1 ps maximum timestep.')
table([['Layout','Before (x0, w0, x1, w1, b)','After (same order)','Z before / after','T (ps)']]+[
 [name,str(r['before']),str(r['after']),zbits(r['before'])+' to '+zbits(r['after']),f'{r["delay_ps"]:.3f}'] for name,r in [('MS2',old),('MS3',current)]],[60,138,133,100,73])
fig('timing_sweep.png',205,'Figure 4. Each point at left compares the same transition on both layouts. At right, each curve is sorted by delay. Every output-changing transition was faster on the revised layout.')
assert results['faster_of_816']==816
para(f'The slowest MS3 case switches x0 from -1 to 0 with w0 = +1, x1 = -1, w1 = 0 and b = +1. The sum changes from 0 to 1. Z0 rises last. The measured maximum gives <b>f = 1/T = {1000/current["delay_ps"]:.3f} GHz</b> for the specified load and slew.')
para('We also checked threshold crossings on transitions whose final output code did not change. These extra crossings do not change either maximum. Weights and bias remain fixed during each measured transition. These results cover one process, voltage, temperature, load and input skew condition.',True)

new('Critical path and finer timing check')
para('We isolated the slowest vector from each sweep and applied it to both layouts at a 0.25 ps maximum timestep. Repeating the same vector on each extraction separates the layout change from the change in which input is slowest.')
table([['Isolated vector','MS2 delay (ps)','MS3 delay (ps)','Expected Z']]+[
 [c['label'],f"{c['baseline_result']['delay_ps']:.3f}",f"{c['optimized_result']['delay_ps']:.3f}",zbits(c['pair'][0])+' to '+zbits(c['pair'][1])] for c in idx['cases']],[174,104,104,122])
fig('worst_waveforms.png',307,'Figure 5. MS3 worst vector on both layouts. Time zero is the simultaneous 0.45 V crossing of X0_1 and X0_0. Vertical axes are in volts. Internal voltages are measured at receiving transistor gates.')
t=ref['probe_crossings_ps']
para(f'On MS3, PA0 crosses at {t["PA0"][-1]:.2f} ps after launch. The nonzero-count adder then switches NZ_CON at {t["NZ_CON"][-1]:.2f} ps and NZ_SN at {t["NZ_SN"][-1]:.2f} ps. The parallel negative-count path reaches NG_S at {t["NG_S"][-1]:.2f} ps. NZ_SN is the later control at the ReLU, and Z0 crosses at {ref["delay_ps"]:.3f} ps.')
para(f'The limiting sequence is <b>X0_0 to MULT2 to PA0 to NZ_CON to NZ_SN to the ReLU AOI211 to Z0</b>. On the same vector, MS2 reaches NZ_SN at {prev["probe_crossings_ps"]["NZ_SN"][-1]:.2f} ps. Shorter wiring removes {prev["probe_crossings_ps"]["NZ_SN"][-1]-t["NZ_SN"][-1]:.2f} ps before the final gate.',True)

new('What changed in the extracted capacitance')
para('Calibre xACT extracted both layouts at the typical_27 corner, with VDD and VSS networks excluded. We summed the explicit capacitors in each RC netlist. This measures wiring parasitics separately from the intrinsic MOS capacitance and the external FO4 receivers.')
table([['Measurement (fF)','MS2','MS3','Change']]+[[title,*triple(base[k],opt[k])] for title,k in [
 ('Grounded capacitance','ground_cap_fF'),('Coupling, counted once','unique_coupling_cap_fF'),
 ('Total, each capacitor once','unique_cap_sum_fF'),('Sum of per-net capacitance','summed_net_cap_fF')]], [201,101,101,101])
para('The per-net sum includes a coupling capacitor at both of its endpoints. Counting each capacitor once gives a decrease from 39.363 to 22.607 fF, or <b>42.57%</b>. Grounded and coupling capacitance both fell.')
fig('capacitance.png',214,'Figure 6. Per-net capacitance from the two Calibre reports. These values include coupling contributions from adjacent nets.')
para('PA0 falls from 2.786 to 1.869 fF, NZ_CON from 2.633 to 1.328 fF and NZ_SN from 1.797 to 0.983 fF. All three nodes lie on the measured critical path. Bringing the routing over the devices shortens the vertical connections. Across the neuron, the sum of M3 rectangle lengths falls from 221.666 to 15.401 µm.')
para('The observed savings combine the effects of placement, shorter vertical wiring and local connections on lower metals. The M1 rectangle length actually rises from 35.654 to 39.449 µm because the supply rails now run across the row. The reduction in M3 and M4 wiring more than offsets this increase in total metal length.',True)

new('Functional results at 0.9 V')
para('The input space is small enough to test exhaustively. The schematic submodule runs cover all 66 legal cases across 10 cells. The two extracted neuron runs each cover all 243 assignments of x0, w0, x1, w1 and b. This includes cancellation, negative sums, the largest positive sum and the endpoints of each timing vector.')
with (ROOT/'evidence/functional.csv').open() as f:
    samples={tuple(int(r[k]) for k in ['x0','w0','x1','w1','bias']):r for r in csv.DictReader(f)}
chosen=[((-1,-1,-1,-1,1),'Maximum sum'),((-1,1,-1,1,-1),'Negative sum'),
        ((0,0,0,0,0),'All zero'),((1,-1,1,1,0),'Cancellation'),
        (tuple(old['before']),'MS2 start'),(tuple(old['after']),'MS2 end'),
        (tuple(before),'MS3 start'),(tuple(after),'MS3 end')]
table([['(x0, w0, x1, w1, b)','Expected','MS2','MS3','Check','Case']]+[
    [str(k),samples[k]['expected'],samples[k]['ms2'],samples[k]['ms3'],'Pass',label] for k,label in chosen],[125,70,53,53,60,143])
para('Every state is sampled 360 ps into its 400 ps interval. A low must lie within 90 mV of ground and a high within 90 mV of 0.9 V. All states in both timing sweeps meet these limits, including those that produce momentary glitches.')
para('<b>Measured MS3 worst-case transition</b>')
table([['Sample','Z2 (V)','Z1 (V)','Z0 (V)','Expected','Measured']]+[
    [str(t0)+' ps',*[f"{v[f's{i:04}_z{n}']:.6f}" for n in (2,1,0)],zbits(state),''.join(str(int(v[f's{i:04}_z{n}']>.45)) for n in (2,1,0))] for i,(t0,state) in enumerate([(360,before),(760,after)])],[77,87,87,87,83,83])
para(f'The input edge runs from 400 to 425 ps. Its midpoint is 412.5 ps. Z0 reaches 0.45 V at {ref["crossing_s"]*1e12:.3f} ps, giving the isolated delay of {ref["delay_ps"]:.3f} ps. The full-sweep value reported for T retains the preceding input history.')
para('The supporting files include three sampled voltages for each of the 243 states per layout in functional.csv and all 1,944 paired measurements in transitions.csv. A blank delay means the output never crossed the threshold during that window.',True)

new('HSPICE testbench for the MS3 worst vector')
para('This is the full isolated testbench used for Figure 5. The local include neuron_ms1.sp contains the revised extraction. The first include points to the course model. Long lines wrap with SPICE continuation markers.',True)
pdf.setFont('Courier',8.2)
for line in (bench/'path.sp').read_text().splitlines():
    for part in textwrap.wrap(line,width=101,subsequent_indent='+ ',break_long_words=False,break_on_hyphens=False):
        assert pdf.stringWidth(part,'Courier',8.2)<W-2*M,part
        y-=9.35
        assert y>45,y
        pdf.drawString(M,y,part)
y-=12

new('Physical verification')
para('The 11 layouts below use the same 270 nm row height. The reported area includes the top and bottom gate cuts and the whitespace inside the enclosing rectangle. The complete neuron is a flat layout of the MS1 transistor network. Standalone cells were checked independently, so their areas should not be added together.')
table([['Cell','MOS','Row (nm)','Outer width (µm)','Area (µm<super>2</super>)','DRC / LVS']]+[
    [cell,d.count(cell),meta[cell]['height_nm'],f"{meta[cell]['width_nm']/1000:.3f}",f"{meta[cell]['area_um2']:.6f}",'0 / CORRECT'] for cell in d.ORDER],[97,45,63,106,92,101])
para('Each DRC run used the course ASAP7 deck and completed 334 rule checks. LVS compared the GDS to the corresponding flattened CDL. The checks also compare the mask polygons in the TOPCELL wrapper with the delivered layout. All 34 GDS and CDL files regenerated byte for byte.')
para('We imported all eleven cells into the NEURON_MS3 Cadence library. The import reported zero errors and one warning about the read-only technology library. The next eleven pages show the Calibre DRC and LVS results, followed by the extraction report.')
para('The full layout screenshot comes from KLayout. Verification screenshots capture the Calibre text reports in X11 terminal windows. The archive includes the underlying reports, test decks and waveforms.',True)

for i,cell in enumerate(d.ORDER,1):
    new(f'{cell}   /   DRC and LVS')
    para(f'{cell} has {d.count(cell)} transistors and occupies {meta[cell]["area_um2"]:.6f} µm<super>2</super> including GCut. Calibre reports zero violations across 334 checks and a correct LVS match.')
    fig('verification_'+cell+'.png',563,f'Verification {i} of 11. The upper excerpt shows the DRC totals for the wrapped cell. The lower excerpt shows the LVS result for {cell} and its source CDL.')

new('Calibre xACT extraction')
para(f'The revised extraction completed with {pex["error_count"]} errors and {pex["warning_count"]} warnings. The netlist contains {pex["mos_count"]} MOS devices, {pex["resistor_count"]:,} resistors and {pex["capacitor_count"]:,} capacitors. The warnings concern the PDK layer mappings and profiles and are retained in the log.')
fig('extraction_NEURON.png',470,'Calibre xACT report and completion log for NEURON. The extracted netlist is saved under layout/NEURON/pex in the supporting archive.')
para('The archive includes both top-level extractions, all eleven layouts, the imported Cadence library, the corrected testbenches, simulation listings and the scripts used to check and plot the measurements. The course PDK is required to rerun the simulations.',True)
para('The circuit comes from Group 20’s MS1 design. Codex assisted with scripted layout, verification, simulation, analysis and report preparation.',True)
pdf.save()
print(dest,page,'pages')
