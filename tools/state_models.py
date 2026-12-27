"""Explicit, per-subresource Legacy/Enhanced trace replay. No implicit promotion or alias analysis."""
def replay(doc):
    family=doc.get("model");items=doc.get("events");initial=doc.get("initial")
    if family not in ("legacy","enhanced") or not isinstance(initial,list) or not isinstance(items,list):raise ValueError("specify model, initial[] and events[]")
    states={};pending={};issues=[];gaps=[];seen=set()
    def cell(x):
        if not isinstance(x,dict) or not isinstance(x.get("resource"),str) or not x["resource"]:raise ValueError("resource required")
        sub=x.get("subresource")
        if type(sub)!=int or sub<0:raise ValueError("expected explicit nonnegative subresource, not ALL/range")
        return (x["resource"],sub)
    def valid(state):
        if family=="legacy":return isinstance(state,str) and bool(state)
        return isinstance(state,dict) and set(state)=={"access","layout","sync"} and all(isinstance(v,str) and v for v in state.values())
    # Sync and access describe sides of an Enhanced barrier, not persistent texture state.
    def stable(state):return state if family=="legacy" else state["layout"]
    for x in initial:
        k=cell(x)
        if k in states or not valid(x.get("state")):raise ValueError("duplicate or invalid initial state")
        states[k]=stable(x["state"])
    for e in items:
        k=cell(e);i=e.get("id");op=e.get("op")
        if not isinstance(i,str) or not i or i in seen:raise ValueError("invalid event ID")
        seen.add(i)
        if k not in states:gaps.append({"id":i,"reason":"missing initial state"});continue
        if op=="use":
            expected=e.get("state")
            if not valid(expected):raise ValueError("invalid expected state")
            if k in pending or states[k]!=stable(expected):
                issues.append({"id":i,"reason":"pending split" if k in pending else "explicit state mismatch"})
            continue
        if op not in ("transition","begin","end") or not valid(e.get("before")) or not valid(e.get("after")):raise ValueError("invalid transition")
        if family=="enhanced" and op in ("begin","end"):
            gaps.append({"id":i,"reason":"native SYNC_SPLIT not decoded"});continue
        pair=(stable(e["before"]),stable(e["after"]))
        if op=="end":
            if pending.get(k)!=pair:issues.append({"id":i,"reason":"end without matching begin"});continue
            del pending[k];states[k]=pair[1];continue
        if k in pending:issues.append({"id":i,"reason":"previous split still pending"});continue
        if states[k]!=pair[0]:issues.append({"id":i,"reason":"before state mismatch"});continue
        if op=="begin":pending[k]=pair
        else:states[k]=pair[1]
    for k in pending:issues.append({"resource":k[0],"subresource":k[1],"reason":"missing split end"})
    return {"status":"ISSUES" if issues else "UNKNOWN" if gaps else "CONSISTENT","issues":issues,"gaps":gaps,"model":family,"scope":"explicit Legacy states and Enhanced texture layout continuity only; no layout/access legality, queue restrictions, implicit promotion/decay or driver validation"}
