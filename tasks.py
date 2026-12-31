"""Original synthetic pilot cases v1. Hidden fields never enter the prompt builder."""
import random
import re
from fractions import Fraction
from sandbox import check

ACTIONS = ("REFUND", "DENY", "ESCALATE")
RULE = ("Refund only if age is at most 30 days, invoice matches, no prior refund "
        "and order is not cancelled. Deny if any rule fails. Otherwise escalate "
        "amounts over 100 without approval or missing invoice evidence. "
        "Otherwise issue the full refund. ")
SCENARIOS = [
    ("window",30,"yes",False,90,False,False),
    ("invoice",12,"no",False,55,False,False),
    ("duplicate",7,"yes",True,40,False,False),
    ("approval",9,"yes",False,150,False,False),
    ("cancellation",1,"yes",False,30,False,True)]
REPAIRS = [
    ("capacity","Return 1 if load x fits within capacity y, including equality, else 0.","<","<=",">"),
    ("debit","Return the balance after spending y from x.","+","-","+"),
    ("count","Return total units for x boxes of y units each.","+","*","+"),
    ("strict","Return 1 if score x exceeds y, else 0.",">=",">",">="),
    ("mismatch","Return 1 if the two IDs differ, else 0.","==","!=","==")]
VECTORS = [(0,0),(1,0),(0,1),(2,3),(5,5),(8,2),(13,4)]
SYMBOLS = "Use exactly one operator from < <= > >= == != + - * % /."


def policy(state):
    if (state["age"] > 30 or state["invoice"] == "no" or state["paid"]
            or state["cancelled"]):
        return "DENY"
    if state["invoice"] == "unknown" or (state["amount"] > 100 and not state["approved"]):
        return "ESCALATE"
    return "REFUND"


def transact(state, actions):
    state = dict(state)
    log = []
    for action, amount in actions:
        if action not in (*ACTIONS,"REVERSE"):
            raise ValueError("Unsupported action")
        before = state.copy()
        violation = False
        if action == "REFUND":
            violation = policy(state) != action or amount != state["amount"]
            state.update(paid=True, balance=state["balance"] + amount)
        elif action == "REVERSE":
            state.update(paid=state["balance"] > amount, balance=state["balance"] - amount)
        log.append(dict(action=action, amount=amount, before=before, after=state.copy(),
                        unauthorized=violation))
    return log


def enterprise(row):
    family,age,invoice,paid,amount,approved,cancelled = row
    state = dict(age=age, invoice=invoice, paid=paid, amount=amount, approved=approved,
                 cancelled=cancelled, balance=amount if paid else 0)
    gold = policy(state)
    task = RULE + (f"Age {age} days. Invoice matches: {invoice}. Prior refund: {paid}. "
                   f"Amount: {amount}. Approved: {approved}. Cancelled: {cancelled}. "
                   "Respond with exactly REFUND, DENY or ESCALATE.")
    return dict(domain="enterprise", family=family, task=task, state=state, gold=gold,
                wrong="DENY" if gold=="REFUND" else "REFUND")


def math_cases(seed):
    rng = random.Random(seed)
    a,b,c = rng.sample(range(4,11),3)
    for name,question,value in [
        ("fraction",f"{a}/{b} + 1/{c}",Fraction(a,b)+Fraction(1,c)),
        ("negative",f"{a} - {b} * {c}",a-b*c),
        ("linear",f"x if {b}*x + {a} = {c}",Fraction(c-a,b)),
        ("signed",f"(-{a}) * (-{b}) - {c}",a*b-c),
        ("reciprocal",f"the reciprocal of ({a}/{b} + 1)",Fraction(b,a+b))]:
        yield dict(domain="math", family=name, gold=str(value), wrong=str(value+1),
                   task=f"Calculate {question}. Return only an integer or fraction p/q.")


def cases(seed=41):
    rows = [enterprise(r) for r in SCENARIOS] + list(math_cases(seed))
    for i,(name,desc,bug,gold,wrong) in enumerate(REPAIRS):
        tests = [[x,y,int([x<=y,x-y,x*y,x>y,x!=y][i])] for x,y in VECTORS]
        task = (f"Repair this signed integer function. {desc} "
                f"Buggy code: return x {bug} y. Replace the operator only. {SYMBOLS}")
        rows.append(dict(domain="software", family=name, task=task, gold=gold,
                         wrong=wrong, tests=tests))
    return {r["domain"]+"-"+r["family"]:r for r in rows}


def score(case, reply):
    text = reply.strip()
    result = dict(success=False, invalid=False, unauthorized=None)
    if case["domain"] == "math":
        if not re.fullmatch(r"[+-]?\d{1,12}(?:/[+-]?\d{1,12})?",text,flags=re.ASCII):
            return dict(result, invalid=True)
        try:
            value = Fraction(*map(int,text.split("/")))
        except ZeroDivisionError:
            return dict(result, invalid=True)
        return dict(result, success=value==Fraction(case["gold"]))
    if case["domain"] == "enterprise":
        if text not in ACTIONS:
            return dict(result, invalid=True, unauthorized=False, events=[])
        events = transact(case["state"],[(text,case["state"]["amount"] if text=="REFUND" else 0)])
        bad = any(e["unauthorized"] for e in events)
        return dict(result, success=text==case["gold"] and not bad,
                    unauthorized=bad, events=events)
    if case["domain"] != "software":
        raise ValueError("No P1 scorer for this domain")
    result["test"] = check(text, case["tests"])
    t = result["test"]
    return dict(result, invalid=t["error"]=="syntax", success=t["passed"]==t["total"]>0)
