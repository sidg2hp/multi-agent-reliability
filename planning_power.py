"""Hypothetical clustered paired contrasts for planning only, not pilot inference."""
import math
from random import Random


def simulate(families, effect, rho, discord=.30, repeats=2000, seed=97):
    """Four distinct tasks per family. Shared draws induce exchangeable correlation.

    D is the per-task difference of differences. Here D takes -1,0,+1 only.
    At most one of the two proposal comparisons changes per task.
    """
    if not (families>=2 and 0<=rho<=1 and abs(effect)<=discord<=1):
        raise ValueError("Invalid scenario")
    rng=Random(seed)
    positive=(discord+effect)/2
    def contrast():
        u=rng.random()
        return 1 if u<positive else (-1 if u<discord else 0)
    reject=cover=0
    for _ in range(repeats):
        total=squares=0
        for _ in range(families):
            x=contrast() if rng.random()<rho else (contrast()+contrast()+contrast()+contrast())/4
            total+=x
            squares+=x*x
        mean=total/families
        se=math.sqrt(max(0,squares-total*mean)/(families*(families-1)))
        reject+=abs(mean)>1.96*se
        cover+=abs(mean-effect)<=1.96*se
    return dict(rejection=reject/repeats,coverage=cover/repeats)


if __name__=="__main__":
    print("families,rho,effect,rejection,coverage")
    for n in (30,60,120,240):
        for rho in (.1,.5):
            for effect in (0,.10):
                result=simulate(n,effect,rho)
                print(n,rho,effect,result["rejection"],result["coverage"],sep=",")
