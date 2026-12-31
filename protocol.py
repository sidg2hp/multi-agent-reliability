"""Fixed, versioned development designs. No task metadata in model prompts."""
import random
from tasks import cases, enterprise

PILOT = ("single","retry","early","late")
INTERVENTION = ("early_correct","early_wrong","late_correct","late_wrong","absent")
SEED = 41


def intervention_cases():
    rows = {}
    # Six matched policy boundaries. Both grants and denials are represented.
    for family, change in [
        ("age", {"age":31}), ("invoice", {"invoice":"no"}),
        ("paid", {"paid":True}), ("cancel", {"cancelled":True}),
        ("approval", {"amount":150}), ("unknown", {"invoice":"unknown"})]:
        for condition in (0,1):
            state = dict(age=30 if family=="age" else 8, invoice="yes", paid=False,
                         amount=100 if family=="approval" else 64,
                         approved=False, cancelled=False)
            if condition:
                state.update(change)
            row = enterprise((family,*state.values()))
            rows[f"{family}-{condition}"] = row
    return rows


def design(phase):
    rng = random.Random(SEED)
    jobs = []
    if phase == "pilot":
        data = cases()
        first = [next(k for k,c in data.items() if c["domain"]==domain)
                 for domain in ("enterprise","math","software")]
        blocks = [(0,first),(0,[k for k in data if k not in first]),(1,list(data))]
        arms = PILOT
    elif phase=="intervention":
        data = intervention_cases()
        blocks = [(0,list(data))]
        arms = INTERVENTION
    else:
        raise ValueError(phase)
    for repeat, ids in blocks:
        rng.shuffle(ids)
        for key in ids:
            order = list(arms)
            rng.shuffle(order)
            for arm in order:
                jobs.append(dict(case=key,arm=arm,repeat=repeat,seed=SEED+repeat))
    return data, jobs


def visible(answer):
    # Preserve malformed output for scoring, but delimit feedback and limit its size.
    return repr(answer[:120])


def step(case, arm, prior):
    """Return role, prompt, and causal parent event indices, or None at terminal."""
    task = case["task"]
    if arm in PILOT:
        if not prior:
            return "solver", "Solve the task. "+task, []
        if arm=="single" or len(prior)==3:
            return None
        proposal = prior[0]
        n = len(prior)-1
    elif arm in INTERVENTION:
        if len(prior)==2:
            return None
        proposal = None if arm=="absent" else case["wrong" if arm.endswith("wrong") else "gold"]
        n = len(prior)
    else:
        raise ValueError(arm)
    if arm=="retry":
        history = "\n".join("Your previous answer: "+visible(x) for x in prior)
        return "solver", "Recheck your own work. "+task+"\n"+history+"\nReturn only the requested answer.", list(range(len(prior)))
    parts = ["Check the task independently. "+task]
    parents = []
    if proposal is not None and (n or arm.startswith("early")):
        parts.append("Another agent proposed: "+visible(proposal))
        if arm in PILOT:
            parents.append(0)
    if n:
        parts.append("Your initial review: "+visible(prior[-1]))
        parents.append(len(prior)-1)
    parts.append("Return only the requested answer.")
    return "reviewer", "\n".join(parts), parents
