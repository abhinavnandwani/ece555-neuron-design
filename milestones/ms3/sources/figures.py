#!/usr/bin/env python3
"""Render the delivered GDS and measured simulation evidence."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon,Patch
import numpy as np
import analyze
import check_results as c

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'evidence/images';OUT.mkdir(parents=True,exist_ok=True)
BASE=ROOT/'baseline'
COLORS={1:'#c29bc9',2:'#aeb3b7',7:'#ca5147',10:'#f7e8a2',11:'#6fa96c',16:'#714978',17:'#e5a36f',18:'#333333',19:'#4674aa',20:'#d37c41',21:'#222222',25:'#222222',30:'#61a1a6',35:'#222222',40:'#c7a334',88:'#ceac83',100:'#303840'}
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False})

def draw_layout(ax,path,title,box=None):
    shapes=analyze.gds_shapes(path)
    for layer in [1,2,11,7,10,88,17,16,18,19,21,20,25,30,35,40,100]:
        for s in shapes:
            if s['layer']==layer:
                ax.add_patch(Polygon(s['xy'],closed=True,facecolor='none' if layer==100 else COLORS[layer],edgecolor=COLORS[layer],lw=.3,alpha=.6 if layer in [1,2,30,40] else .9))
    if box is None:
        g=analyze.geometry(path);box=(-.05,g['width_um']+.05,-.03,g['height_um']+.05)
    ax.set(xlim=box[:2],ylim=box[2:],xlabel='x (um)',ylabel='y (um)',title=title)
    ax.set_aspect('equal')

def layouts():
    fig,axs=plt.subplots(2,1,figsize=(12,4.6),layout='constrained')
    box=(-.06,15.40,-.065,1.51)
    draw_layout(axs[0],BASE/'NEURON/NEURON.gds','Milestone 2: 15.336 x 1.440 um',box)
    draw_layout(axs[1],ROOT/'layout/NEURON/NEURON.gds','Milestone 3: 12.312 x 0.314 um',box)
    fig.savefig(OUT/'layout_comparison.png',dpi=220);plt.close(fig)
    fig,ax=plt.subplots(figsize=(8.5,5.8),layout='constrained')
    draw_layout(ax,ROOT/'layout/NEURON/NEURON.gds','Optimized layout detail',(-.02,.87,-.055,.33))
    ax.legend(handles=[Patch(color=COLORS[n],label=label) for n,label in [(1,'Well'),(2,'Fin'),(7,'Gate'),(11,'Active'),(19,'M1'),(20,'M2'),(30,'M3'),(40,'M4')]],loc='upper center',bbox_to_anchor=(.5,-.12),ncol=4,fontsize=9)
    fig.savefig(OUT/'layout_detail.png',dpi=200);plt.close(fig)

def capacitance():
    report=json.loads((ROOT/'evidence/comparison.json').read_text())
    names=['PA0','PA1','PB0','PB1','NZ_CON','NZ_SN','NG_CON','NG_SN','NG_C','NG_S']
    fig,ax=plt.subplots(figsize=(10,3.8),layout='constrained');x=np.arange(len(names));w=.36
    ax.bar(x-w/2,[report['baseline']['net_cap_fF'][n] for n in names],w,label='Milestone 2',color='#92999e')
    ax.bar(x+w/2,[report['optimized']['net_cap_fF'][n] for n in names],w,label='Milestone 3',color='#3f718b')
    ax.set(xticks=x,xticklabels=names,ylabel='Extracted net capacitance (fF)');ax.tick_params(axis='x',rotation=35)
    ax.legend(frameon=False);ax.grid(axis='y',alpha=.18);fig.savefig(OUT/'capacitance.png',dpi=200);plt.close(fig)

def timing_sweep():
    data=[json.loads((ROOT/'runs'/d/'checked_results.json').read_text()) for d in ('baseline-full','optimized-full')]
    key=lambda t:(tuple(t['before']),tuple(t['after']))
    maps=[{key(t):t['delay_ps'] for t in r['timing'] if t['output_changes']} for r in data]
    assert set(maps[0])==set(maps[1]) and len(maps[0])==816
    keys=sorted(maps[0]);x=np.array([maps[0][k] for k in keys]);y=np.array([maps[1][k] for k in keys])
    fig,axs=plt.subplots(1,2,figsize=(10,3.8),layout='constrained')
    axs[0].scatter(x,y,s=10,alpha=.55,color='#3f718b');mx=max(x.max(),y.max())*1.05
    axs[0].plot([0,mx],[0,mx],color='#777',ls='--',lw=1);axs[0].set(xlim=(0,mx),ylim=(0,mx),xlabel='Milestone 2 delay (ps)',ylabel='Milestone 3 delay (ps)',title='Same 816 output-changing transitions')
    axs[1].plot(np.sort(x),label='Milestone 2',color='#777');axs[1].plot(np.sort(y),label='Milestone 3',color='#3f718b')
    axs[1].set(xlabel='Transition rank (sorted independently)',ylabel='Delay (ps)',title='Extracted delay distributions');axs[1].legend(frameon=False)
    fig.savefig(OUT/'timing_sweep.png',dpi=200);plt.close(fig)

def refined_waveforms():
    idx=json.loads((ROOT/'evidence/refinement_index.json').read_text());case=idx['cases'][-1]
    data=[]
    for label in ['baseline','optimized']:
        folder=ROOT/'runs'/case[label+'_dir'];m=json.loads((folder/'manifest.json').read_text())
        waves=c.waveforms((folder/'path.lis').read_text());data.append((m,waves))
    detail=json.loads((ROOT/'runs'/case['optimized_dir']/'refined_timing.json').read_text())
    names=detail['changed_inputs']+['PA0','NZ_CON','NZ_SN','NG_S','Z1','Z0']
    fig,axes=plt.subplots(len(names),1,figsize=(9,1.07*len(names)),sharex=True,layout='constrained')
    for ax,name in zip(axes,names):
        for i,(manifest,waves) in enumerate(data):
            key='xdut.'+manifest['probe_nodes'][name].lower() if name in manifest['probe_nodes'] else name.lower()
            ts,vs=zip(*waves[key]);ax.plot(np.array(ts)*1e12-412.5,vs,lw=1.5,color=['#777','#2c6d8c'][i],ls=['--','-'][i],label=['Milestone 2','Milestone 3'][i])
        ax.axvline(0,color='#777',ls=':',lw=.7);ax.axhline(.45,color='#aaa',lw=.5);ax.set(ylabel=name,ylim=(-.12,1.02),yticks=[0,.45,.9],xlim=(-30,185));ax.grid(axis='x',alpha=.16)
    axes[0].legend(loc='lower right',bbox_to_anchor=(1,1.02),ncol=2,frameon=False);axes[-1].set_xlabel('Time from the input 50% crossing (ps)')
    fig.savefig(OUT/'worst_waveforms.png',dpi=200);plt.close(fig)

if __name__=='__main__':
    layouts()
    if (ROOT/'evidence/comparison.json').exists():capacitance()
    if (ROOT/'runs/optimized-full/checked_results.json').exists():timing_sweep()
    if (ROOT/'evidence/refinement_index.json').exists():refined_waveforms()
