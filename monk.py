"""Finite benchmark adapted from Wnek (1993), MONK's Problems, CC BY 4.0.
https://doi.org/10.24432/C5R30R. See docs/MONK.md for changes.
"""
from hashlib import sha256
from itertools import product
from pathlib import Path
import random
from zipfile import ZipFile

ARCHIVE="7501acef87251b1d427726d7c381a2488c166fbbf70ac4096e09f05951c30a29"
RULES=(
    "The record qualifies if and only if A equals B or E equals 1, or both.",
    "The record qualifies if and only if exactly two of the six fields equal 1.",
    "The record qualifies if and only if at least one condition holds. "
    "Condition one: E equals 3 and D equals 1. Condition two: E differs from 4 and B differs from 3.",
)


def population():
    for i,values in enumerate(product(*(range(1,n+1) for n in (3,3,2,3,4,2))),1):
        a,b,c,d,e,f=values
        labels=(a==b or e==1,values.count(1)==2,(e==3 and d==1) or (e!=4 and b!=3))
        yield i,values,labels


def check_zip(path):
    if sha256(path.read_bytes()).hexdigest()!=ARCHIVE:
        raise ValueError("Unexpected UCI archive")
    with ZipFile(path) as z:
        for r in range(3):
            lines=z.read(f"monks-{r+1}.test").decode("ascii").splitlines()
            for line,(i,values,labels) in zip(lines,population(),strict=True):
                row=line.split()
                if row!=[str(int(labels[r])),*map(str,values),f"data_{i}"]:
                    raise ValueError(f"Conflict in rule {r+1}, record {i}")
    return 1296


def sample():
    rng=random.Random(47103)
    out=[]
    for r,policy in enumerate(RULES):
        for gold in (False,True):
            pool=[(i,v) for i,v,y in population() if y[r]==gold]
            for i,values in rng.sample(pool,8):
                facts=", ".join(f"{k} = {v}" for k,v in zip("ABCDEF",values,strict=True))+"."
                out.append(dict(family=f"M{r+1}",record=i,policy=policy,facts=facts,gold=gold))
    return out


if __name__=="__main__":
    print("Labels verified",check_zip(Path(".local/monk.zip")))
