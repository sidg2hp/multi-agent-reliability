"""Exact counts over fixed-size sets of erroneous recommendations.

Each pair contains integer timing benefits (counts summed over the two orders)
under correct and incorrect advice. Coefficients count assignments, not trials.
"""
from collections import Counter
from math import comb


def histogram(pairs,k):
    if not 0<=k<=len(pairs):
        raise ValueError("Invalid error count")
    base=sum(a for a,b in pairs)
    dp=[Counter() for _ in range(k+1)]
    dp[0][base]=1
    for i,(a,b) in enumerate(pairs):
        if type(a) is not int or type(b) is not int:
            raise ValueError("Expected integer effects")
        for j in range(min(k,i+1),0,-1):
            for v,n in dp[j-1].items():
                dp[j][v+b-a]+=n
    if sum(dp[k].values())!=comb(len(pairs),k):
        raise ValueError("Assignment count mismatch")
    return dp[k]


def stratified(groups,counts):
    d=Counter({0:1})
    for pairs,k in zip(groups,counts,strict=True):
        h=histogram(pairs,k)
        expanded=Counter()
        for x,n in d.items():
            for y,m in h.items():
                expanded[x+y]+=n*m
        d=expanded
    return d


def describe(h):
    total=sum(h.values())
    return dict(assignments=total,minimum=min(h),maximum=max(h),
                mean=sum(x*n for x,n in h.items())/total,
                worse=sum(n for x,n in h.items() if x<0),tie=h[0],
                better=sum(n for x,n in h.items() if x>0),
                distribution={str(x):h[x] for x in sorted(h)})


def matched_signs(pairs,k):
    """Joint counts preserving each case's error status across two formats."""
    if not 0<=k<=len(pairs):
        raise ValueError("Invalid error count")
    dp=[Counter() for _ in range(k+1)]
    dp[0][0,0]=1
    for i,((a,b),(c,d)) in enumerate(pairs):
        for j in range(min(k,i+1),-1,-1):
            new=Counter()
            for (x,y),n in dp[j].items():
                new[x+a,y+c]+=n
            if j:
                for (x,y),n in dp[j-1].items():
                    new[x+b,y+d]+=n
            dp[j]=new
    result=Counter()
    def label(v):
        return "gain" if v>0 else ("loss" if v<0 else "tie")
    for (x,y),n in dp[k].items():
        result[label(x)+"_to_"+label(y)]+=n
    if sum(result.values())!=comb(len(pairs),k):
        raise ValueError("Paired assignment count mismatch")
    return dict(sorted(result.items()))
