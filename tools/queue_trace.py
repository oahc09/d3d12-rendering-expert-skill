"""Offline event analysis for explicitly named resources and a single signaler per fence.
No GPU submission. Input order is queue order only; sharing a resource never implies a dependency.
"""
from collections import defaultdict

def analyze(doc):
    if not isinstance(doc,dict) or doc.get("schema")!=1 or not isinstance(doc.get("events"),list):
        raise ValueError("expected schema 1 with events[]")
    events=doc["events"]
    if not events or len(events)>2048: raise ValueError("expected 1..2048 events")
    seen=set(); refs=[]; previous={}; edges=[set() for _ in events]; signals=defaultdict(list); waits=[]; accesses=defaultdict(list)
    for i,e in enumerate(events):
        if not isinstance(e,dict): raise ValueError("expected event object")
        id_,q,kind=(e.get(k) for k in ("id","queue","op"))
        if not all(isinstance(x,str) and x for x in (id_,q,kind)) or id_ in seen: raise ValueError("event id/queue/op missing or duplicate")
        seen.add(id_);refs.append(id_)
        if q in previous:edges[previous[q]].add(i)
        previous[q]=i
        if kind in ("signal","wait"):
            f,v=e.get("fence"),e.get("value")
            if not isinstance(f,str) or not f or type(v)!=int or not 1<=v<2**64: raise ValueError("invalid fence or value")
            if kind=="signal":
                hist=signals[f]
                if hist and (hist[-1][1]!=q or hist[-1][0]>=v): raise ValueError("trace requires one monotonic producer per fence")
                hist.append((v,q,i))
            else: waits.append((f,v,i))
        elif kind=="access":
            obj=e.get("resource");mode=e.get("mode")
            if not isinstance(obj,str) or not obj or mode not in ("read","write"): raise ValueError("invalid resource access")
            accesses[obj].append((i,q,mode))
        else: raise ValueError("unknown op "+kind)
    gaps=[]
    for f,v,i in waits:
        matching=next((n for val,q,n in signals.get(f,[]) if val>=v),None)
        if matching is None: gaps.append(refs[i]);continue
        edges[matching].add(i)
    # Topological order plus transitive ancestor bitsets.
    indeg=[0]*len(events)
    for targets in edges:
        for j in targets: indeg[j]+=1
    stack=[i for i,d in enumerate(indeg) if not d]; ancestors=[0]*len(events);count=0
    while stack:
        n=stack.pop();count+=1
        for j in edges[n]:
            ancestors[j]|=ancestors[n]|1<<n
            indeg[j]-=1
            if not indeg[j]: stack.append(j)
    if gaps or count!=len(events):
        return {"status":"UNKNOWN" if gaps else "CYCLE","unresolvedWaits":gaps,"hazards":[],"scope":"offline-order-only"}
    hazards=[]
    for resource,items in accesses.items():
        for n,(i,q,a) in enumerate(items):
            for j,p,b in items[n+1:]:
                if q==p or (a==b=="read") or (ancestors[j]>>i & 1) or (ancestors[i]>>j & 1):continue
                hazards.append({"resource":resource,"events":[refs[i],refs[j]],"conflict":"write/write" if a==b else "read/write"})
    return {"status":"UNORDERED_ACCESS" if hazards else "ORDERED","hazards":hazards,"scope":"offline-order-only"}
