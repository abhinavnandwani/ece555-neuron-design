#!/usr/bin/env python3
"""Render layout figures from GDS boundaries."""
import struct
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon,Patch
import prepare as p
r=p.ROOT;out=r/'evidence/images';out.mkdir(parents=True,exist_ok=True)
colors={1:'#bb78b8',2:'#929ca3',7:'#db5443',10:'#fcf6b1',11:'#78b778',16:'#714978',17:'#e5a36f',18:'#333333',19:'#4b78b8',20:'#e77745',21:'#222222',25:'#222222',30:'#6ba6ac',35:'#222222',40:'#d5b62c',88:'#ceac83',100:'#41546a'}
def read(path):
 data=path.read_bytes();i=0;shapes=[];s=None
 while i<len(data):
  size,kind=struct.unpack('>HH',data[i:i+4]);d=data[i+4:i+size];i+=size
  if kind==0x0800:s={}
  elif kind==0x0c00:s=None
  elif kind==0x0d02 and s is not None:s['layer']=struct.unpack('>h',d)[0]
  elif kind==0x1003 and s is not None:
   xy=struct.unpack('>'+'i'*(len(d)//4),d);s['xy']=[(xy[j]/4000,xy[j+1]/4000) for j in range(0,len(xy),2)]
  elif kind==0x1100 and s is not None:shapes.append(s);s=None
 return shapes
shapes=read(r/'layout/NEURON/NEURON.gds')
for file,box,size,title in [('layout_NEURON.png',(-.08,15.42,-.04,1.5),(13.6,2.6),'Neuron layout'),('layout_NEURON_detail.png',(-.03,1.90,-.04,1.55),(8.8,6.5),'Left-side tap and transistor slices')]:
 fig,ax=plt.subplots(figsize=size,layout='constrained')
 for layer in [1,2,11,7,10,88,17,16,18,19,21,20,25,30,35,40,100]:
  for s in shapes:
   if s['layer']!=layer:continue
   ax.add_patch(Polygon(s['xy'],closed=True,facecolor='none' if layer==100 else colors[layer],edgecolor=colors[layer],lw=.3,alpha=.6 if layer in [1,2,30,40] else .85))
 ax.set(xlim=box[:2],ylim=box[2:],xlabel='x (micrometers)',ylabel='y (micrometers)',title=title);ax.set_aspect('equal');ax.tick_params(labelsize=9)
 if 'detail' in file:ax.legend(handles=[Patch(color=colors[n],label=label) for n,label in [(1,'Well'),(2,'Fin'),(7,'Gate'),(11,'Active'),(19,'M1'),(20,'M2'),(30,'M3'),(40,'M4')]],loc='upper center',bbox_to_anchor=(.5,-.1),ncol=4,fontsize=9)
 fig.savefig(out/file,dpi=200);plt.close(fig)
print('Layout figures saved.')
