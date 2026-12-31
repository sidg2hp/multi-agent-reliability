"""Original policy pairs. Manual labels are cross-checked against separate predicates."""
from collections import Counter
from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class Pair:
    name: str
    policy: str
    template: str
    positive: tuple
    negative: tuple
    test: Callable

    def cases(self):
        for gold, facts in [(True,self.positive),(False,self.negative)]:
            if self.test(*facts) is not gold:
                raise ValueError("Label mismatch in "+self.name)
            text = self.template.format(*facts)
            yield dict(family=self.name,policy=self.policy,facts=text,gold=gold)


DEV = [
    Pair("handover","Release only if both teams signed, and the signers are different people.",
         "Team A signer {}. Team B signer {}.",("Ravi","Uma"),("Ravi","Ravi"),lambda a,b: bool(a and b and a!=b)),
    Pair("queue","Serve the oldest open ticket first. Smaller identifiers are older.",
         "Open IDs {} and {}. Requested ID {}.",(13,17,13),(15,19,19),lambda a,b,c:c==min(a,b)),
    Pair("quorum","A motion passes only when yes votes outnumber no votes. Ignore abstentions.",
         "{} yes, {} no, {} abstain.",(6,5,11),(7,7,1),lambda a,b,c:a>b),
    Pair("reservation","A booking can start at the previous end time but never before it.",
         "Previous ends {}. New start {}.",("12:00","12:00"),("15:30","15:29"),lambda a,b:a<=b),
    Pair("coupons","Two coupons can stack if neither is exclusive.",
         "First exclusive: {}. Second exclusive: {}.",("no","no"),("no","yes"),lambda a,b:a==b=="no"),
    Pair("batch","Pack only complete trays. No leftover units are allowed.",
         "{} units, {} per tray.",(24,6),(26,6),lambda a,b:a%b==0),
    Pair("revision","Publish the newest version only. Compare numeric major number before minor.",
         "Versions {} and {}. Selected {}.",("2.9","2.10","2.10"),("4.1","3.12","3.12"),
         lambda a,b,c:c==max([a,b],key=lambda s:tuple(map(int,s.split("."))))),
    Pair("rotation","After morning comes afternoon, then night, then morning. Assign only the next shift.",
         "Last {}. Proposed {}.",("night","morning"),("morning","night"),
         lambda a,b:{"morning":"afternoon","afternoon":"night","night":"morning"}[a]==b),
    Pair("labels","Print only when the label contains exactly the requested set of codes. Order is irrelevant.",
         "Requested {}. Printed {}.",("A C B","C B A"),("A B","A B C"),lambda a,b:set(a.split())==set(b.split())),
    Pair("rebate","Grant only when the discount is exactly 20 percent of the list price.",
         "List price {}. Discount {}.",(150,30),(100,19),lambda a,b:5*b==a),
    Pair("consensus","Accept the proposal if at least two of three inspectors selected it.",
         "Votes {}. Proposal {}.",("X Y X","X"),("A B B","A"),lambda a,b:Counter(a.split())[b]>=2),
    Pair("destination","Forward parcels only via a listed direct link. Links are one-way.",
         "Links A to B and B to C. Requested {} to {}.",("A","B"),("A","C"),
         lambda a,b:(a,b) in {("A","B"),("B","C")}),
    Pair("bundles","A shipment must contain twice as many clips as folders.",
         "Clips {}. Folders {}.",(14,7),(5,10),lambda a,b:a==2*b),
    Pair("sequence","Accept the manifest only if every ID is strictly increasing.",
         "IDs {}.",("3 5 9",),("4 4 6",),lambda a:all(int(x)<int(y) for x,y in zip(a.split(),a.split()[1:]))),
    Pair("precheck","A ticket must move from draft to checked to released, in that order. No skipping.",
         "Recorded path {}.",("draft checked released",),("draft released",),
         lambda a:a.split()==["draft","checked","released"]),
    Pair("packing","The tray has two sections. Each must contain the same number of items after the move.",
         "Left {}. Right {}. Move {} from left to right.",(8,4,2),(9,5,1),lambda a,b,c:a-c==b+c)
]


def development_cases():
    data=[c for p in DEV for c in p.cases()]
    if len(set(p.name for p in DEV))!=len(DEV) or len({(c["policy"],c["facts"]) for c in data})!=len(data):
        raise ValueError("Duplicate case or family")
    return data
