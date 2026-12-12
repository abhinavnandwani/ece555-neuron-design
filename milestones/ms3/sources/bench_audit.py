"""Read the saved SPICE text independently of the deck generator."""
import math
import re
from check_results import number


def check_deck(text, inputs, outputs, states):
    flat=re.sub(r'\n\s*\+',' ',text)
    lines=[line.strip() for line in flat.splitlines() if line.strip()]
    assert 'VVDD VDD 0 0.9' in lines and 'VVSS VSS 0 0' in lines
    assert '.temp 25' in lines and not any(l[0].lower()=='c' for l in lines)
    start=lines.index('.subckt FO4_INV A Y VP VN')
    stop=lines.index('.ends FO4_INV')
    assert stop-start==3
    for device,pins,model,fins in zip(lines[start+1:stop],('Y A VN VN','Y A VP VP'),('nmos_rvt','pmos_rvt'),(2,3)):
        parts=device.split()
        assert parts[0][0].upper()=='M' and parts[1:5]==pins.split() and parts[5]==model
        params=dict(kv.lower().split('=') for kv in parts[6:])
        assert int(params['nfin'])==fins and math.isclose(number(params['l']),20e-9)
        assert math.isclose(number(params['w']),27e-9*fins)
    loads=[l.split() for l in lines if l.lower().startswith('xload')]
    assert len(loads)==4*len(outputs)==len({l[2] for l in loads})==len({l[0] for l in loads})
    for name in outputs:
        bank=[l for l in loads if l[1]==name]
        assert len(bank)==4 and all(l[3:]==['VDD','VSS','FO4_INV'] for l in bank)
    for pin in inputs:
        sources=[s for s in lines if s.startswith('V'+pin+' ')]
        assert len(sources)==1
        match=re.fullmatch('V'+pin+' '+pin+r' 0 PWL\((.*)\)',sources[0])
        assert match,pin
        data=list(map(number,match[1].split()))
        expected=[0,states[0]['inputs'][pin]*.9]
        for i in range(1,len(states)):
            a,b=states[i-1]['inputs'][pin],states[i]['inputs'][pin]
            if a!=b:
                expected.extend([i*400e-12,.9*a,i*400e-12+25e-12,.9*b])
        assert len(data)==len(expected) and all(math.isclose(t,e,abs_tol=1e-18) for t,e in zip(data,expected)),pin


def check_run(path,m):
    import ms1_design as d
    assert m['edge_ps']==25 and m['vdd_V']==.9
    for name,entry in list(m['functional'].items())+[(b['name'],b) for b in m['timing']]:
        cell=d.CELLS[entry.get('cell','NEURON')]
        check_deck((path/(name+'.sp')).read_text(),cell['ins'],cell['outs'],entry['states'])
        for t in entry.get('transitions',[]):
            assert math.isclose(t['launch_s'],t['slot']*400e-12+12.5e-12,abs_tol=1e-18)
