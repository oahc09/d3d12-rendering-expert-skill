"""Conservative cache key for the supported literal, project-local HLSL include graph."""
import hashlib
import json
import re
from pathlib import Path
def key(spec, base):
    if not isinstance(spec,dict): raise ValueError("expected shader build spec")
    for field in ("source","entry","target","compiler"):
        if not isinstance(spec.get(field),str) or not spec[field]:raise ValueError("missing "+field)
    if not re.fullmatch(r"(vs|ps|cs)_[0-9]+_[0-9]+",spec["target"]):raise ValueError("unsupported smoke profile")
    for k in ("defines","options"):
        if not isinstance(spec.get(k,[]),list) or any(not isinstance(x,str) for x in spec.get(k,[])):raise ValueError("invalid "+k)
    base=base.resolve(); files={};active=set()
    def visit(path):
        path=path.resolve()
        try: rel=path.relative_to(base).as_posix()
        except ValueError: raise ValueError("include outside package")
        if path in active: raise ValueError("include cycle: "+rel)
        if rel in files:return
        data=path.read_bytes();active.add(path);files[rel]=hashlib.sha256(data).hexdigest()
        for l in data.decode("utf-8-sig").splitlines():
            if not re.match(r'^\s*#\s*include\b',l):continue
            m=re.fullmatch(r'\s*#\s*include\s*"([^"]+)"\s*(?://.*)?',l)
            if not m:raise ValueError("non-literal include unsupported: "+rel)
            visit(path.parent/m.group(1))
        active.remove(path)
    visit(base/spec["source"])
    payload={"version":1,"source":spec["source"],"entry":spec["entry"],"target":spec["target"],"compiler":spec["compiler"],"defines":spec.get("defines",[]),"options":spec.get("options",[]),"files":files}
    digest=hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()
    return {"status":"KEYED","key":digest,"files":sorted(files),"scope":"literal-include project subset; not general preprocessing"}
