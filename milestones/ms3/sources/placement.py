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
