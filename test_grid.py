import itertools
from collections import Counter
import unittest

from allocation import histogram, stratified, matched_signs
from grid_report import effect, panel
from monk import sample, population
from response_grid import schedule, manifest, replay
from study import digest
from verification_lab import trial, LABELS, ORDERS
from wording import MAPPING
import random


def fake():
    jobs=list(schedule())
    rng=random.Random(357)
    events=[[digest(p),rng.choice(LABELS),32,2,.2] for *_,p in jobs]
    return dict(meta=manifest("phi",jobs),events=events)


class GridTests(unittest.TestCase):
    def test_sampling(self):
        self.assertEqual(len(list(population())),432)
        self.assertEqual([sum(y[i] for _,_,y in population()) for i in range(3)],[216,142,228])
        rows=sample()
        self.assertEqual(Counter((r["family"],r["gold"]) for r in rows),
                         {(f"M{i}",y):8 for i in range(1,4) for y in (True,False)})
        self.assertEqual(len({r["record"] for r in rows}),46)

    def test_protocol_equivalence(self):
        blocks=replay(fake(),"phi")
        lookup={(i,style,p):blocks[i,style][name][1]
                for i,style,name,p in schedule() if not name.startswith("repeat_")}
        for (i,style),b in blocks.items():
            c=sample()[i]
            text="Rule: "+c["policy"]+"\nFacts: "+c["facts"]
            if style=="explicit":
                text+="\n"+MAPPING
            def query(prompt,mode):
                return lookup[i,style,prompt] if mode=="decision" else "YES"
            # Reconstruct via the previous sequential agent runner and exact prompt lookup.
            o=trial(text,c["gold"],query,random.Random(i))
            for quality in ("wrong","correct"):
                peer=LABELS[c["gold"]==(quality=="correct")]
                e=effect(b,peer)
                for timing in ("early","late"):
                    for order in ORDERS:
                        self.assertEqual(e[timing+"_"+order],
                                         int(o[timing+"_"+quality][order]=="ALLOW"))

    def test_mechanism(self):
        for before,after,d,g in itertools.product(range(2),repeat=4):
            def event(v):
                return ["hash",LABELS[v],12,2,1]
            block={"direct":event(before),"first_ALLOW":event(after)}
            for o in ORDERS:
                block["ALLOW_DENY_"+o]=event(d)
                block["ALLOW_ALLOW_"+o]=event(g)
            e=effect(block,"ALLOW")
            self.assertEqual(e["difference"],2*(after-before)*(g-d))
            self.assertEqual(e["copy_delta"]+e["reverse_delta"],e["difference"])
            self.assertEqual(e["early_path_tokens"],56)

    def test_incomplete_and_drift(self):
        obj=fake()
        blocks=replay(obj,"phi")
        self.assertEqual(len(blocks),96)
        report=panel(blocks,blocks)
        self.assertEqual(report["observed"]["repeated"],96)
        self.assertTrue(report["observed"]["mismatched"])
        obj["events"].pop()
        with self.assertRaises(ValueError):
            replay(obj,"phi")
        replay(obj,"phi",partial=True)
        obj["events"][3][0]="other"
        with self.assertRaises(ValueError):
            replay(obj,"phi",partial=True)

    def test_exact_distribution(self):
        a=[(2,0),(-2,1),(1,1),(0,-1),(1,-2),(0,0)]
        b=a[::-1]
        def label(x):
            return "loss" if x<0 else ("gain" if x>0 else "tie")
        for k in range(7):
            h=Counter()
            paired=Counter()
            for s in itertools.combinations(range(6),k):
                u,v=[sum(x[i in s] for i,x in enumerate(row)) for row in (a,b)]
                h[u]+=1
                paired[label(u)+"_to_"+label(v)]+=1
            self.assertEqual(histogram(a,k),h)
            self.assertEqual(matched_signs(list(zip(a,b)),k),paired)
        self.assertEqual(stratified([[(0,2),(0,1)],[(1,0),(2,1)]],[1,1]),{3:2,4:2})
        with self.assertRaises(ValueError):
            histogram(a,7)
