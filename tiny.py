"""Toy compositional generalization check. A different task from agent evaluation."""
import json
import time
from pathlib import Path
from resources import monitor
from transfer import cool


def dataset():
    # Learn two digit comparisons and a connective. Reserve the reversed pair.
    train,test=[],[]
    for a in range(10):
        for b in range(10):
            for op in [10,11]:
                for join in [12,13]:
                    for c in range(10):
                        first=a<=b if op==10 else a>b
                        second=b<=c
                        y=first and second if join==12 else first or second
                        split=test if (op,join)==(11,13) else train
                        split.append(([a,op,b,join,b,10,c],int(y)))
    return train,test


def fit(guard,seed):
    import torch
    from torch import nn
    torch.manual_seed(seed)
    train,test=dataset()
    def tensors(rows):
        x,y=zip(*rows)
        return torch.tensor(x,device="cuda"),torch.tensor(y,device="cuda")
    x,y=tensors(train)
    val,target=tensors(test)
    class Classifier(nn.Module):
        def __init__(self):
            super().__init__()
            self.embed=nn.Embedding(14,32)
            self.pos=nn.Parameter(torch.randn(1,7,32)*.1)
            self.layer=nn.TransformerEncoderLayer(32,4,64,dropout=0.,batch_first=True)
            self.out=nn.Linear(32,2)

        def forward(self,x):
            return self.out(self.layer(self.embed(x)+self.pos).mean(1))

    net=Classifier().cuda()
    opt=torch.optim.AdamW(net.parameters(),lr=.003)
    start=time.monotonic()
    history=[]
    for epoch in range(10):
        if epoch%4==0:
            cool(0)
        for batch in torch.randperm(len(x),device="cuda").split(128):
            guard.check()
            loss=nn.functional.cross_entropy(net(x[batch]),y[batch])
            if not torch.isfinite(loss):
                raise ValueError("Loss")
            opt.zero_grad()
            loss.backward()
            opt.step()
        with torch.no_grad():
            history.append(int((net(x).argmax(-1)==y).sum()))
    net.eval()
    with torch.no_grad():
        logits=net(val)
        path=Path(f".local/toy-{seed}.pt")
        torch.save(net.state_dict(),path)
        copy=Classifier().cuda().eval()
        copy.load_state_dict(torch.load(path,weights_only=True))
        torch.testing.assert_close(logits,copy(val))
    return dict(seed=seed,params=sum(p.numel() for p in net.parameters()),
                train_correct=history,test_correct=int((logits.argmax(-1)==target).sum()),
                majority_correct=int((target==y.mode().values).sum()),
                fit_and_check_s=time.monotonic()-start)


if __name__=="__main__":
    out=Path("results/toy.json")
    if out.exists():
        raise FileExistsError(out)
    Path("runs").mkdir(exist_ok=True)
    with monitor(Path("runs/toy.json")) as guard:
        results=[fit(guard,s) for s in [13,29,43]]
    print(results)
    out.write_text(json.dumps(results,indent=2))
