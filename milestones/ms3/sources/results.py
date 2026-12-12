"""Build compact timing and functional tables from the checked HSPICE results."""
from pathlib import Path
import csv,json
from check_results import measurements
from prepare import ROOT,expected


def bits(state):
    return ''.join(str(expected(state)[pin]) for pin in ['Z2','Z1','Z0'])


def summarize():
    evidence=ROOT/'evidence'
    comp=json.loads((evidence/'comparison.json').read_text())
    summary={}
    trans={}
    func={}
    for name in ('baseline','optimized'):
        d=ROOT/'runs'/(name+'-full')
        m=json.loads((d/'manifest.json').read_text())
        r=json.loads((d/'checked_results.json').read_text())
        assert r['passed'] and len(r['checked'])==28
        w=r['worst_output_changing_transition']
        vals=measurements((d/'functional_neuron.lis').read_text())
        states=m['functional']['functional_neuron']['states']
        assert len(states)==243
        for i,s in enumerate(states):
            key=tuple(s['values'])
            z=[vals[f's{i:04}_z{j}'] for j in (2,1,0)]
            read=''.join(str(int(v>.45)) for v in z)
            assert read==bits(key)
            func.setdefault(key,{})[name]=[read,*z]
        timings={(tuple(t['before']),tuple(t['after'])):t for t in r['timing']}
        for batch in m['timing']:
            for t in batch['transitions']:
                key=(tuple(t['before']),tuple(t['after']))
                event=timings.get(key)
                trans.setdefault(key,{})[name]=[event['last_crossing_output'],event['delay_ps']] if event else ['', '']
        summary[name]={k:comp[name][k] for k in ('area_um2','width_um','height_um','unique_cap_sum_fF','netlist_sha256')}
        summary[name].update(worst=w,frequency_GHz=1000/w['delay_ps'],all_crossings_max=r['worst_including_same_output_glitches'],
                             functional=len(states),transitions=sum(len(b['transitions']) for b in m['timing']),
                             output_changing=sum(t['output_changes'] for t in r['timing']))
    assert len(trans)==1944 and len(func)==243
    with (evidence/'functional.csv').open('w',newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['x0','w0','x1','w1','bias','expected','ms2','ms2_z2_V','ms2_z1_V','ms2_z0_V','ms3','ms3_z2_V','ms3_z1_V','ms3_z0_V'])
        for k,a in sorted(func.items()):writer.writerow([*k,bits(k),*a['baseline'],*a['optimized']])
    with (evidence/'transitions.csv').open('w',newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['x0_from','w0','x1_from','w1','bias','x0_to','x1_to','z_from','z_to','ms2_last','ms2_ps','ms3_last','ms3_ps'])
        for (a,b),v in sorted(trans.items()):writer.writerow([*a,b[0],b[2],bits(a),bits(b),*v['baseline'],*v['optimized']])
    summary['faster_of_816']=sum(t['optimized'][1]<t['baseline'][1] for (a,b),t in trans.items() if bits(a)!=bits(b))
    summary['timing_reduction_pct']=100*(1-summary['optimized']['worst']['delay_ps']/summary['baseline']['worst']['delay_ps'])
    summary['setup']=dict(model='ASAP7 RVT TT',VDD_V=.9,temperature_C=25,edge_ps=25,load=m['load'],max_step_ps=1)
    summary['refined']=[]
    for c in json.loads((evidence/'refinement_index.json').read_text())['cases']:
        item=dict(label=c['label'],pair=c['pair'])
        for n in ('baseline','optimized'):
            item[n]=json.loads((ROOT/'runs'/c[n+'_dir']/'refined_timing.json').read_text())
        summary['refined'].append(item)
    (evidence/'results.json').write_text(json.dumps(summary,indent=2)+'\n')
    print('MS2 and MS3 maxima, ps',*(summary[n]['worst']['delay_ps'] for n in ('baseline','optimized')))
    print('Faster:',summary['faster_of_816'],'of 816')

if __name__=='__main__':summarize()
