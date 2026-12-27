"""Offline reasoning on explicit SSA resource versions, never GPU addresses or allocation probes."""
def names(xs):
    if not isinstance(xs,list) or not all(isinstance(x,str) and x for x in xs) or len(xs)!=len(set(xs)):raise ValueError("expected list of unique nonempty names")
    return xs
def compile_graph(doc):
    inputs=set(names(doc.get("imports",[])));outputs=names(doc.get("outputs",[]))
    rows=doc.get("passes")
    if not isinstance(rows,list) or not rows or len(rows)>256:raise ValueError("expected 1..256 passes")
    passes={};producer={};order=[]
    for p in rows:
        if not isinstance(p,dict) or not isinstance(p.get("id"),str) or not p["id"] or p["id"] in passes:raise ValueError("invalid or duplicate pass")
        k=p["id"];q=p.get("queue");r=names(p.get("reads",[]));w=names(p.get("writes",[]))
        if q not in ("direct","compute","copy") or type(p.get("sideEffect",False))!=bool:raise ValueError("unknown queue or side-effect flag")
        for v in w:
            if v in inputs or v in producer:raise ValueError("ambiguous resource version: "+v)
            producer[v]=k
        passes[k]=p;order.append(k)
    if not outputs and not any(p.get("sideEffect") for p in rows):raise ValueError("graph has no external result")
    unknown=set(outputs)-producer.keys()-inputs
    deps={k:set() for k in order}
    for k,p in passes.items():
        for v in p.get("reads",[]):
            if v not in producer:
                if v not in inputs:unknown.add(v)
            else:deps[k].add(producer[v])
    if unknown:return {"status":"UNKNOWN_INPUT","resources":sorted(unknown)}
    ranked={k:i for i,k in enumerate(order)};visiting=[];done=set();ordered=[]
    class Cycle(Exception):pass
    def visit(k):
        if k in visiting:raise Cycle(visiting[visiting.index(k):]+[k])
        if k in done:return
        visiting.append(k)
        for src in sorted(deps[k],key=ranked.get):visit(src)
        visiting.pop();done.add(k);ordered.append(k)
    try:
        # Reject even dead cycles: a broken graph should not be silently hidden by culling.
        for k in order:visit(k)
    except Cycle as err:return {"status":"CYCLE","path":err.args[0]}
    live={producer[r] for r in outputs if r in producer}|{k for k in order if passes[k].get("sideEffect")}
    for k in reversed(ordered):
        if k in live:live.update(deps[k])
    sequence=[k for k in ordered if k in live]
    handoffs=[]
    for k in sequence:
        for v in passes[k].get("reads",[]):
            src=producer.get(v)
            if src and passes[k]["queue"]!=passes[src]["queue"]:handoffs.append({"resource":v,"from":src,"to":k})
    return {"status":"PLANNED","passes":sequence,"culled":[k for k in order if k not in live],"queueHandoffs":handoffs,"aliasing":"DISABLED","scope":"SSA dependencies; no native barriers compiled"}
def retirement(doc):
    obj=doc.get("resource");uses=doc.get("lastUses");completed=doc.get("completed")
    if not isinstance(obj,str) or not obj or not isinstance(uses,dict) or not uses or not isinstance(completed,dict):raise ValueError("expected resource, lastUses and completed")
    for m in (uses,completed):
        if any(not isinstance(k,str) or not k or type(v)!=int or not 0<=v<2**64-1 for k,v in m.items()):raise ValueError("invalid named fence/value")
    missing=sorted(k for k in uses if k not in completed)
    waiting=sorted(k for k,v in uses.items() if k in completed and completed[k]<v)
    return {"status":"WAIT" if waiting else "UNKNOWN" if missing else "RETIRED","resource":obj,"missing":missing,"waiting":waiting,"scope":"explicit last-use records only"}
