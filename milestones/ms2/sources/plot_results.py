#!/usr/bin/env python3
"""Plot HSPICE functional and timing results."""
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import prepare as p
import check_results as c
r=p.ROOT;out=r/'evidence/images';out.mkdir(exist_ok=True,parents=True)
plt.rcParams.update({'font.size':11,'axes.spines.top':False,'axes.spines.right':False,'figure.dpi':160})
colors=['#b33b32','#2670a4','#16856c']
manifest=json.loads((r/'runs/functional-20261201-03/manifest.json').read_text())
states=manifest['functional']['functional_neuron']['states']
fig,axes=plt.subplots(3,1,figsize=(9,6.2),sharex=True,layout='constrained')
for j,pin in enumerate(['Z2','Z1','Z0']):
 ax=axes[j];expected=[s['expected'][pin]*.9 for s in states]
 ax.step(range(243),expected,where='mid',color='#b5bdc5',lw=2,label='Expected rail')
 for folder,label,color,marker in [('functional-20261201-03','Schematic',colors[1],'.'),('postlayout-20261201','Extracted RC',colors[2],'+')]:
  m=c.measurements((r/'runs'/folder/'functional_neuron.lis').read_text())
  ax.plot(range(243),[m[f's{i:04}_{pin.lower()}'] for i in range(243)],marker,ms=3,color=color,label=label)
 ax.set(ylim=(-.12,1.05),ylabel=pin+' (V)',yticks=[0,.45,.9]);ax.grid(alpha=.15)
axes[0].legend(ncol=3,loc='upper right',fontsize=9)
axes[-1].set_xlabel('Legal input/weight/bias case (CSV index 0–242)')
fig.suptitle('All 243 legal neuron states at VDD = 0.9 V')
fig.savefig(out/'functional_neuron.png');plt.close(fig)
fig,axes=plt.subplots(2,1,figsize=(9,5.8),sharex=True,layout='constrained')
for name,label,color in [('worst_schematic','Schematic',colors[1]),('worst_extracted','Extracted RC',colors[2])]:
 w=c.waveforms((r/'runs/postlayout-20261201'/(name+'.lis')).read_text())
 for ax,pin in zip(axes,['x0_0','z0']):
  ts=np.array(w[pin]);time=(ts[:,0]-402.5e-12)*1e12;sel=(time>=-30)&(time<=300)
  ax.plot(time[sel],ts[sel,1],label=label,color=color,lw=1.6,ls='--' if name=='worst_schematic' else '-')
for ax,pin in zip(axes,['X0[0]','Z0']):
 ax.axhline(.45,lw=.7,color='gray',ls=':');ax.axvline(0,lw=.7,color='gray',ls=':');ax.set(ylabel=pin+' (V)',ylim=(-.08,.98));ax.grid(alpha=.15)
axes[1].legend(loc='lower right');axes[1].set_xlabel('Time from input 0.45 V crossing (ps)')
fig.suptitle('X0: +1 → 0; W0 = −1, X1 = 0, W1 = +1, B = +1; Z: 000 → 001')
fig.savefig(out/'worst_transition.png');plt.close(fig)
print('Simulation figures saved.')
