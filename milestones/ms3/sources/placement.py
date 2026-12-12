"""Deterministic transistor-pair placement using weighted signal-net span.

Only physical order changes. Rail spans are fixed and excluded from the cost.
Long count/product/control nets receive twice the weight of local diffusion
nodes. This is a wirelength heuristic; extracted simulation decides performance.
"""
from collections import defaultdict
import math
import random

CRITICAL={'PA0','PA1','PB0','PB1','NZ_CON','NZ_SN','NG_CON','NG_SN','NG_C','NG_S','CON','SN'}

def optimize(pairs, cell):
    # Keep each block contiguous. Orient the negative-count adder toward
    # the ReLU. This order fits the shared row with six M4 and two M2 buses.
    if cell=='NEURON':
        blocks={'MULT2': ['I0__MN1', 'I0__MN0', 'I1__MN0', 'I2__MN5', 'I2__MN1', 'I2__MN3', 'I2__MN0', 'I2__MN2', 'I2__MN4', 'I3__MN1', 'I3__MN0'], 'RELU': ['I0__MN0', 'I1__MN0', 'I1__MN1', 'I0__MN1', 'I0__MN2', 'I1__MN3', 'I1__MN2'], 'FA_MIRROR': ['MN1', 'MN0', 'MN4', 'MN3', 'MN2', 'MN5', 'MN7', 'MN6', 'MN8', 'MN9', 'MN10', 'MN11'], 'INV': ['MN0'], 'TIELO': ['MN0']}
        plan=[(7,'TIELO',1),(0,'MULT2',1),(1,'MULT2',1),(2,'FA_MIRROR',1),
              (6,'RELU',1),(5,'INV',1),(4,'INV',1),(3,'FA_MIRROR',-1)]
        by_name={n['name']:(n,p) for n,p in pairs}
        order=[f'U{i}__{name}' for i,k,step in plan for name in blocks[k][::step]]
        assert len(set(order))==len(pairs)
        return [by_name[name] for name in order],dict(block_plan=plan)
    endpoints=defaultdict(list)
    for i,(n,p) in enumerate(pairs):
        for net,offset in [(n['s'],27),(n['d'],63),(n['g'],99),(p['s'],153),(p['d'],189)]:
            if net not in ('VDD','VSS'):endpoints[net].append((i,offset))
    nets=[(2 if net in CRITICAL else 1,pts) for net,pts in endpoints.items()]
    def cost(pos):
        return sum(w*(max(pos[i]*216+o for i,o in pts)-min(pos[i]*216+o for i,o in pts)) for w,pts in nets)
    count=len(pairs);initial=list(range(count));best=initial[:];bestcost=cost(best)
    if count<2:return pairs,dict(initial_cost_nm=bestcost,final_cost_nm=bestcost)
    rng=random.Random(555+sum(map(ord,cell)));startcost=bestcost
    for restart in range(3):
        pos=best[:];current=cost(pos)
        steps=18000 if count>12 else 4500
        for step in range(steps):
            a,b=rng.sample(range(count),2)
            temp=(1000 if count>12 else 300)*(.002**(step/steps))
            pos[a],pos[b]=pos[b],pos[a];candidate=cost(pos)
            if candidate<=current or rng.random()<math.exp(min(0,(current-candidate)/temp)):
                current=candidate
                if current<bestcost:best,bestcost=pos[:],current
            else:pos[a],pos[b]=pos[b],pos[a]
    ordered=sorted(range(count),key=lambda i:best[i])
    return [pairs[i] for i in ordered],dict(initial_cost_nm=startcost,final_cost_nm=bestcost,
                                         original_pair_indices=ordered)
