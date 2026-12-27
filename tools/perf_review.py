"""Conservative pairwise review for AB/BA timing receipts. No inferred hardware speedup."""
import math
from statistics import median
def review(doc):
    groups=doc.get("pairs",[]);missing=[]
    if not isinstance(groups,list) or len(groups)<6:return {"status":"INSUFFICIENT","reason":"at least six measured pairs with both AB and BA required"}
    orders=set();ratios=[];conditions=None
    keys=("scene","resolution","adapterClass","driver","runtime","buildMode","quality","clockDomain","queue","sampleMethod")
    for i,pair in enumerate(groups):
        if not isinstance(pair,dict) or pair.get("order") not in ("AB","BA"):raise ValueError("pair order must be AB or BA")
        orders.add(pair["order"])
        if pair.get("visualParity") is not True or pair.get("gbv") is not False:return {"status":"INCOMPARABLE","reason":"quality parity must pass; GBV timing is invalid","pair":i}
        measured=[]
        for side in ("baseline","candidate"):
            record=pair.get(side)
            if not isinstance(record,dict) or any(record.get(k) is None for k in keys):return {"status":"INSUFFICIENT","reason":"missing comparison controls","pair":i}
            signature=tuple(record[k] for k in keys)
            if conditions is None:conditions=signature
            if signature!=conditions:return {"status":"INCOMPARABLE","reason":"conditions changed","pair":i}
            samples=record.get("gpuMs")
            if not isinstance(samples,list) or len(samples)<5 or any(type(v) not in (int,float) or v<=0 or not math.isfinite(v) for v in samples):raise ValueError("positive finite GPU milliseconds required")
            measured.append(median(samples))
        ratios.append(measured[1]/measured[0])
    if orders!={"AB","BA"}:return {"status":"INSUFFICIENT","reason":"missing reversed order"}
    return {"status":"DESCRIPTIVE_ONLY","pairs":len(groups),"medianPairedRatio":median(ratios),"ratioRange":[min(ratios),max(ratios)],"releaseConclusion":"NOT_INFERRED"}
