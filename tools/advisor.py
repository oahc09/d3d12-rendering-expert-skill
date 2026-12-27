"""Conservative capability triage for supplied evidence; does not identify or benchmark a GPU."""
def advise(profile,features):
    if not isinstance(profile,dict) or profile.get("backend") not in ("hardware","warp","unknown"):raise ValueError("backend required")
    evidence=profile.get("features")
    if not isinstance(evidence,dict): raise ValueError("features object required")
    result=[]
    for r in features:
        raw=evidence.get(r["id"])
        if isinstance(raw,dict) and raw.get("query")==r["query"] and raw.get("field")==r["field"] and raw.get("hresult")=="S_OK" and type(raw.get("available"))==bool:
            state="SUPPORTED" if raw["available"] else "UNSUPPORTED"
        else:state="UNKNOWN"
        result.append({"feature":r["id"],"capability":state,"path":"eligible-for-functional-test" if state=="SUPPORTED" else "fallback","fallback":r["fallback"],"speedup":"NOT_MEASURED"})
    return {"status":"TRIAGED","backend":profile["backend"],"claimedHardwareBackend":profile["backend"]=="hardware","features":result,"measurementVerified":False}
